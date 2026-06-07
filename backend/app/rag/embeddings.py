import logging
import numpy as np
from typing import List
from langchain_core.embeddings import Embeddings
from app.core.config import settings

logger = logging.getLogger("council_of_minds.rag.embeddings")


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """
    L2-normalize a batch of embedding vectors.
    Each row is divided by its Euclidean norm.
    A zero-norm guard prevents division-by-zero on degenerate inputs.
    """
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return vectors / norms


class LocalSentenceTransformerEmbeddings(Embeddings):
    """
    LangChain-compatible wrapper around SentenceTransformer(settings.EMBEDDING_MODEL).

    All document and query embeddings are L2-normalized before being returned so
    that FAISS IndexFlatL2 distances map directly to cosine similarity:
        cosine_similarity = 1.0 - (l2_squared_distance / 2.0)
    """

    def __init__(self, model_name: str = settings.EMBEDDING_MODEL):
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            logger.info(f"RAG Embeddings: Lazy loading SentenceTransformer('{self.model_name}') on CPU...")
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name, device="cpu")
            logger.info("RAG Embeddings: Embeddings model loaded. All vectors will be L2-normalized.")
        return self._model

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Encode and L2-normalize a batch of document texts."""
        model = self._get_model()
        raw = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        normalized = _l2_normalize(raw.astype(np.float32))
        return [row.tolist() for row in normalized]

    def embed_query(self, text: str) -> List[float]:
        """Encode and L2-normalize a single query string."""
        model = self._get_model()
        raw = model.encode([text], show_progress_bar=False, convert_to_numpy=True)
        normalized = _l2_normalize(raw.astype(np.float32))
        return normalized[0].tolist()


_embeddings_instance = None


def get_embeddings_model() -> LocalSentenceTransformerEmbeddings:
    """Returns a singleton, CPU-bound, L2-normalizing SentenceTransformer embeddings instance."""
    global _embeddings_instance
    if _embeddings_instance is None:
        _embeddings_instance = LocalSentenceTransformerEmbeddings(settings.EMBEDDING_MODEL)
    return _embeddings_instance

