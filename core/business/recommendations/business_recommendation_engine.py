
from typing import Dict, List

from core.business.business_entity import BusinessEntity

class BusinessRecommendationEngine:

    """

    Generates evidence-based business recommendations from

    deterministic business metrics.

    This engine does NOT use an LLM.

    It identifies measurable conditions and produces structured

    recommendations that an AI agent can later explain.

    """

    def generate(

        self,

        business: BusinessEntity,

        health_data: dict,

    ) -> List[Dict]:

        recommendations = []

        metrics = business.metrics

        revenue_growth = business.revenue_growth_rate()

        expense_growth = business.expense_growth_rate()

        customer_growth = business.customer_growth_rate()

        # ---------------------------------------------------------

        # Revenue vs expense growth

        # ---------------------------------------------------------

        if (

            revenue_growth is not None

            and expense_growth is not None

            and expense_growth > revenue_growth

        ):

            recommendations.append({

                "type": "cost_control",

                "priority": "high",

                "title": "Review expense growth",

                "recommendation": (

                    "Review major expense categories before "

                    "increasing discretionary spending."

                ),

                "evidence": {

                    "revenue_growth_rate": revenue_growth,

                    "expense_growth_rate": expense_growth,

                },

                "reason": (

                    "Expenses are growing faster than revenue, "

                    "which can put pressure on future margins."

                ),

            })

        # ---------------------------------------------------------

        # Declining revenue

        # ---------------------------------------------------------

        if (

            revenue_growth is not None

            and revenue_growth < 0

        ):

            recommendations.append({

                "type": "revenue_recovery",

                "priority": "high",

                "title": "Investigate revenue decline",

                "recommendation": (

                    "Investigate the main causes of declining "

                    "revenue before increasing operating costs."

                ),

                "evidence": {

                    "revenue_growth_rate": revenue_growth,

                },

                "reason": (

                    "Revenue has declined compared with the "

                    "previous recorded period."

                ),

            })

        # ---------------------------------------------------------

        # Declining customer base

        # ---------------------------------------------------------

        if (

            customer_growth is not None

            and customer_growth < 0

        ):

            recommendations.append({

                "type": "customer_recovery",

                "priority": "high",

                "title": "Address customer decline",

                "recommendation": (

                    "Investigate customer acquisition and "

                    "retention before scaling marketing spend."

                ),

                "evidence": {

                    "customer_growth_rate": customer_growth,

                },

                "reason": (

                    "The customer base is smaller than in the "

                    "previous recorded period."

                ),

            })

        # ---------------------------------------------------------

        # Weak retention

        # ---------------------------------------------------------

        if metrics.retention_rate < 60:

            recommendations.append({

                "type": "retention",

                "priority": "high",

                "title": "Improve customer retention",

                "recommendation": (

                    "Identify the main causes of customer churn "

                    "and prioritize retention initiatives."

                ),

                "evidence": {

                    "retention_rate": metrics.retention_rate,

                },

                "reason": (

                    "Customer retention is below the current "

                    "health-model threshold."

                ),

            })

        # ---------------------------------------------------------

        # Limited cash runway

        # ---------------------------------------------------------

        if (

            metrics.cash_runway_months > 0

            and metrics.cash_runway_months < 3

        ):

            recommendations.append({

                "type": "cash_management",

                "priority": "critical",

                "title": "Protect cash runway",

                "recommendation": (

                    "Prioritize cash preservation and review "

                    "near-term operating commitments."

                ),

                "evidence": {

                    "cash_runway_months": (

                        metrics.cash_runway_months

                    ),

                },

                "reason": (

                    "The business has less than three months "

                    "of recorded cash runway."

                ),

            })

        # ---------------------------------------------------------

        # Healthy growth opportunity

        # ---------------------------------------------------------

        if (

            revenue_growth is not None

            and revenue_growth >= 10

            and expense_growth is not None

            and expense_growth < revenue_growth

            and customer_growth is not None

            and customer_growth >= 10

        ):

            recommendations.append({

                "type": "controlled_growth",

                "priority": "medium",

                "title": "Evaluate controlled growth",

                "recommendation": (

                    "Consider selectively increasing growth "

                    "investment while monitoring margins."

                ),

                "evidence": {

                    "revenue_growth_rate": revenue_growth,

                    "expense_growth_rate": expense_growth,

                    "customer_growth_rate": customer_growth,

                },

                "reason": (

                    "Revenue and customers are growing while "

                    "expenses are growing more slowly than revenue."

                ),

            })

        # ---------------------------------------------------------

        # No recommendation without evidence

        # ---------------------------------------------------------

        if not recommendations:

            recommendations.append({

                "type": "data_collection",

                "priority": "low",

                "title": "Collect more business data",

                "recommendation": (

                    "Continue recording regular business "

                    "metrics before making major strategic changes."

                ),

                "evidence": {},

                "reason": (

                    "Current data does not identify a strong "

                    "actionable condition."

                ),

            })

        return recommendations

