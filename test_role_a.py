"""역할 A 전체 통합 단독 테스트 스크립트 (데이터 52곳 + RAG PDF 2종 + 차트 2종)."""
from pprint import pprint
from pathlib import Path
from tools.data_tools import search_and_analyze_restaurants
from tools.rag_tools import search_dining_guides
from tools.chart_tools import create_price_comparison_chart


def check_contract(res: dict, name: str) -> None:
    assert isinstance(res, dict), f"[{name}] 반환값은 dict여야 합니다."
    assert set(res.keys()) == {"ok", "data", "error"}, f"[{name}] 필수 키(ok, data, error) 불일치"
    assert isinstance(res["ok"], bool), f"[{name}] ok는 bool이어야 합니다."


def main() -> None:
    print("=== 1. 시나리오 1: 강남구 한식, 6만원 이하, 주차 가능 ===")
    res1 = search_and_analyze_restaurants(
        district="강남구", cuisine="한식", min_ribbons=1, max_price_krw=60000, parking_only=True
    )
    check_contract(res1, "시나리오1")
    assert res1["ok"] is True and res1["data"]["match_count"] >= 3
    print(f"일치 식당 수: {res1['data']['match_count']}곳 | 강남구 평균: {res1['data']['district_stats']['mean_price_krw']:,}원")
    for r in res1["data"]["restaurants"]:
        print(f" - {r['restaurant_id']} {r['name']} (리본 {r['ribbons']}, {r['avg_price_krw']:,}원, 상위 {r['price_percentile_in_district']}%)")

    print("\n=== 2. 시나리오 2: 용산구 양식 리본3 + 3만원 이하 (0건 확인 -> 완화 대안 확인) ===")
    res2_zero = search_and_analyze_restaurants(
        district="용산구", cuisine="양식", min_ribbons=3, max_price_krw=30000
    )
    check_contract(res2_zero, "시나리오2-0건")
    assert res2_zero["ok"] is True and res2_zero["data"]["match_count"] == 0
    print("1차 검색 결과:", res2_zero["data"]["match_count"], "건 | 용산구 통계:", res2_zero["data"]["district_stats"])

    res2_relaxed = search_and_analyze_restaurants(
        district="용산구", cuisine="양식", min_ribbons=2, max_price_krw=100000
    )
    check_contract(res2_relaxed, "시나리오2-완화")
    assert res2_relaxed["ok"] is True and res2_relaxed["data"]["match_count"] >= 3
    print("완화 재탐색 결과:", [r["name"] for r in res2_relaxed["data"]["restaurants"]])

    print("\n=== 3. 시나리오 3: RAG 문서 검색 (문서명·쪽수 출처 확인) ===")
    res3_a = search_dining_guides("블루리본 리본 3개 선정 기준과 의미", top_k=2)
    check_contract(res3_a, "RAG-리본기준")
    assert res3_a["ok"] is True and len(res3_a["data"]["chunks"]) >= 1
    for c in res3_a["data"]["chunks"]:
        print(f" [출처: {c['doc_name']} {c['page']}쪽 | 점수 {c['score']}] {c['section']}")

    res3_b = search_dining_guides("8명 단체 예약 취소 기한 노쇼 위약금 규정", top_k=2)
    check_contract(res3_b, "RAG-노쇼규정")
    assert res3_b["ok"] is True and len(res3_b["data"]["chunks"]) >= 1
    for c in res3_b["data"]["chunks"]:
        print(f" [출처: {c['doc_name']} {c['page']}쪽 | 점수 {c['score']}] {c['section']}")

    print("\n=== 4. 시나리오 4: 지원 범위 외 지역(제주도) 방어 ===")
    res4 = search_and_analyze_restaurants(district="제주도")
    check_contract(res4, "시나리오4-범위외")
    assert res4["ok"] is False
    print("방어 메시지:", res4["error"])

    print("\n=== 5. 도구 3: 비교 차트 2종 생성 (막대차트 + 산점도) ===")
    ids = [r["restaurant_id"] for r in res1["data"]["restaurants"][:3]]
    res5_bar = create_price_comparison_chart(ids, compare_district="강남구", chart_type="bar_with_avg")
    res5_sct = create_price_comparison_chart(ids, compare_district="강남구", chart_type="ribbon_scatter")
    check_contract(res5_bar, "차트-막대")
    check_contract(res5_sct, "차트-산점도")
    assert res5_bar["ok"] is True and Path(res5_bar["data"]["chart_path"]).exists()
    assert res5_sct["ok"] is True and Path(res5_sct["data"]["chart_path"]).exists()
    print("막대차트:", res5_bar["data"]["chart_path"], "|", res5_bar["data"]["caption"])
    print("산점도:", res5_sct["data"]["chart_path"], "|", res5_sct["data"]["caption"])

    print("\n[ALL PASS] 역할 A 전체 데이터(52곳)·RAG PDF(2종)·차트(2종) 검증을 모두 통과했습니다!")


if __name__ == "__main__":
    main()
