# 블루리본 미식 추천 및 예산 판단 AI 에이전트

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
