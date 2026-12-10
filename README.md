# 블루리본 미식 추천 및 예산 판단 AI 에이전트

2026 인공지능 개론 기말 프로젝트 저장소입니다. LangChain 등 외부 에이전트 프레임워크 없이 Python으로 데이터 분석(Pandas/NumPy), RAG(문서 출처 인용), 차트 시각화, 반복 에이전트 루프, 하네스 5요소를 직접 구현합니다.

## 역할 A 단독 실행 방법
```bash
pip install -r requirements_role_a.txt
python test_role_a.py
```

## 폴더 구조
- `data/restaurants.csv`: 서울 4개 구 블루리본 식당 52곳 정형 데이터
- `docs/`: RAG 판단 근거 PDF 2종 (`blueribbon_guide.pdf`, `dining_etiquette_policy.pdf`)
- `tools/`: 도구 1(데이터 분석), 도구 2(RAG 검색), 도구 3(차트 생성), 도구 4(예산·저장, 역할 B 추가)
- `tests/scenarios.md`: 필수 테스트 시나리오 5종 기록표
