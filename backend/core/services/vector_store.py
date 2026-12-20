# core/services/vector_store.py
"""
Local knowledge base for uploaded notes and past papers (replaces Pinecone; no API key).

  PDF -> text (pypdf) -> overlapping chunks -> 384-number vectors (all-MiniLM-L6-v2 via
  onnxruntime) -> rows in the DocumentChunk table of db.sqlite3.

Searching embeds the question the same way and ranks the stored chunks by cosine similarity.
The embedding model (about 90 MB) lives in backend/llm_model/all-MiniLM-L6-v2/ and is
downloaded once by `python manage.py download_llm` (or on first use).
"""
import logging
import os
import threading
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)

EMBED_REPO = os.environ.get('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
if '/' not in EMBED_REPO:
    EMBED_REPO = f'sentence-transformers/{EMBED_REPO}'
EMBED_DIR = Path(__file__).resolve().parents[2] / 'llm_model' / EMBED_REPO.split('/')[-1]
EMBED_FILES = ('tokenizer.json', 'onnx/model.onnx')

# The embedding model reads at most 256 tokens (~190 words), so chunks are kept around that size
CHUNK_WORDS = 180
CHUNK_OVERLAP = 30


# ── Embedding model ────────────────────────────────────────────────────────────

def download_embedder() -> Path:
    """Fetch the embedding model's two files into EMBED_DIR (skips files already there)."""
    from huggingface_hub import hf_hub_download

    for name in EMBED_FILES:
        if not (EMBED_DIR / name).exists():
            hf_hub_download(EMBED_REPO, name, local_dir=str(EMBED_DIR))
    return EMBED_DIR


class _OnnxEmbedder:
    """all-MiniLM-L6-v2 through onnxruntime: normalised mean-pooled vectors, as
    sentence-transformers would produce, without PyTorch."""

    def __init__(self, model_dir: Path):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(str(model_dir / 'tokenizer.json'))
        self._tokenizer.enable_truncation(max_length=256)
        self._session = ort.InferenceSession(
            str(model_dir / 'onnx' / 'model.onnx'), providers=['CPUExecutionProvider'])
        self._input_names = {i.name for i in self._session.get_inputs()}

    def encode(self, texts: List[str]) -> np.ndarray:
        self._tokenizer.enable_padding()
        encs = self._tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in encs], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        feeds = {'input_ids': ids, 'attention_mask': mask, 'token_type_ids': np.zeros_like(ids)}
        hidden = self._session.run(None, {k: v for k, v in feeds.items() if k in self._input_names})[0]
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
        return (pooled / np.linalg.norm(pooled, axis=1, keepdims=True)).astype(np.float32)


_embedder: Optional[_OnnxEmbedder] = None
_embedder_lock = threading.Lock()


def get_embedder() -> _OnnxEmbedder:
    global _embedder
    with _embedder_lock:
        if _embedder is None:
            _embedder = _OnnxEmbedder(download_embedder())
            logger.warning(f"Search model ready ({EMBED_REPO.split('/')[-1]}).")
    return _embedder


# ── PDF text ───────────────────────────────────────────────────────────────────

def extract_text_from_pdf(file_path: str) -> str:
    from pypdf import PdfReader

    reader = PdfReader(file_path)
    return '\n'.join((page.extract_text() or '') for page in reader.pages)


def chunk_text(text: str, size: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> List[str]:
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        chunk = ' '.join(words[start:start + size])
        if chunk.strip():
            chunks.append(chunk)
        start += size - overlap
    return chunks


# ── Store / search / delete ────────────────────────────────────────────────────

def index_document(file_path: str, doc_id: str, doc_type: str, title: str = '') -> int:
    """Replace the stored chunks of one document with fresh ones from its PDF.
    Returns the number of chunks stored (0 if the PDF has no extractable text)."""
    from core.models import DocumentChunk

    chunks = chunk_text(extract_text_from_pdf(file_path))
    DocumentChunk.objects.filter(doc_id=doc_id).delete()
    if not chunks:
        logger.warning(f"No text could be read from {file_path} (scanned images?)")
        return 0

    embedder = get_embedder()
    rows = []
    for start in range(0, len(chunks), 32):
        batch = chunks[start:start + 32]
        for i, (text, vec) in enumerate(zip(batch, embedder.encode(batch)), start):
            rows.append(DocumentChunk(doc_id=doc_id, doc_type=doc_type, title=title,
                                      chunk_index=i, text=text, embedding=vec.tobytes()))
    DocumentChunk.objects.bulk_create(rows, batch_size=500)
    logger.warning(f"Indexed {len(rows)} chunks for {doc_type} '{title}'")
    return len(rows)


def search(query_text: str, doc_ids: Optional[List[str]] = None, top_k: int = 5,
           doc_type: Optional[str] = None) -> List[Dict]:
    """Most similar stored chunks to query_text, best first, optionally limited to some
    documents. Each result: {'doc_id', 'title', 'chunk_index', 'text', 'score'}."""
    from core.models import DocumentChunk

    qs = DocumentChunk.objects.all()
    if doc_ids is not None:
        qs = qs.filter(doc_id__in=[str(d) for d in doc_ids])
    if doc_type:
        qs = qs.filter(doc_type=doc_type)
    rows = list(qs.values('doc_id', 'title', 'chunk_index', 'text', 'embedding'))
    if not rows:
        return []

    matrix = np.stack([np.frombuffer(r['embedding'], dtype=np.float32) for r in rows])
    scores = matrix @ get_embedder().encode([query_text])[0]
    best = np.argsort(-scores)[:top_k]
    return [{**{k: rows[i][k] for k in ('doc_id', 'title', 'chunk_index', 'text')},
             'score': float(scores[i])} for i in best]


def document_chunks(doc_id: str, limit: int) -> List[str]:
    """The first `limit` chunks of one document, in reading order."""
    from core.models import DocumentChunk

    return list(DocumentChunk.objects.filter(doc_id=str(doc_id))
                .order_by('chunk_index').values_list('text', flat=True)[:limit])


def delete_document(doc_id: str) -> None:
    from core.models import DocumentChunk

    DocumentChunk.objects.filter(doc_id=str(doc_id)).delete()
