
from typing import Any, Dict

from core.business.business_health import BusinessHealthEngine

from core.business.recommendations.business_recommendation_engine import (

    BusinessRecommendationEngine,

)

class BusinessTools:

    """

    Tools exposed to the AURA Chief of Staff agent.

    Gemini can request these tools, but the Python application

    remains responsible for executing them.

    """

    def __init__(self, business):

        self.business = business

        self.health_engine = BusinessHealthEngine()

        self.recommendation_engine = (

            BusinessRecommendationEngine()

        )

    # =========================================================

    # BUSINESS OVERVIEW

    # =========================================================

    def get_business_overview(self) -> Dict[str, Any]:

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

        return self.health_engine.calculate_health_score(

            self.business.metrics,

            business=self.business,

        )

    # =========================================================

    # GROWTH / HISTORY

    # =========================================================

    def get_business_trends(self) -> Dict[str, Any]:

        return {

            "revenue_growth_rate": (

                self.business.revenue_growth_rate()

            ),

            "expense_growth_rate": (

                self.business.expense_growth_rate()

            ),

            "customer_growth_rate": (

                self.business.customer_growth_rate()

            ),

            "history": [

                snapshot.model_dump()

                for snapshot

                in self.business.metric_history

            ],

        }

    # =========================================================

    # RECOMMENDATIONS

    # =========================================================

    def get_recommendations(self) -> Dict[str, Any]:

        health = self.get_business_health()

        recommendations = (

            self.recommendation_engine.generate(

                self.business,

                health,

            )

        )

        return {

            "health": health,

            "recommendations": recommendations,

        }

    # =========================================================

    # COMBINED BUSINESS INTELLIGENCE

    # =========================================================

    def get_business_intelligence(

        self,

    ) -> Dict[str, Any]:

        return {

            "overview": self.get_business_overview(),

            "health": self.get_business_health(),

            "trends": self.get_business_trends(),

            "recommendations": self.get_recommendations(),

        }

BUSINESS_TOOL_DECLARATIONS = [

    {

        "type": "function",

        "name": "get_business_overview",

        "description": (

            "Returns the business profile, current measurable "

            "metrics, net profit, and profit margin. Use this "

            "when the user asks about the business generally."

        ),

        "parameters": {

            "type": "object",

            "properties": {},

        },

    },

    {

        "type": "function",

        "name": "get_business_health",

        "description": (

            "Calculates the deterministic business health score "

            "and returns component scores, strengths, and risks."

        ),

        "parameters": {

            "type": "object",

            "properties": {},

        },

    },

    {

        "type": "function",

        "name": "get_business_trends",

        "description": (

            "Returns historical business snapshots and measured "

            "revenue, expense, and customer growth rates."

        ),

        "parameters": {

            "type": "object",

            "properties": {},

        },

    },

    {

        "type": "function",

        "name": "get_recommendations",

        "description": (

            "Returns deterministic, evidence-based business "

            "recommendations generated from actual business data."

        ),

        "parameters": {

            "type": "object",

            "properties": {},

        },

    },

    {

        "type": "function",

        "name": "get_business_intelligence",

        "description": (

            "Returns a combined overview of current metrics, "

            "health, historical trends, and recommendations."

        ),

        "parameters": {

            "type": "object",

            "properties": {},

        },

    },

]

def execute_business_tool(

    tools: BusinessTools,

    name: str,

    arguments: Dict[str, Any],

) -> Dict[str, Any]:

    """

    Execute a Gemini-requested business tool.

    Gemini does not execute the Python function itself.

    The application does.

    """

    del arguments  # Current tools take no arguments.

    handlers = {

        "get_business_overview":

            tools.get_business_overview,

        "get_business_health":

            tools.get_business_health,

        "get_business_trends":

            tools.get_business_trends,

        "get_recommendations":

            tools.get_recommendations,

        "get_business_intelligence":

            tools.get_business_intelligence,

    }

    handler = handlers.get(name)

    if handler is None:

        raise ValueError(

            f"Unknown business tool: {name}"

        )

    return handler()

