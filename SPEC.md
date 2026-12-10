# 블루리본 미식 추천 및 예산 판단 AI 에이전트 (SPEC.md)

## 1. 문제 정의 (7가지 필수 요소)
1. **대상 사용자:** 서울 4개 구(강남구·종로구·마포구·용산구)에서 회식·기념일·모임 목적에 맞는 블루리본 식당을 예산과 제약조건에 맞춰 고르려는 사용자
2. **해결할 문제:** 단순 목록 검색만으로는 인원별 총예산(예비비 포함), 주차·예약 조건, 지역 평균 가격 대비 위치, 단체 예약·노쇼 규정을 종합해 최적 후보와 대안을 결정하기 어렵다.
3. **AI 에이전트 필요성:** 조건이 복합적이며, 모든 조건을 만족하는 식당이 0건일 때 LLM이 도구 결과와 지역 통계를 관찰한 뒤 조건(리본 수·예산·지역)을 완화해 재탐색하는 자율 판단 루프가 필요하다.
4. **입력과 출력:**
   - 입력: 자연어 요청(자치구, 음식 종류, 인원, 예산, 리본 수, 주차/예약 여부, 모임 성격)
   - 출력: 추천 식당 목록, Pandas/NumPy 통계 근거, 가격·리본 비교 차트, RAG 문서명·쪽수 출처, 인원별 총예산(예비비 10% 포함), 사용자 승인 후 저장된 후보 파일
5. **제약조건:**
   - LangChain, CrewAI 등 외부 에이전트 프레임워크 사용 금지
   - 모든 수치·통계·예산 계산은 Python 코드로 수행
   - 근거 없는 지역/정보는 추측하지 않고 "근거 없음" 안내
   - 파일 저장 등 외부 상태 변경은 반드시 사용자 승인 후 실행
6. **데이터와 문서:**
   - `data/restaurants.csv`: 서울 4개 구 블루리본 식당 52곳 자체 정리 데이터
   - `docs/blueribbon_guide.pdf`: 블루리본 등급 기준 및 조건 완화 판단 가이드 (3쪽)
   - `docs/dining_etiquette_policy.pdf`: 모임 예산·예약·노쇼·주차·콜키지 규정 (3쪽)
7. **성공 기준:** 필수 테스트 시나리오 5종 통과, 모든 추천에 수치+RAG 출처 표시, Streamlit Community Cloud 공개 배포 및 5분 시연 완료

## 2. 도구 4개 인터페이스 계약
모든 도구는 `{"ok": bool, "data": dict | None, "error": str | None}` 형식을 반환한다.
- 도구 1 (역할 A): `tools/data_tools.py` -> `search_and_analyze_restaurants(...)`
- 도구 2 (역할 A): `tools/rag_tools.py` -> `search_dining_guides(query, top_k=3)`
- 도구 3 (역할 A): `tools/chart_tools.py` -> `create_price_comparison_chart(restaurant_ids, compare_district, chart_type)`
- 도구 4 (역할 B): `tools/budget_tools.py` -> `calculate_budget_and_save_plan(restaurant_ids, party_size, total_budget_krw, save_to_file, plan_title, approved)`
