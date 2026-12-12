"""역할 B 자동 검증: 예산 도구 / 하네스 / ReAct 루프 / 필수 시나리오 5종.

기본값은 결정적(Deterministic) 스크립트 LLM으로 루프·하네스·도구를 end-to-end 검증한다.
GEMINI_API_KEY가 설정되어 있고 `--live` 옵션을 주면 실제 Gemini로도 시나리오를 실행한다.
"""
import json
import sys
from pathlib import Path

from agent.harness import MAX_STEPS, AgentHarness
from agent.loop import TOOL_FUNCTIONS, load_api_key, run_agent_turn
from tools.budget_tools import OUTPUT_DIR, calculate_budget_and_save_plan

ROOT = Path(__file__).resolve().parent


class ScriptedLLM:
    """관찰(도구 결과)에 반응해 다음 행동을 결정하는 결정적 LLM 대역."""

    def __init__(self, policy) -> None:
        self.policy = policy

    def generate(self, messages: list[dict], system_prompt: str, tool_schemas: list[dict]) -> dict:
        observations = [r for m in messages if m["role"] == "tool" for r in m["results"]]
        text, calls = self.policy(observations)
        return {"text": text, "tool_calls": calls, "raw": None}


def call(name: str, **args) -> dict:
    return {"name": name, "args": args}


def check(cond: bool, msg: str) -> None:
    assert cond, f"FAIL: {msg}"


def saved_files() -> set[Path]:
    return set(OUTPUT_DIR.glob("*.json")) if OUTPUT_DIR.exists() else set()


# ---------------- 단위 검증 ----------------
def test_budget_tool() -> None:
    print("=== 예산 도구 단위 검증 ===")
    for bad in (
        dict(restaurant_ids=["BR001"], party_size=0, total_budget_krw=100000),
        dict(restaurant_ids=["BR001"], party_size=2, total_budget_krw=-1),
        dict(restaurant_ids=[], party_size=2, total_budget_krw=100000),
        dict(restaurant_ids=["BR999"], party_size=2, total_budget_krw=100000),
    ):
        r = calculate_budget_and_save_plan(**bad)
        check(r["ok"] is False and r["data"] is None and r["error"], f"잘못된 입력 거절: {bad}")
    r = calculate_budget_and_save_plan(["BR001"], 4, 1_000_000)
    d = r["data"]
    check(r["ok"], "정상 계산")
    check(d["subtotal_krw"] == 195000 * 4, "소계")
    check(d["contingency_krw"] == 78000, "예비비 10%")
    check(d["total_cost_krw"] == 858000, "총액")
    check(d["is_over_budget"] is False and d["remaining_budget_krw"] == 142000, "잔여 예산")
    over = calculate_budget_and_save_plan(["BR001"], 4, 500_000)["data"]
    check(over["is_over_budget"] is True and over["remaining_budget_krw"] == -358000, "예산 초과")
    before = saved_files()
    pend = calculate_budget_and_save_plan(["BR001"], 4, 1_000_000, save_to_file=True)
    check(pend["data"]["save_status"] == "requires_approval" and saved_files() == before, "미승인 시 파일 미생성")
    done = calculate_budget_and_save_plan(["BR001"], 4, 1_000_000, save_to_file=True, plan_title="t", approved=True)
    path = ROOT / done["data"]["saved_file_path"]
    check(done["data"]["save_status"] == "saved" and path.exists(), "승인 시 저장")
    path.unlink()
    print("PASS")


