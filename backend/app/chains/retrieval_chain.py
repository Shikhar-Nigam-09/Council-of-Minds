"""
chains/retrieval_chain.py
─────────────────────────
Low-level FAISS similarity-search chain for the Council of Minds RAG pipeline.

Design guarantees:
  • Operates on the user's isolated vector store directory.
  • Query embeddings are already L2-normalized by LocalSentenceTransformerEmbeddings,
    so no extra normalization is needed here.
  • FAISS IndexFlatL2 on L2-normalized vectors satisfies:
        d²  =  ‖a − b‖²  =  2 − 2·cos(θ)
    → cosine_similarity = 1.0 − d² / 2.0
  • Scores are clamped to [0.0, 1.0] and results are returned sorted best-first.
"""

import os
import logging
from typing import Any, Dict, List

import numpy as np
from langchain_community.vectorstores import FAISS

from app.core.config import settings
from app.rag.embeddings import get_embeddings_model

logger = logging.getLogger("council_of_minds.chains.retrieval_chain")


def _cosine_from_l2sq(l2_sq: float) -> float:
    """
    Convert a FAISS squared-L2 distance (on L2-normalized vectors) to a
    cosine similarity score in the range [0.0, 1.0].

    For unit vectors:  ‖a − b‖² = 2 − 2·cos(θ)
                       cos(θ)   = 1 − ‖a − b‖² / 2
    """
    score = 1.0 - (float(l2_sq) / 2.0)
    return float(max(0.0, min(1.0, score)))


class UserFAISSRetrievalChain:
    """
    Retrieval chain for one user's isolated FAISS vector store.

    Responsibilities:
      1. Load the user's persisted FAISS index from disk.
      2. Accept a natural-language query string.
      3. Return the top-K most relevant chunks together with their source
         metadata and cosine similarity scores.

    This class is intentionally synchronous; callers in the service layer wrap
    it with ``asyncio.to_thread`` to avoid blocking the event loop.
    """

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self.embeddings = get_embeddings_model()
        self.index_path: str = os.path.join(settings.VECTOR_STORE_PATH, user_id)

    # ------------------------------------------------------------------ #
    # Public interface                                                     #
    # ------------------------------------------------------------------ #

    def has_index(self) -> bool:
        """Return True only when a persisted FAISS index exists for this user."""
        return os.path.isfile(os.path.join(self.index_path, "index.faiss"))

    from app.core.logging import track_performance

    @track_performance(task_name="faiss_retrieval")
    async def search(self, query: str, limit: int = 4) -> List[Dict[str, Any]]:
        """
        Perform a similarity search against the user's FAISS index with caching.
        """
        if not self.has_index():
            return []
            
        import hashlib
        from app.core.cache import cache

        # TIER 2 CACHE: Check if we already have retrieval results for this exact user+query
        query_hash = hashlib.md5(query.encode("utf-8")).hexdigest()
        retrieval_cache_key = f"ret:{self.user_id}:{query_hash}"
        cached_results = cache.get(retrieval_cache_key)
        
        if cached_results is not None:
            logger.info("RetrievalChain: CACHE HIT for retrieval results. Bypassing FAISS.")
            return cached_results

        # TIER 1 CACHE: Check if we have the embedding for this query
        emb_cache_key = f"emb:{query_hash}"
        query_vector = cache.get(emb_cache_key)
        
        if query_vector is None:
            # embed_query already returns an L2-normalized unit vector
            query_vector = self.embeddings.embed_query(query)
            cache.set(emb_cache_key, query_vector)
            logger.info("RetrievalChain: Computed and cached query embedding.")
        else:
            logger.info("RetrievalChain: CACHE HIT for query embedding. Bypassing embedding model.")

        logger.info("RetrievalChain: Loading FAISS index from %s", self.index_path)
        
        # LAZY LOAD heavy FAISS logic
        import asyncio
        from langchain_community.vectorstores import FAISS
        
        def _do_search():
            db = FAISS.load_local(
                self.index_path,
                self.embeddings,
                allow_dangerous_deserialization=True,
            )
            query_np = np.array(query_vector, dtype=np.float32)
            # similarity_search_with_score_by_vector returns (Document, l2_sq_distance) pairs
            return db.similarity_search_with_score_by_vector(query_np.tolist(), k=limit)

        raw_results = await asyncio.to_thread(_do_search)

        results: List[Dict[str, Any]] = []
        for doc, l2_sq in raw_results:
            cosine_score = _cosine_from_l2sq(l2_sq)
            results.append(
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": round(cosine_score, 4),
                }
            )

        # Guarantee descending-score ordering
        results.sort(key=lambda r: r["score"], reverse=True)
        
        # Save to Tier 2 cache
        cache.set(retrieval_cache_key, results)
        
        return results
