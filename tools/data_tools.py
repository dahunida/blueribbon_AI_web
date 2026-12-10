"""도구 1 (역할 A): 정형 데이터(CSV) 필터링 및 Pandas/NumPy 통계 분석."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "restaurants.csv"
VALID_DISTRICTS = {"강남구", "종로구", "마포구", "용산구"}


def search_and_analyze_restaurants(
    district: str | None = None,
    cuisine: str | None = None,
    min_ribbons: int = 1,
    max_price_krw: int | None = None,
    parking_only: bool = False,
    mood_keyword: str | None = None,
    top_k: int = 5,
) -> dict:
    """조건에 맞는 블루리본 식당을 필터링하고 구별 가격 통계를 계산합니다."""
    try:
        if not DATA_PATH.exists():
            return {"ok": False, "data": None, "error": f"데이터 파일이 없습니다: {DATA_PATH}"}

        if min_ribbons not in (1, 2, 3):
            return {"ok": False, "data": None, "error": "min_ribbons는 1, 2, 3 중 하나여야 합니다."}

        if max_price_krw is not None and max_price_krw <= 0:
            return {"ok": False, "data": None, "error": "max_price_krw는 양의 정수여야 합니다."}

        if not (1 <= top_k <= 10):
            return {"ok": False, "data": None, "error": "top_k는 1~10 사이여야 합니다."}

        if district is not None and district not in VALID_DISTRICTS:
            return {
                "ok": False,
                "data": None,
                "error": f"지원하지 않는 지역입니다: {district}. 현재 데이터 지원 지역: {sorted(VALID_DISTRICTS)}",
            }

        df = pd.read_csv(DATA_PATH)
        df["parking"] = df["parking"].astype(str).str.lower().isin(["true", "1", "yes"])
        df["reservation_required"] = (
            df["reservation_required"].astype(str).str.lower().isin(["true", "1", "yes"])
        )

        scope_df = df[df["district"] == district] if district else df
        scope_label = f"{district} 전체 ({len(scope_df)}곳)" if district else f"전체 ({len(scope_df)}곳)"

        if len(scope_df) > 0:
            prices = scope_df["avg_price_krw"].to_numpy(dtype=float)
            district_stats = {
                "scope": scope_label,
                "mean_price_krw": int(round(float(np.mean(prices)))),
                "median_price_krw": int(round(float(np.median(prices)))),
                "min_price_krw": int(np.min(prices)),
                "max_price_krw": int(np.max(prices)),
            }
        else:
            district_stats = {
                "scope": scope_label,
                "mean_price_krw": None,
                "median_price_krw": None,
                "min_price_krw": None,
                "max_price_krw": None,
            }

        filtered = scope_df.copy()
        if cuisine:
            filtered = filtered[filtered["cuisine"] == cuisine]
        filtered = filtered[filtered["ribbons"] >= min_ribbons]
        if max_price_krw is not None:
            filtered = filtered[filtered["avg_price_krw"] <= max_price_krw]
        if parking_only:
            filtered = filtered[filtered["parking"] == True]  # noqa: E712
        if mood_keyword:
            filtered = filtered[
                filtered["mood_tags"].fillna("").str.contains(mood_keyword, case=False, na=False)
            ]

        filtered = filtered.sort_values(by=["ribbons", "avg_price_krw"], ascending=[False, True])
        top_df = filtered.head(top_k)

        restaurants = []
        for _, row in top_df.iterrows():
            dist_prices = df[df["district"] == row["district"]]["avg_price_krw"].to_numpy(dtype=float)
            percentile = float(np.mean(dist_prices <= float(row["avg_price_krw"])) * 100.0)
            restaurants.append(
                {
                    "restaurant_id": str(row["restaurant_id"]),
                    "name": str(row["name"]),
                    "district": str(row["district"]),
                    "cuisine": str(row["cuisine"]),
                    "ribbons": int(row["ribbons"]),
                    "avg_price_krw": int(row["avg_price_krw"]),
                    "parking": bool(row["parking"]),
                    "reservation_required": bool(row["reservation_required"]),
                    "mood_tags": str(row["mood_tags"]),
                    "signature_menu": str(row["signature_menu"]),
                    "price_percentile_in_district": round(percentile, 1),
                }
            )

        return {
            "ok": True,
            "data": {
                "match_count": int(len(filtered)),
                "applied_filters": {
                    "district": district,
                    "cuisine": cuisine,
                    "min_ribbons": min_ribbons,
                    "max_price_krw": max_price_krw,
                    "parking_only": parking_only,
                    "mood_keyword": mood_keyword,
                },
                "restaurants": restaurants,
                "district_stats": district_stats,
            },
            "error": None,
        }
    except Exception as exc:
        return {"ok": False, "data": None, "error": f"식당 데이터 분석 중 오류 발생: {exc}"}
