"""Small, deterministic embeddings that keep AURA memory available offline.

The original Chroma default downloads an ONNX model the first time it is used.
That is a fragile runtime dependency for local installs, test environments, and
low-connectivity deployments.  This feature-hashing embedder is intentionally
lightweight: it needs no model download, does not send memory text anywhere,
and produces stable 384-dimensional vectors compatible with existing stores.

It is a dependable local baseline, not a replacement for a production-grade
multilingual embedding service.  The constructor hooks in the vector stores
still allow a stronger embedding function to be injected later.
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from collections import Counter
from typing import Any

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings


_TOKEN_RE = re.compile(r"[a-z0-9]+")

_CONCEPTS = {
    "buyer": "customer",
    "buyers": "customer",
    "client": "customer",
    "clients": "customer",
    "customers": "customer",
    "complain": "problem",
    "complained": "problem",
    "complaining": "problem",
    "complaint": "problem",
    "complaints": "problem",
    "issues": "problem",
    "pain": "problem",
    "problems": "problem",
    "friday": "weekend",
    "saturday": "weekend",
    "sunday": "weekend",
    "weekends": "weekend",
    "busiest": "demand",
    "busy": "demand",
    "peak": "demand",
    "hobbies": "interest",
    "hobby": "interest",
    "enjoy": "interest",
    "enjoys": "interest",
    "liked": "interest",
    "likes": "interest",
    "love": "interest",
    "loves": "interest",
    "cars": "vehicle",
    "car": "vehicle",
    "vehicles": "vehicle",
    "sales": "revenue",
    "income": "revenue",
    "cost": "expense",
    "costs": "expense",
    "expenses": "expense",
    "staff": "team",
    "employee": "team",
    "employees": "team",
    "worker": "team",
    "workers": "team",
}


def _normalized_tokens(value: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", str(value or ""))
    normalized = "".join(character for character in normalized if not unicodedata.combining(character))
    tokens = _TOKEN_RE.findall(normalized.casefold())
    return [_CONCEPTS.get(token, token) for token in tokens]


class AURALocalEmbeddingFunction(EmbeddingFunction[Documents]):
    """Private, no-download semantic baseline for AURA's local memory."""

    def __init__(self, dimensions: int = 384) -> None:
        if dimensions < 64:
            raise ValueError("dimensions must be at least 64")
        self.dimensions = int(dimensions)

    @staticmethod
    def name() -> str:
        # Chroma treats ``default`` as the compatibility name when an existing
        # collection was created by its bundled MiniLM embedder.  Keeping that
        # name lets AURA open a user's current 384-dimension collections while
        # replacing only the runtime text-to-vector function.
        return "default"

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "AURALocalEmbeddingFunction":
        return AURALocalEmbeddingFunction(dimensions=int(config.get("dimensions", 384)))

    def get_config(self) -> dict[str, Any]:
        return {"dimensions": self.dimensions}

    def default_space(self) -> str:
        return "cosine"

    @staticmethod
    def _index(feature: str, dimensions: int) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big", signed=False)
        return value % dimensions, -1.0 if value & 1 else 1.0

    def _embed_one(self, value: str) -> list[float]:
        tokens = _normalized_tokens(value)
        features: Counter[str] = Counter()

        for token in tokens:
            features[f"token:{token}"] += 1.0
            if len(token) >= 4:
                padded = f"^{token}$"
                for index in range(len(padded) - 2):
                    features[f"char:{padded[index:index + 3]}"] += 0.18

        for left, right in zip(tokens, tokens[1:]):
            features[f"pair:{left}:{right}"] += 0.55

        vector = [0.0] * self.dimensions
        for feature, weight in features.items():
            index, sign = self._index(feature, self.dimensions)
            vector[index] += float(weight) * sign

        magnitude = math.sqrt(sum(component * component for component in vector))
        if magnitude == 0:
            vector[0] = 1.0
            return vector
        return [component / magnitude for component in vector]

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_one(document) for document in input]