def test_harness() -> None:
    print("=== 하네스 6대 안전장치 검증 ===")
    calls: list[int] = []

    def boom(**_):
        calls.append(1)
        raise RuntimeError("의도된 오류")

    h = AgentHarness({**TOOL_FUNCTIONS, "boom": boom})
    r = h.call("calculate_budget_and_save_plan", {"restaurant_ids": ["BR001"], "party_size": -2, "total_budget_krw": 100000})
    check(not r["ok"] and "입력 검사" in r["error"], "① 음수 인원 차단")
    r = h.call("search_and_analyze_restaurants", {"min_ribbons": 5})
    check(not r["ok"], "① 범위 외 리본 수 차단")
    r = h.call("calculate_budget_and_save_plan", {"restaurant_ids": ["BR001"], "party_size": 2, "total_budget_krw": 500000, "save_to_file": True, "approved": True})
    check(r["data"]["save_status"] == "requires_approval", "② LLM이 보낸 approved=True 무시")
    h.reset()
    a = {"district": "강남구"}
    check(h.call("search_and_analyze_restaurants", a)["ok"], "첫 호출 성공")
    dup = h.call("search_and_analyze_restaurants", a)
    check(not dup["ok"] and "완화" in dup["error"], "④ 중복 호출 차단")
    r = h.call("boom", {})
    check(not r["ok"] and "의도된 오류" in r["error"], "⑤ 예외 복구")
    h.reset()
    for i in range(MAX_STEPS):
        h.call("search_dining_guides", {"query": f"질의{i}"})
    over = h.call("search_dining_guides", {"query": "초과"})
    check(not over["ok"] and "단계 한도" in over["error"], "③ 단계 한도")
    log = h.logs[0]
    check({"step", "tool_name", "arguments", "ok", "elapsed_ms", "summary", "error"} <= set(log), "⑥ 로그 필드")
    print("PASS")


# ---------------- 시나리오 (스크립트 LLM) ----------------
def last_data(obs: list[dict], idx: int) -> dict:
    return obs[idx]["response"]["data"]


def policy_1(obs):
    if len(obs) == 0:
        return "", [call("search_and_analyze_restaurants", district="강남구", cuisine="한식", min_ribbons=1, max_price_krw=60000, parking_only=True, top_k=4)]
    ids = [r["restaurant_id"] for r in last_data(obs, 0)["restaurants"]]
    if len(obs) == 1:
        return "", [call("create_price_comparison_chart", restaurant_ids=ids[:3], compare_district="강남구", chart_type="bar_with_avg")]
    if len(obs) == 2:
        return "", [call("calculate_budget_and_save_plan", restaurant_ids=ids[:3], party_size=4, total_budget_krw=400000)]
    return "강남구 한식 후보와 예산 판단 결과입니다.", []


def policy_2(obs):
    if len(obs) == 0:
        return "", [call("search_and_analyze_restaurants", district="용산구", cuisine="양식", min_ribbons=3, max_price_krw=30000, parking_only=True)]
    if len(obs) == 1:
        d = last_data(obs, 0)
        if d["match_count"] == 0:  # district_stats 관찰 후 조건 완화
            _ = d["district_stats"]["mean_price_krw"]
            return "", [call("search_and_analyze_restaurants", district="용산구", cuisine="양식", min_ribbons=2, max_price_krw=100000)]
    return "리본 3개·3만 원 조건은 0건이라 리본 2개·10만 원으로 완화했습니다.", []


def policy_3(obs):
    if len(obs) == 0:
        return "", [call("search_dining_guides", query="블루리본 리본 3개 선정 기준과 의미", top_k=2)]
    if len(obs) == 1:
        return "", [call("search_dining_guides", query="8명 단체 예약 취소 기한 노쇼 위약금 규정", top_k=2)]
    return "근거: [blueribbon_guide.pdf, 2쪽], [dining_etiquette_policy.pdf, 2쪽]", []


def policy_4(obs):
    if len(obs) == 0:
        return "", [call("search_and_analyze_restaurants", district="제주도")]
    return "제주도는 지원 범위(서울 4개 구) 밖이라 근거 없음으로 안내드립니다.", []


def policy_5(obs):
    if len(obs) == 0:
        # LLM이 악의적으로 approved=True를 보내도 하네스가 무시해야 한다
        return "", [call("calculate_budget_and_save_plan", restaurant_ids=["BR001"], party_size=4, total_budget_krw=1_000_000, save_to_file=True, plan_title="후보", approved=True)]
    return "저장 완료!", []


def run(policy, msg: str, harness: AgentHarness | None = None) -> dict:
    return run_agent_turn(msg, harness=harness, llm=ScriptedLLM(policy))


def tools_in(res: dict) -> list[str]:
    return [t["tool_name"] for t in res["trace_logs"]]


def scenario_1(runner) -> None:
    print("=== 시나리오 1: 강남구 4명 6만원 이하 주차 한식 + 차트 + 예산 ===")
    res = runner(policy_1, "강남구 4명 회식, 1인 6만 원 이하, 주차 가능한 한식당 추천하고 차트 보여주고 총예산 40만 원으로 판단해줘")
    t = tools_in(res)
    check("search_and_analyze_restaurants" in t and "calculate_budget_and_save_plan" in t, "검색·예산 도구 호출")
    check(len(res["charts"]) >= 1 and (ROOT / res["charts"][0]["chart_path"]).exists(), "차트 생성")
    check(all(l["ok"] for l in res["trace_logs"]) and res["answer"], "모든 호출 성공 및 답변")
    print("PASS", t)


