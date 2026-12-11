import logging
import math
from typing import List

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class SemanticSimilarityService:
    """Generates semantic embeddings and computes cosine similarity.

    Uses SentenceTransformers (`all-MiniLM-L6-v2`) when available, with a deterministic
    normalized HashingVectorizer fallback so offline/test environments work reliably.
    """

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._st_model = None
        self._st_attempted = False
        self._fallback_vectorizer = HashingVectorizer(
            n_features=384,
            ngram_range=(1, 2),
            alternate_sign=False,
            norm="l2",
        )

    def _load_sentence_transformer(self):
        if self._st_attempted:
            return self._st_model
        self._st_attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(self.model_name)
            logger.info("Loaded SentenceTransformer model: %s", self.model_name)
        except Exception as exc:
            logger.warning(
                "SentenceTransformer (%s) unavailable (%s); using HashingVectorizer fallback.",
                self.model_name,
                exc,
            )
            self._st_model = None
        return self._st_model

    def generate_embedding(self, text: str) -> List[float]:
        cleaned = (text or "").strip()
        if not cleaned:
            return [0.0] * 384

        model = self._load_sentence_transformer()
        if model is not None:
            try:
                vec = model.encode(cleaned, normalize_embeddings=True)
                return [float(x) for x in vec.tolist()]
            except Exception as exc:
                logger.warning("SentenceTransformer encode failed (%s); falling back.", exc)

        sparse = self._fallback_vectorizer.transform([cleaned])
        dense = sparse.toarray()[0]
        return [float(x) for x in dense.tolist()]

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        a = np.asarray(vec_a, dtype=np.float64)
        b = np.asarray(vec_b, dtype=np.float64)
        norm_a = float(np.linalg.norm(a))
        norm_b = float(np.linalg.norm(b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        sim = float(np.dot(a, b) / (norm_a * norm_b))
        if math.isnan(sim):
            return 0.0
        return max(0.0, min(1.0, sim))

    def compute_text_similarity(self, text_a: str, text_b: str) -> float:
        emb_a = self.generate_embedding(text_a)
        emb_b = self.generate_embedding(text_b)
        return self.cosine_similarity(emb_a, emb_b)

