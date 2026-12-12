# 블루리본 미식 추천 및 예산 판단 AI 에이전트

> **해결하는 문제:** 서울 4개 구에서 인원·예산·주차·예약 조건에 맞는 블루리본 식당을 추천하고, 규정 근거와 함께 총예산(예비비 10% 포함)을 판단해 주는 에이전트입니다.
> **앱 주소:** (배포 후 기입) · **조 번호:** (기입)

2026 인공지능 개론 기말 프로젝트 저장소입니다. LangChain 등 외부 에이전트 프레임워크 없이 Python으로 데이터 분석(Pandas/NumPy), RAG(문서 출처 인용), 차트 시각화, 반복 에이전트 루프, 하네스 5요소를 직접 구현합니다.

## 사전 준비
- Python 3.10 이상
- Gemini API 키 (프로젝트 루트의 `.env` 파일에 저장, 커밋 금지)

```env
GEMINI_API_KEY=여기에_API_키
# 선택: GEMINI_MODEL=모델명
```

## 전체 앱 실행 방법 (Streamlit)

### macOS
```bash
# 1. 가상환경 생성 및 활성화
python3 -m venv .venv
source .venv/bin/activate

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 앱 실행
streamlit run app.py
```

### Windows (PowerShell)
```powershell
# 1. 가상환경 생성 및 활성화
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 앱 실행
streamlit run app.py
```
> PowerShell 스크립트 실행 오류 시: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
> 명령 프롬프트(cmd)에서는 활성화 명령으로 `.venv\Scripts\activate.bat`을 사용하세요.

실행 후 브라우저에서 http://localhost:8501 로 접속합니다.

## 역할 A 단독 실행 방법
macOS / Windows 공통 (가상환경 활성화 후). Windows는 `python`, macOS는 `python3`를 사용할 수 있습니다.

```bash
pip install -r requirements_role_a.txt
python test_role_a.py
```

## 폴더 구조
- `data/restaurants.csv`: 서울 4개 구 블루리본 식당 52곳 정형 데이터
- `docs/`: RAG 판단 근거 PDF 2종 (`blueribbon_guide.pdf`, `dining_etiquette_policy.pdf`)
- `tools/`: 도구 1(데이터 분석), 도구 2(RAG 검색), 도구 3(차트 생성), 도구 4(예산·저장, 역할 B 추가)
- `tests/scenarios.md`: 필수 테스트 시나리오 5종 기록표

## 사용 예시 (앱에 입력해 볼 목표)
1. `강남구 4명 회식, 1인 6만 원 이하, 주차 가능한 한식당 추천하고 차트 보여줘`
2. `용산구 리본 3개, 1인 3만 원 이하, 주차 가능한 양식당 찾아줘` (0건 → 조건 완화)
3. `리본 3개 선정 기준과 8명 단체 예약 시 노쇼 주의사항 알려줘` (RAG 출처 표시)

## 배포 (Streamlit Community Cloud)
- 배포에는 `requirements.txt`와 `packages.txt`(한글 폰트)를 사용합니다. `requirements_role_a.txt`는 역할 A 단독 테스트용입니다.
- API 키는 앱 설정의 Secrets에 `GEMINI_API_KEY = "..."` 형태로 등록합니다. 저장소에는 올리지 않습니다.

## 데이터 출처
`data/DATA_SOURCES.md` 참고 (자체 정리 데이터 52곳, 조사일 2026-12-11, 크롤링 미사용).
