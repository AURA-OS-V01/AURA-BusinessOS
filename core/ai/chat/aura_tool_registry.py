
from __future__ import annotations

from typing import Any, Dict

from core.memory.business_memory import BusinessMemory

from core.memory.vector_memory import VectorBusinessMemory

class AURAToolRegistry:

    """

    Central business-intelligence tool layer for AURA.

    These tools are deterministic where possible.

    Gemini interprets their results; it does not invent them.

    """

    def __init__(self, business):

        self.business = business

        self.business_memory = BusinessMemory()

        self.vector_memory = VectorBusinessMemory()

    # =========================================================

    # BUSINESS MEMORY

    # =========================================================

    def store_business_memory(

        self,

        insight: str,

    ) -> Dict[str, Any]:

        """Store a durable business fact, lesson, or operational insight."""

        insight = insight.strip()

        if not insight:

            return {

                "stored": False,

                "reason": "Memory cannot be empty.",

            }

        self.business_memory.store(

            self.business.id,

            insight,

        )

        self.vector_memory.store(

            self.business.id,

            insight,

            metadata={

                "source": "aura_chat",

                "business_id": self.business.id,

            },

        )

        return {

            "stored": True,

            "memory": insight,

        }

    def search_business_memory(

        self,

        query: str,

        limit: int = 5,

    ) -> Dict[str, Any]:

        """Semantically search durable memory for relevant business context."""

        memories = self.vector_memory.semantic_search(

            self.business.id,

            query,

            n_results=limit,

        )

        return {

            "query": query,

            "memories": memories,

            "count": len(memories),

        }

    def delete_business_memory(

        self,

        insight: str,

    ) -> Dict[str, Any]:

        """Delete a durable business memory from all memory stores."""

        insight = insight.strip()

        if not insight:

            return {

                "deleted": False,

                "reason": "Memory cannot be empty.",

            }

        file_deleted = self.business_memory.delete(

            self.business.id,

            insight,

        )

        vector_deleted = self.vector_memory.delete(

            self.business.id,

            insight,

        )

        return {

            "deleted": (

                file_deleted or vector_deleted

            ),

            "memory": insight,

            "file_deleted": file_deleted,

            "vector_deleted": vector_deleted,

        }

    def update_business_memory(

        self,

        old_insight: str,

        new_insight: str,

    ) -> Dict[str, Any]:

        """Replace a durable business memory in all memory stores."""

        old_insight = old_insight.strip()

        new_insight = new_insight.strip()

        if not old_insight or not new_insight:

            return {

                "updated": False,

                "reason": "Old and new memory cannot be empty.",

            }

        file_updated = self.business_memory.update(

            self.business.id,

            old_insight,

            new_insight,

        )

        vector_updated = self.vector_memory.update(

            self.business.id,

            old_insight,

            new_insight,

        )

        return {

            "updated": (

                file_updated or vector_updated

            ),

            "old_memory": old_insight,

            "new_memory": new_insight,

            "file_updated": file_updated,

            "vector_updated": vector_updated,

        }

    def get_recent_business_memories(

        self,

        limit: int = 5,

    ) -> Dict[str, Any]:

        """Return recently stored durable business memories."""

        memories = self.business_memory.retrieve(

            self.business.id,

            limit=limit,

        )

        return {

            "memories": memories,

            "count": len(memories),

        }

    # =========================================================

    # BUSINESS OVERVIEW

    # =========================================================

    def get_business_overview(self) -> Dict[str, Any]:

        """Return authoritative current business information."""

        metrics = self.business.metrics

        return {

            "business": {

                "id": self.business.id,

                "name": self.business.name,

                "industry": self.business.industry,

                "location": self.business.location,

                "stage": self.business.stage,

                "goals": list(self.business.goals),

            },

            "metrics": metrics.model_dump(),

            "derived": {

                "net_profit": metrics.net_profit,

                "profit_margin": metrics.profit_margin,

            },

        }

    # =========================================================

    # HEALTH

    # =========================================================

    def get_business_health(self) -> Dict[str, Any]:

        """Return the deterministic business health assessment."""

        from core.business.business_health import (

            BusinessHealthEngine,

        )

        engine = BusinessHealthEngine()

        return engine.calculate_health_score(

            self.business.metrics

        )

    # =========================================================

    # TRENDS

    # =========================================================

    def get_business_trends(self) -> Dict[str, Any]:

        """Return historical business trends and growth rates."""

        return {

            "revenue_growth_rate":

                self.business.revenue_growth_rate(),

            "expense_growth_rate":

                self.business.expense_growth_rate(),

            "customer_growth_rate":

                self.business.customer_growth_rate(),

            "history": [

                snapshot.model_dump()

                for snapshot

                in self.business.metric_history

            ],

        }

    # =========================================================

    # RECOMMENDATIONS

    # =========================================================

    def get_business_recommendations(

        self,

    ) -> Dict[str, Any]:

        """Return evidence-based deterministic recommendations."""

        from core.business.recommendations.business_recommendation_engine import (

            BusinessRecommendationEngine,

        )

        health = self.get_business_health()

        engine = BusinessRecommendationEngine()

        recommendations = engine.generate(

            self.business,

            health,

        )

        return {

            "recommendations": recommendations,

        }

    # =========================================================

    # COMPLETE INTELLIGENCE

    # =========================================================

    def get_business_intelligence(

        self,

    ) -> Dict[str, Any]:

        """

        Return a complete business intelligence snapshot.

        This is useful when the user asks broad questions such as:

        "How is my business doing?"

        "Give me a business update."

        "What's going on with the company?"

        """

        return {

            "overview":

                self.get_business_overview(),

            "health":

                self.get_business_health(),

            "trends":

                self.get_business_trends(),

            "recommendations":

                self.get_business_recommendations(),

        }

    # =========================================================

    # GEMINI ADAPTER

    # =========================================================

    def names(self):

        return [

            "store_business_memory",

            "delete_business_memory",

            "update_business_memory",

            "search_business_memory",

            "get_recent_business_memories",

            "get_business_overview",

            "get_business_health",

            "get_business_trends",

            "get_business_recommendations",

            "get_business_intelligence",

        ]

    def descriptions(self):

        return {

            "store_business_memory": (

                "Store a durable business fact, customer pattern, "

                "operational lesson, decision, or other information "

                "the user explicitly wants AURA to remember."

            ),

            "delete_business_memory": (

                "Delete a specific durable business memory when the "

                "user explicitly asks AURA to forget, remove, or erase it."

            ),

            "search_business_memory": (

                "Search AURA's durable business memory semantically "

                "for information relevant to the user's question."

            ),

            "get_recent_business_memories": (

                "Retrieve recently stored durable business memories."

            ),

            "get_business_overview": (

                "Get the current authoritative business "

                "profile and measurable business metrics."

            ),

            "get_business_health": (

                "Calculate the deterministic business "

                "health score, strengths, risks, and "

                "component scores."

            ),

            "get_business_trends": (

                "Get historical business metrics and "

                "revenue, expense, and customer growth rates."

            ),

            "get_business_recommendations": (

                "Get evidence-based business recommendations "

                "generated from deterministic business metrics."

            ),

            "get_business_intelligence": (

                "Get a complete business intelligence snapshot "

                "containing current metrics, health, trends, "

                "and evidence-based recommendations."

            ),

        }

    def for_gemini(self):

        return {

            "store_business_memory":

                self.store_business_memory,

            "delete_business_memory":

                self.delete_business_memory,

            

            "update_business_memory": self.update_business_memory,
"search_business_memory":

                self.search_business_memory,

            "get_recent_business_memories":

                self.get_recent_business_memories,

            "get_business_overview":

                self.get_business_overview,

            "get_business_health":

                self.get_business_health,

            "get_business_trends":

                self.get_business_trends,

            "get_business_recommendations":

                self.get_business_recommendations,

            "get_business_intelligence":

                self.get_business_intelligence,

        }

