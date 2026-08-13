import chromadb
from chromadb.utils import embedding_functions
from typing import List

class VectorBusinessMemory:
    """Provides vector-powered semantic search and persistent memory storage for each business entity."""
    
    def __init__(self, persist_dir="aura_platform/vector_store"):
        self.persist_dir = persist_dir
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()

    def _get_collection(self, business_id: str):
        safe_name = business_id.replace("-", "_").lower()
        return self.client.get_or_create_collection(
            name=f"memory_{safe_name}",
            embedding_function=self.embedding_fn
        )

    def store(

        self,

        business_id: str,

        insight: str,

        metadata: dict = None,

    ):

        """Store semantic memory without exact duplicates."""

        collection = self._get_collection(business_id)

        insight = insight.strip()

        if not insight:

            return False

        existing = collection.get(

            include=["documents"]

        )

        documents = (

            existing.get("documents", [])

            or []

        )

        normalized_insight = insight.casefold()

        for document in documents:

            if (

                isinstance(document, str)

                and document.strip().casefold()

                == normalized_insight

            ):

                return False

        import uuid

        memory_id = str(uuid.uuid4())

        meta = metadata or {

            "source": "manual_entry"

        }

        collection.add(

            documents=[insight],

            metadatas=[meta],

            ids=[memory_id],

        )

        return True

    def delete(

        self,

        business_id: str,

        insight: str,

    ) -> bool:

        """Delete an exact semantic memory."""

        collection = self._get_collection(business_id)

        data = collection.get(

            include=["documents"]

        )

        ids = data.get("ids", []) or []

        documents = data.get("documents", []) or []

        normalized = insight.strip().casefold()

        matching_ids = [

            memory_id

            for memory_id, document in zip(

                ids,

                documents,

            )

            if (

                isinstance(document, str)

                and document.strip().casefold()

                == normalized

            )

        ]

        if not matching_ids:

            return False

        collection.delete(

            ids=matching_ids

        )

        return True

    def semantic_search(self, business_id: str, query: str, n_results: int = 3) -> List[str]:
        """Performs semantic similarity search over historical memories."""
        try:
            collection = self._get_collection(business_id)
            count = collection.count()
            if count == 0:
                return []
            results = collection.query(
                query_texts=[query],
                n_results=min(n_results, count)
            )
            documents = results.get("documents", [[]])
            return documents[0] if documents else []
        except Exception:
            return []

    def retrieve_all(self, business_id: str) -> List[str]:
        try:
            collection = self._get_collection(business_id)
            data = collection.get()
            return data.get("documents", [])
        except Exception:
            return []
