"""도구 4 (역할 B): 예산 계산 및 (승인 후) 계획 저장. 모든 수치 계산은 Python으로 수행."""
import json
from datetime import datetime
from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "restaurants.csv"
OUTPUT_DIR = ROOT / "outputs" / "saved_plans"
CONTINGENCY_RATE = 0.10


def _fail(msg: str) -> dict:
    return {"ok": False, "data": None, "error": msg}


def _round_half_up(value: float) -> int:
    """10% 예비비 반올림(0.5는 올림). 부동소수 오차 방지를 위해 정수 연산 사용."""
    return int(value + 0.5)


def _safe_filename(title: str) -> str:
    cleaned = re.sub(r"[^\w\-가-힣]+", "_", title.strip(), flags=re.UNICODE).strip("_")
    return cleaned or "dining_plan"


def _validate_inputs(restaurant_ids: list[str], party_size: int, total_budget_krw: int) -> str | None:
    if isinstance(party_size, bool) or not isinstance(party_size, int) or party_size <= 0:
        return "인원(party_size)은 1 이상의 정수여야 합니다."
    if isinstance(total_budget_krw, bool) or not isinstance(total_budget_krw, int) or total_budget_krw <= 0:
        return "총 예산(total_budget_krw)은 0보다 큰 정수여야 합니다."
    if not isinstance(restaurant_ids, list) or len(restaurant_ids) == 0:
        return "식당 ID 목록(restaurant_ids)이 비어 있습니다. 최소 1개의 식당을 지정하세요."
    return None


def _build_items(restaurant_ids: list[str], party_size: int, df: pd.DataFrame) -> tuple[list[dict], list[str]]:
    items: list[dict] = []
    missing: list[str] = []
    for rid in restaurant_ids:
        row = df[df["restaurant_id"] == rid]
        if row.empty:
            missing.append(str(rid))
            continue
        r = row.iloc[0]
        price = int(r["avg_price_krw"])
        subtotal = price * party_size
        contingency = _round_half_up(subtotal * CONTINGENCY_RATE)
        items.append(
            {
                "restaurant_id": str(rid),
                "name": str(r["name"]),
                "district": str(r["district"]),
                "avg_price_krw": price,
                "party_size": party_size,
                "subtotal_krw": subtotal,
                "contingency_krw": contingency,
                "total_cost_krw": subtotal + contingency,
            }
        )
    return items, missing


def calculate_budget_and_save_plan(
    restaurant_ids: list[str],
    party_size: int,
    total_budget_krw: int,
    save_to_file: bool = False,
    plan_title: str = "dining_plan",
    approved: bool = False,
) -> dict:
    """식당별 인원 총예산(예비비 10% 포함)을 계산하고, 승인된 경우에만 파일로 저장합니다."""
    try:
        err = _validate_inputs(restaurant_ids, party_size, total_budget_krw)
        if err:
            return _fail(err)
        if not DATA_PATH.exists():
            return _fail(f"데이터 파일이 없습니다: {DATA_PATH}")

        df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
        items, missing = _build_items(restaurant_ids, party_size, df)
        if missing:
            return _fail(f"존재하지 않는 식당 ID입니다: {missing}")

        # 후보가 여러 곳이어도 각 식당은 '대안 후보'로 개별 예산 판단 (한 곳에서 식사 가정)
        for it in items:
            it["is_over_budget"] = it["total_cost_krw"] > total_budget_krw
            it["remaining_budget_krw"] = total_budget_krw - it["total_cost_krw"]

        data: dict = {
            "party_size": party_size,
            "total_budget_krw": total_budget_krw,
            "contingency_rate": CONTINGENCY_RATE,
            "items": items,
            "within_budget_ids": [it["restaurant_id"] for it in items if not it["is_over_budget"]],
            "over_budget_ids": [it["restaurant_id"] for it in items if it["is_over_budget"]],
            "plan_title": plan_title,
            "save_status": "not_requested",
            "saved_file_path": None,
        }
        # 단일 식당이면 최상위에도 요약 수치를 제공
        if len(items) == 1:
            for k in ("subtotal_krw", "contingency_krw", "total_cost_krw", "is_over_budget", "remaining_budget_krw"):
                data[k] = items[0][k]

        if save_to_file:
            if not approved:
                data["save_status"] = "requires_approval"
                return {"ok": True, "data": data, "error": None}
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = OUTPUT_DIR / f"{_safe_filename(plan_title)}_{stamp}.json"
            payload = {**data, "save_status": "saved", "saved_at": datetime.now().isoformat(timespec="seconds")}
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            data["save_status"] = "saved"
            data["saved_file_path"] = str(path.relative_to(ROOT))
        return {"ok": True, "data": data, "error": None}
    except Exception as exc:  # noqa: BLE001
        return _fail(f"예산 계산 중 오류 발생: {exc}")