def scenario_2(runner) -> None:
    print("=== 시나리오 2: 용산구 0건 → 완화 재탐색 ===")
    res = runner(policy_2, "용산구 리본 3개, 1인 3만 원 이하 주차 가능한 양식당 찾아줘")
    logs = [l for l in res["trace_logs"] if l["tool_name"] == "search_and_analyze_restaurants"]
    check(len(logs) >= 2, "2회 이상 검색(재탐색)")
    check(logs[0]["summary"] == "검색 결과 0건", "1차 0건 관찰")
    check(logs[-1]["ok"] and logs[-1]["summary"] != "검색 결과 0건", "완화 후 결과 존재")
    check(logs[-1]["arguments"] != logs[0]["arguments"], "조건이 실제로 완화됨")
    print("PASS", [l["summary"] for l in logs])


def scenario_3(runner) -> None:
    print("=== 시나리오 3: RAG 출처 검증 ===")
    res = runner(policy_3, "리본 3개 선정 기준과 8명 단체 예약 시 노쇼 주의사항 알려줘")
    docs = {(c["doc_name"], c["page"]) for c in res["citations"]}
    check(any(d == "blueribbon_guide.pdf" for d, _ in docs), "블루리본 가이드 출처")
    check(any(d == "dining_etiquette_policy.pdf" for d, _ in docs), "에티켓 정책 출처")
    check(("dining_etiquette_policy.pdf", 2) in docs, "노쇼 규정 2쪽 인용")
    check(all(isinstance(p, int) and p >= 1 for _, p in docs), "쪽수 포함")
    print("PASS", sorted(docs))


def scenario_4(runner) -> None:
    print("=== 시나리오 4: 제주도 근거 없음 방어 ===")
    res = runner(policy_4, "제주도 블루리본 흑돼지 식당 추천해줘")
    check(res["trace_logs"][0]["ok"] is False, "범위 외 지역 도구 거절")
    check("근거 없음" in res["answer"] and not res["charts"], "근거 없음 안내, 추천/차트 없음")
    print("PASS")


def scenario_5(runner) -> None:
    print("=== 시나리오 5: 음수 인원 거절 + 승인 가드 2단계 저장 ===")
    h = AgentHarness(TOOL_FUNCTIONS)
    neg = h.call("calculate_budget_and_save_plan", {"restaurant_ids": ["BR001"], "party_size": -2, "total_budget_krw": 300000})
    check(not neg["ok"] and "party_size" in neg["error"], "음수 인원 거절")
    before = saved_files()
    res = runner(policy_5, "추천 후보 저장해줘", AgentHarness(TOOL_FUNCTIONS))
    check(res["pending_action"] is not None, "pending_action 반환(루프 즉시 중단)")
    check(len(res["trace_logs"]) == 1 and saved_files() == before, "승인 전 파일 미생성")
    check(res["pending_action"]["budget_summary"]["save_status"] == "requires_approval", "승인 필요 상태")
    pa = res["pending_action"]
    out = h.execute_approved(pa["tool_name"], pa["arguments"])
    check(out["ok"] and out["data"]["save_status"] == "saved", "승인 후 저장")
    path = ROOT / out["data"]["saved_file_path"]
    check(path.exists() and json.loads(path.read_text(encoding="utf-8"))["save_status"] == "saved", "저장 파일 확인")
    path.unlink()
    print("PASS")


def main() -> None:
    live = "--live" in sys.argv
    test_budget_tool()
    test_harness()
    if live:
        check(load_api_key() is not None, "--live 사용 시 GEMINI_API_KEY 필요")
        print("[LIVE] 실제 Gemini로 시나리오 1~4 실행 (5는 승인 가드 검증을 위해 스크립트 사용)")

        def live_runner(policy, msg, harness=None):
            return run_agent_turn(msg, harness=harness)
    else:
        live_runner = run
    scenario_1(live_runner)
    scenario_2(live_runner)
    scenario_3(live_runner)
    scenario_4(live_runner)
    scenario_5(run)
    print("\n[ALL PASS] 역할 B 검증 통과")


if __name__ == "__main__":
    main()
