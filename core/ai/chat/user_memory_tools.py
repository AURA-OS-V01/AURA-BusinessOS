
from core.memory.user_memory import UserMemory

from core.memory.user_vector_memory import VectorUserMemory

class UserMemoryTools:

    """

    Production boundary for AURA personal memory.

    Personal memory access is allowed only when:

    - a valid user profile exists

    - Personal Intelligence is enabled

    """

    def __init__(

        self,

        user_profile,

        user_memory=None,

        vector_user_memory=None,

    ):

        self.user_profile = user_profile

        self.user_memory = (

            user_memory

            if user_memory is not None

            else UserMemory()

        )

        self.vector_user_memory = (

            vector_user_memory

            if vector_user_memory is not None

            else VectorUserMemory()

        )

    def _require_access(self):

        if self.user_profile is None:

            raise PermissionError(

                "Personal memory requires an authenticated user profile."

            )

        if not self.user_profile.personal_intelligence_enabled:

            raise PermissionError(

                "Personal Intelligence is disabled."

            )

        user_id = getattr(

            self.user_profile,

            "user_id",

            None,

        )

        if not user_id:

            raise PermissionError(

                "Personal memory requires a valid user_id."

            )

        return user_id

    def store_user_memory(

        self,

        memory: str,

    ):

        user_id = self._require_access()

        memory = memory.strip()

        if not memory:

            return {

                "success": False,

                "reason": "empty_memory",

            }

        stored_file = self.user_memory.store(

            user_id,

            memory,

        )

        stored_vector = self.vector_user_memory.store(

            user_id,

            memory,

        )

        if stored_file != stored_vector:

            # Keep both stores synchronized.

            if stored_file:

                self.user_memory.delete(

                    user_id,

                    memory,

                )

            if stored_vector:

                self.vector_user_memory.delete(

                    user_id,

                    memory,

                )

            raise RuntimeError(

                "Personal memory stores became inconsistent."

            )

        return {

            "success": stored_file,

            "memory": memory,

        }

    def search_user_memory(

        self,

        query: str,

        limit: int = 5,

    ):

        user_id = self._require_access()

        results = self.vector_user_memory.semantic_search(

            user_id,

            query,

            n_results=limit,

        )

        return {

            "results": results,

        }

    def get_recent_user_memories(

        self,

        limit: int = 5,

    ):

        user_id = self._require_access()

        return {

            "results": self.user_memory.retrieve(

                user_id,

                limit=limit,

            )

        }

    def delete_user_memory(

        self,

        memory: str,

    ):

        user_id = self._require_access()

        deleted_file = self.user_memory.delete(

            user_id,

            memory,

        )

        deleted_vector = self.vector_user_memory.delete(

            user_id,

            memory,

        )

        if deleted_file != deleted_vector:

            raise RuntimeError(

                "Personal memory stores became inconsistent during deletion."

            )

        return {

            "success": deleted_file,

            "memory": memory,

        }

    def update_user_memory(

        self,

        old_memory: str,

        new_memory: str,

    ):

        user_id = self._require_access()

        old_memory = old_memory.strip()

        new_memory = new_memory.strip()

        if not old_memory or not new_memory:

            return {

                "success": False,

                "reason": "invalid_memory",

            }

        # Runtime verification:

        # never trust the model to update a memory merely because

        # it supplied an old_memory argument.

        existing_memories = self.user_memory.retrieve_all(

            user_id

        )

        normalized_old = old_memory.casefold()

        exact_match = next(

            (

                memory

                for memory in existing_memories

                if memory.strip().casefold()

                == normalized_old

            ),

            None,

        )

        if exact_match is None:

            return {

                "success": False,

                "reason": "memory_not_found",

                "old_memory": old_memory,

            }

        updated_file = self.user_memory.update(

            user_id,

            exact_match,

            new_memory,

        )

        updated_vector = self.vector_user_memory.update(

            user_id,

            exact_match,

            new_memory,

        )

        if updated_file != updated_vector:

            raise RuntimeError(

                "Personal memory stores became inconsistent during update."

            )

        return {

            "success": updated_file,

            "old_memory": exact_match,

            "new_memory": new_memory,

        }

