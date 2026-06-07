"""
services/retrieval_service.py
─────────────────────────────
Async service layer that wraps UserFAISSRetrievalChain for use inside
FastAPI route handlers and the upcoming multi-agent orchestrator.

Usage example (inside an async route or agent service):

    from app.services.retrieval_service import RetrievalService

    results = await RetrievalService.retrieve_context(
        user_id=current_user.user_id,
        query="What is the Council of Minds architecture?",
        limit=4,
    )
    # results → [{"content": "...", "metadata": {...}, "score": 0.92}, ...]
"""

import asyncio
import logging
from typing import Any, Dict, List

from app.chains.retrieval_chain import UserFAISSRetrievalChain

logger = logging.getLogger("council_of_minds.services.retrieval_service")


class RetrievalService:
    """
    Stateless async facade over the synchronous FAISS retrieval chain.

    All blocking I/O and CPU work is delegated to a thread pool via
    ``asyncio.to_thread`` so the FastAPI event loop is never stalled.
    """

    @staticmethod
    async def retrieve_context(
        user_id: str,
        query: str,
        limit: int = 4,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the top-``limit`` most relevant document chunks for a query.

        Parameters
        ----------
        user_id : str
            UUID of the authenticated user whose vector store to search.
        query : str
            Natural-language question or search string.
        limit : int
            Maximum number of chunks to return (default: 4).

        Returns
        -------
        list[dict]
            Sorted best-first list of result dicts, each containing:
            - ``content``  (str)   – the raw chunk text
            - ``metadata`` (dict)  – document tracking fields:
                                     document_id, chunk_id, filename, …
            - ``score``    (float) – cosine similarity score in [0.0, 1.0]

        Returns ``[]`` if the user has no indexed documents, so callers never
        need to guard against None.
        """
        logger.info(
            "RetrievalService: retrieve_context called — user=%s, limit=%d",
            user_id,
            limit,
        )

        chain = UserFAISSRetrievalChain(user_id=user_id)

        if not chain.has_index():
            logger.warning(
                "RetrievalService: User %s has no FAISS index. "
                "Returning empty context. Have any documents been uploaded?",
                user_id,
            )
            return []

        # Run the synchronous FAISS search in a thread pool
        results: List[Dict[str, Any]] = await asyncio.to_thread(
            chain.search, query, limit
        )

        logger.info(
            "RetrievalService: Completed retrieval — %d chunk(s) returned for user %s.",
            len(results),
            user_id,
        )
        return results
