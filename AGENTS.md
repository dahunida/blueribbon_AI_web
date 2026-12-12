# AGENTS.md — 개발 및 AI 코딩 에이전트 공통 규칙

## 1. 절대 금지 규칙
- LangChain, LlamaIndex, CrewAI, AutoGen 등 외부 에이전트 라이브러리 사용 금지
- API 키(.env), 개인정보, 저작권 위반 크롤링 원본 파일 GitHub 커밋 절대 금지
- 가격 합계·평균·백분위·예산 계산을 LLM 텍스트 생성에 맡기지 말 것 (반드시 Python 코드 사용)

## 2. 폴더 및 역할 소유권
- 역할 A (`feat/data-rag`): `data/`, `docs/`, `tools/data_tools.py`, `tools/rag_tools.py`, `tools/chart_tools.py`
- 역할 B (`feat/agent-ui`): `tools/budget_tools.py`, `agent/loop.py`, `agent/harness.py`, `app.py`, `requirements.txt`

## 3. 코딩 및 반환 규칙
- Python 3.10+ 기준 타입 힌트 사용
- 모든 도구는 예외 발생 시 크래시하지 않고 `{"ok": False, "data": None, "error": "..."}` 반환
- `search_and_analyze_restaurants`는 결과가 0건이어도 `ok: True`와 `district_stats`를 반환
- `search_dining_guides`는 반드시 `doc_name`과 `page`를 포함해 반환

## 4. 검증 명령어
- 역할 A 단독 검증: `python test_role_a.py`

## 5. 추가 규칙 (과제 안내 기준)
- `SPEC.md`에 없는 기능은 만들지 않고, 요청한 단계까지만 구현한다.
- 도구는 실행 전에 입력값을 검사하고(예: 인원 음수 거부), 오류가 나도 멈추지 말고 오류 내용을 관찰로 돌려준다.
- 문서에 근거가 없거나 데이터가 부족하면 답에 그 사실을 적는다.
- 외부 상태를 바꾸는 행동(파일 저장)은 사용자 승인 후에만 실행하고, 표에 없는 도구 호출은 차단한다.
- API 키는 코드에 적지 않고 `.env` 또는 Streamlit Secrets에만 둔다.

## 6. 검증 명령어 (추가)
- 역할 B 검증(하네스·예산·루프): `python test_role_b.py`
- 시나리오 검증: `tests/scenarios.md` 표에 기대 결과를 먼저 적고, 앱 실행 결과와 비교해 성공 여부를 기록한다.
