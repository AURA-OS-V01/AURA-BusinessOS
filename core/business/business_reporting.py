
from typing import Any, Dict, List, Optional

from core.business.business_entity import BusinessEntity

class BusinessReportingService:

    """

    Deterministic reporting layer for AURA Business OS.

    Responsibilities:

    - Accept reporting-period data.

    - Update the BusinessEntity.

    - Record historical snapshots.

    - Produce structured business performance summaries.

    This layer does not use an LLM.

    """

    def submit_period(

        self,

        business: BusinessEntity,

        data: Dict[str, Any],

    ) -> Dict[str, Any]:

        """

        Record one reporting period and return the resulting

        deterministic performance summary.

        """

        business.update_metrics_from_source(data)

        snapshot = business.record_metric_snapshot()

        return self.build_period_summary(

            business,

            snapshot=snapshot,

        )

    def build_period_summary(

        self,

        business: BusinessEntity,

        snapshot: Optional[Any] = None,

    ) -> Dict[str, Any]:

        """

        Build a structured summary from the current business

        state and available historical data.

        """

        metrics = business.metrics

        latest = business.latest_snapshot()

        previous = business.previous_snapshot()

        return {

            "business": {

                "id": business.id,

                "name": business.name,

                "industry": business.industry,

                "location": business.location,

                "stage": business.stage,

            },

            "period": {

                "recorded_at": (

                    snapshot.recorded_at.isoformat()

                    if snapshot is not None

                    else (

                        latest.recorded_at.isoformat()

                        if latest is not None

                        else None

                    )

                ),

            },

            "metrics": {

                "revenue": metrics.revenue,

                "expenses": metrics.expenses,

                "net_profit": metrics.net_profit,

                "profit_margin": metrics.profit_margin,

                "customer_count": metrics.customer_count,

                "retention_rate": metrics.retention_rate,

                "cash_runway_months": (

                    metrics.cash_runway_months

                ),

            },

            "growth": {

                "revenue_growth_rate": (

                    business.revenue_growth_rate()

                ),

                "expense_growth_rate": (

                    business.expense_growth_rate()

                ),

                "customer_growth_rate": (

                    business.customer_growth_rate()

                ),

            },

            "history": {

                "period_count": len(

                    business.metric_history

                ),

                "has_previous_period": (

                    previous is not None

                ),

            },

        }

    def build_historical_summary(

        self,

        business: BusinessEntity,

    ) -> List[Dict[str, Any]]:

        """

        Return all recorded metric snapshots in a clean,

        serializable structure.

        """

        return [

            {

                "recorded_at": (

                    snapshot.recorded_at.isoformat()

                ),

                "revenue": snapshot.revenue,

                "expenses": snapshot.expenses,

                "net_profit": snapshot.net_profit,

                "profit_margin": snapshot.profit_margin,

                "customer_count": snapshot.customer_count,

                "retention_rate": snapshot.retention_rate,

                "cash_runway_months": (

                    snapshot.cash_runway_months

                ),

            }

            for snapshot in business.metric_history

        ]

    def build_executive_summary(

        self,

        business: BusinessEntity,

        health_data: Dict[str, Any],

        recommendations: List[Dict[str, Any]],

    ) -> Dict[str, Any]:

        """

        Build a deterministic executive-level summary.

        The summary contains facts and structured recommendations,

        but does not generate narrative AI text.

        """

        metrics = business.metrics

        return {

            "business_name": business.name,

            "health_score": health_data.get(

                "health_score"

            ),

            "status": health_data.get(

                "status"

            ),

            "net_profit": metrics.net_profit,

            "profit_margin": metrics.profit_margin,

            "revenue_growth_rate": (

                business.revenue_growth_rate()

            ),

            "expense_growth_rate": (

                business.expense_growth_rate()

            ),

            "customer_growth_rate": (

                business.customer_growth_rate()

            ),

            "retention_rate": metrics.retention_rate,

            "cash_runway_months": (

                metrics.cash_runway_months

            ),

            "strengths": health_data.get(

                "strengths",

                [],

            ),

            "risks": health_data.get(

                "risks",

                [],

            ),

            "recommendation_count": len(

                recommendations

            ),

            "high_priority_recommendations": [

                recommendation

                for recommendation in recommendations

                if recommendation.get("priority")

                in {"high", "critical"}

            ],

        }

    def build_full_report(

        self,

        business: BusinessEntity,

        health_data: Dict[str, Any],

        recommendations: List[Dict[str, Any]],

        department_outputs: Optional[

            Dict[str, Any]

        ] = None,

    ) -> Dict[str, Any]:

        """

        Build the complete structured Business OS report.

        Deterministic information remains separate from AI-generated

        department outputs so downstream systems can distinguish

        facts from narrative analysis.

        """

        department_outputs = department_outputs or {}

        return {

            "report_version": "1.0",

            "business": {

                "id": business.id,

                "name": business.name,

                "industry": business.industry,

                "location": business.location,

                "stage": business.stage,

            },

            "executive_summary": (

                self.build_executive_summary(

                    business,

                    health_data,

                    recommendations,

                )

            ),

            "current_metrics": (

                business.metrics.model_dump()

            ),

            "historical_metrics": (

                self.build_historical_summary(

                    business

                )

            ),

            "health": health_data,

            "recommendations": recommendations,

            "departments": department_outputs,

        }

