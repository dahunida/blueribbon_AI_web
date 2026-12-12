"""하네스: 모든 도구 호출을 중계하며 6대 안전장치를 적용한다.

① 입력 검사  ② 실행 권한/승인 가드  ③ 단계 한도  ④ 중복 호출 차단  ⑤ 예외 복구  ⑥ 실행 추적 로그
"""
import json
import time
from typing import Any, Callable

MAX_STEPS = 6

TOOL_BUDGET = "calculate_budget_and_save_plan"


def _fail(msg: str) -> dict:
    return {"ok": False, "data": None, "error": msg}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def validate_arguments(tool_name: str, args: dict) -> str | None:
    """① 입력 검사: 도구 실행 전 명백히 잘못된 인자를 사전 차단한다. 문제 없으면 None."""
    if "party_size" in args and (not _is_int(args["party_size"]) or args["party_size"] <= 0):
        return f"인원(party_size)은 1 이상의 정수여야 합니다. (입력값: {args['party_size']})"
    if "total_budget_krw" in args and (not _is_int(args["total_budget_krw"]) or args["total_budget_krw"] <= 0):
        return f"총 예산(total_budget_krw)은 0보다 큰 정수여야 합니다. (입력값: {args['total_budget_krw']})"
    if "min_ribbons" in args and args["min_ribbons"] not in (1, 2, 3):
        return f"리본 수(min_ribbons)는 1, 2, 3 중 하나여야 합니다. (입력값: {args['min_ribbons']})"
    if args.get("max_price_krw") is not None and (not _is_int(args["max_price_krw"]) or args["max_price_krw"] <= 0):
        return f"최대 가격(max_price_krw)은 양의 정수여야 합니다. (입력값: {args['max_price_krw']})"
    if "top_k" in args:
        limit = 5 if tool_name == "search_dining_guides" else 10
        if not _is_int(args["top_k"]) or not (1 <= args["top_k"] <= limit):
            return f"top_k는 1~{limit} 사이의 정수여야 합니다. (입력값: {args['top_k']})"
    if "restaurant_ids" in args:
        ids = args["restaurant_ids"]
        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
            return "restaurant_ids는 비어 있지 않은 식당 ID 문자열 리스트여야 합니다."
    return None


def _summarize(result: dict) -> str:
    if not result.get("ok"):
        return "실패"
    data = result.get("data") or {}
    if "match_count" in data:
        return f"검색 결과 {data['match_count']}건"
    if "chunks" in data:
        return f"문서 조각 {len(data['chunks'])}개"
    if "chart_path" in data:
        return f"차트 생성: {data['chart_path']}"
    if "save_status" in data:
        return f"예산 계산 완료 (저장 상태: {data['save_status']})"
    return "성공"


class AgentHarness:
    def __init__(self, tools: dict[str, Callable[..., dict]], max_steps: int = MAX_STEPS) -> None:
        self.tools = tools
        self.max_steps = max_steps
        self.step = 0
        self.logs: list[dict] = []
        self._last_key: str | None = None

    def reset(self) -> None:
        self.step = 0
        self.logs = []
        self._last_key = None

    @property
    def exhausted(self) -> bool:
        return self.step >= self.max_steps

    def _record(self, tool_name: str, args: dict, result: dict, started: float) -> dict:
        self.logs.append(
            {
                "step": self.step,
                "tool_name": tool_name,
                "arguments": args,
                "ok": bool(result.get("ok")),
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                "summary": _summarize(result),
                "error": result.get("error"),
            }
        )
        return result

    def call(self, tool_name: str, arguments: dict | None = None, *, user_approved: bool = False) -> dict:
        """도구 호출을 중계한다. user_approved는 UI 승인 버튼에서만 True로 전달된다."""
        started = time.perf_counter()
        args = dict(arguments) if isinstance(arguments, dict) else {}
        self.step += 1
        try:
            # ③ 단계 한도
            if self.step > self.max_steps:
                return self._record(
                    tool_name, args,
                    _fail(f"단계 한도({self.max_steps}회)를 초과했습니다. 지금까지의 관찰 결과로 최종 답변을 작성하세요."),
                    started,
                )
            if tool_name not in self.tools:
                return self._record(tool_name, args, _fail(f"등록되지 않은 도구입니다: {tool_name}"), started)

            # ② 실행 권한/승인 가드: LLM이 보낸 approved 값은 무시하고, 사용자 승인 경로에서만 허용
            if tool_name == TOOL_BUDGET:
                args["approved"] = bool(user_approved)

            # ① 입력 검사
            err = validate_arguments(tool_name, args)
            if err:
                return self._record(tool_name, args, _fail(f"입력 검사 실패: {err}"), started)

            # ④ 중복 호출 차단 (승인 실행은 제외)
            key = json.dumps([tool_name, args], sort_keys=True, ensure_ascii=False, default=str)
            if not user_approved and key == self._last_key:
                return self._record(
                    tool_name, args,
                    _fail("직전과 동일한 도구 호출입니다. 같은 조건으로 반복하지 말고 리본 수·예산·지역 등 조건을 완화하거나 다른 도구를 사용하세요."),
                    started,
                )
            self._last_key = key

            # ⑤ 예외 복구
            try:
                result = self.tools[tool_name](**args)
            except Exception as exc:  # noqa: BLE001
                result = _fail(f"도구 실행 중 오류: {type(exc).__name__}: {exc}")
            if not isinstance(result, dict) or "ok" not in result:
                result = _fail("도구가 규격에 맞지 않는 값을 반환했습니다.")
            return self._record(tool_name, args, result, started)
        except Exception as exc:  # noqa: BLE001
            return self._record(tool_name, args, _fail(f"하네스 오류: {exc}"), started)

    def execute_approved(self, tool_name: str, arguments: dict) -> dict:
        """사용자가 UI에서 승인한 보류 작업을 실행한다 (단계 한도와 무관하게 1회 실행)."""
        saved_step_limit = self.max_steps
        self.max_steps = max(self.max_steps, self.step + 1)
        try:
            return self.call(tool_name, arguments, user_approved=True)
        finally:
            self.max_steps = saved_step_limit
