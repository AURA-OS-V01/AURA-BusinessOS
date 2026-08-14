
import uuid

from typing import List

import chromadb

from core.memory.local_embedding import AURALocalEmbeddingFunction

class VectorUserMemory:

    """

    Semantic personal memory isolated by user_id.

    Uses a collection namespace that is completely separate from

    business-memory collections.

    """

    def __init__(self, persist_dir="aura_platform/user_vector_store", embedding_fn=None):

        self.persist_dir = persist_dir

        self.client = chromadb.PersistentClient(

            path=self.persist_dir

        )

        self.embedding_fn = embedding_fn or AURALocalEmbeddingFunction()

    @staticmethod

    def _safe_user_id(user_id: str) -> str:

        safe = "".join(

            character

            if character.isalnum()

            else "_"

            for character in user_id.lower()

        )

        safe = safe.strip("_")

        if not safe:

            raise ValueError("Invalid user_id.")

        return safe

    def _get_collection(self, user_id: str):

        safe_user_id = self._safe_user_id(user_id)

        return self.client.get_or_create_collection(

            name=f"user_memory_{safe_user_id}",

            embedding_function=self.embedding_fn,

        )

    def store(

        self,

        user_id: str,

        memory: str,

        metadata: dict = None,

    ) -> bool:

        memory = memory.strip()

        if not memory:

            return False

        collection = self._get_collection(user_id)

        existing = collection.get(

            include=["documents"]

        )

        documents = (

            existing.get("documents", [])

            or []

        )

        normalized = memory.casefold()

        for document in documents:

            if (

                isinstance(document, str)

                and document.strip().casefold() == normalized

            ):

                return False

        collection.add(

            ids=[str(uuid.uuid4())],

            documents=[memory],

            metadatas=[

                metadata

                or {

                    "source": "aura_personal_memory",

                    "user_id": user_id,

                }

            ],

        )

        return True

    def semantic_search(

        self,

        user_id: str,

        query: str,

        n_results: int = 5,

    ) -> List[str]:

        query = query.strip()

        if not query:

            return []

        try:

            collection = self._get_collection(user_id)

            count = collection.count()

            if count == 0:

                return []

            results = collection.query(

                query_texts=[query],

                n_results=min(n_results, count),

            )

            documents = results.get(

                "documents",

                [[]],

            )

            return (

                documents[0]

                if documents

                else []

            )

        except Exception:

            return []

    def delete(

        self,

        user_id: str,

        memory: str,

    ) -> bool:

        normalized = memory.strip().casefold()

        if not normalized:

            return False

        collection = self._get_collection(user_id)

        data = collection.get(

            include=["documents"]

        )

        ids = data.get("ids", []) or []

        documents = (

            data.get("documents", [])

            or []

        )

        matching_ids = [

            memory_id

            for memory_id, document in zip(

                ids,

                documents,

            )

            if (

                isinstance(document, str)

                and document.strip().casefold() == normalized

            )

        ]

        if not matching_ids:

            return False

        collection.delete(ids=matching_ids)

        return True

    def update(

        self,

        user_id: str,

        old_memory: str,

        new_memory: str,

    ) -> bool:

        old_normalized = old_memory.strip().casefold()

        new_memory = new_memory.strip()

        if not old_normalized or not new_memory:

            return False

        collection = self._get_collection(user_id)

        data = collection.get(

            include=[

                "documents",

                "metadatas",

            ]

        )

        ids = data.get("ids", []) or []

        documents = (

            data.get("documents", [])

            or []

        )

        metadatas = (

            data.get("metadatas", [])

            or []

        )

        new_normalized = new_memory.casefold()

        for document in documents:

            if (

                isinstance(document, str)

                and document.strip().casefold() == new_normalized

                and document.strip().casefold() != old_normalized

            ):

                return False

        for memory_id, document, metadata in zip(

            ids,

            documents,

            metadatas,

        ):

            if (

                isinstance(document, str)

                and document.strip().casefold() == old_normalized

            ):

                collection.update(

                    ids=[memory_id],

                    documents=[new_memory],

                    metadatas=[

                        metadata

                        or {

                            "source": "aura_personal_memory",

                            "user_id": user_id,

                        }

                    ],

                )

                return True

        return False

    def retrieve_all(

        self,

        user_id: str,

    ) -> List[str]:

        try:

            collection = self._get_collection(user_id)

            data = collection.get(

                include=["documents"]

            )

            return (

                data.get("documents", [])

                or []

            )

        except Exception:

            return []
