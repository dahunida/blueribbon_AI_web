"""도구 2 (역할 A): RAG 가이드·규정 문서 검색 (LangChain 미사용)."""
from pathlib import Path
import re
import numpy as np

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
MIN_SIMILARITY_THRESHOLD = 0.12


def _load_pdf_chunks() -> list[dict]:
    """docs/ 폴더의 PDF 문서를 페이지 단위로 읽어 청크 목록을 생성합니다."""
    chunks: list[dict] = []
    if not DOCS_DIR.exists():
        return chunks

    pdf_files = sorted(DOCS_DIR.glob("*.pdf"))
    if not pdf_files:
        return chunks

    from pypdf import PdfReader

    for pdf_path in pdf_files:
        reader = PdfReader(str(pdf_path))
        for page_idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if not text:
                continue
            # 줄바꿈 정리 후 400~550자 단위로 청킹
            lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not re.match(r"^-\s*\d+\s*-$", ln.strip())]
            buffer = ""
            section_title = lines[0][:40] if lines else f"{page_idx}쪽"
            for ln in lines:
                if re.match(r"^\d+\.\s+", ln):
                    if buffer:
                        chunks.append(
                            {
                                "doc_name": pdf_path.name,
                                "page": page_idx,
                                "section": section_title,
                                "content": buffer.strip(),
                            }
                        )
                        buffer = ""
                    section_title = ln[:45]
                if len(buffer) + len(ln) <= 480:
                    buffer = f"{buffer}\n{ln}".strip()
                else:
                    if buffer:
                        chunks.append(
                            {
                                "doc_name": pdf_path.name,
                                "page": page_idx,
                                "section": section_title,
                                "content": buffer.strip(),
                            }
                        )
                    buffer = ln
            if buffer:
                chunks.append(
                    {
                        "doc_name": pdf_path.name,
                        "page": page_idx,
                        "section": section_title,
                        "content": buffer.strip(),
                    }
                )
    return chunks


def _tokenize(text: str) -> list[str]:
    """한국어/영어 공백 및 문자 2-gram 토큰화."""
    cleaned = re.sub(r"[^0-9a-zA-Z가-힣\s]", " ", text.lower())
    words = [w for w in cleaned.split() if len(w) >= 2]
    tokens = []
    for w in words:
        tokens.append(w)
        if len(w) >= 3:
            for i in range(len(w) - 1):
                tokens.append(w[i : i + 2])
    return tokens


def search_dining_guides(query: str, top_k: int = 3) -> dict:
    """RAG 문서에서 질의와 관련된 근거 조각을 검색해 문서명과 쪽수를 반환합니다."""
    try:
        if not query or not query.strip():
            return {"ok": False, "data": None, "error": "검색 질의(query)는 비어 있을 수 없습니다."}
        if not (1 <= top_k <= 5):
            return {"ok": False, "data": None, "error": "top_k는 1~5 사이여야 합니다."}

        chunks = _load_pdf_chunks()
        if not chunks:
            return {"ok": True, "data": {"query": query, "chunks": []}, "error": None}

        docs_tokens = [_tokenize(c["content"]) for c in chunks]
        query_tokens = _tokenize(query)
        vocab = sorted(set(query_tokens).union(*docs_tokens))
        if not vocab or not query_tokens:
            return {"ok": True, "data": {"query": query, "chunks": []}, "error": None}

        word_to_idx = {w: i for i, w in enumerate(vocab)}
        n_docs = len(docs_tokens)
        df = np.zeros(len(vocab), dtype=float)
        for tokens in docs_tokens:
            for w in set(tokens):
                df[word_to_idx[w]] += 1.0
        idf = np.log((n_docs + 1.0) / (df + 1.0)) + 1.0

        def to_vec(tokens: list[str]) -> np.ndarray:
            vec = np.zeros(len(vocab), dtype=float)
            for w in tokens:
                if w in word_to_idx:
                    vec[word_to_idx[w]] += 1.0
            vec *= idf
            norm = np.linalg.norm(vec)
            return vec / norm if norm > 0 else vec

        q_vec = to_vec(query_tokens)
        scored = []
        for chunk, tokens in zip(chunks, docs_tokens):
            d_vec = to_vec(tokens)
            score = float(np.dot(q_vec, d_vec))
            if score >= MIN_SIMILARITY_THRESHOLD:
                scored.append({**chunk, "score": round(score, 3)})

        scored.sort(key=lambda x: x["score"], reverse=True)
        return {
            "ok": True,
            "data": {"query": query, "chunks": scored[:top_k]},
            "error": None,
        }
    except Exception as exc:
        return {"ok": False, "data": None, "error": f"RAG 문서 검색 중 오류 발생: {exc}"}
