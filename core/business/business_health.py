
from .business_entity import BusinessEntity, BusinessMetrics

class BusinessHealthEngine:

    WEIGHTS = {

        "profitability": 25,

        "revenue_growth": 20,

        "customer_growth": 15,

        "retention": 20,

        "cash_runway": 20,

    }

    @classmethod

    def calculate_health_score(

        cls,

        metrics: BusinessMetrics,

        business: BusinessEntity | None = None,

    ) -> dict:

        components = {}

        # ---------------------------------------------------------

        # 1. PROFITABILITY — 25 points

        # ---------------------------------------------------------

        margin = metrics.profit_margin

        if margin >= 30:

            profitability_score = 100

        elif margin >= 20:

            profitability_score = 85

        elif margin >= 10:

            profitability_score = 70

        elif margin > 0:

            profitability_score = 55

        elif margin == 0:

            profitability_score = 35

        else:

            profitability_score = 0

        components["profitability"] = {

            "score": profitability_score,

            "weight": cls.WEIGHTS["profitability"],

            "weighted_score": (

                profitability_score

                * cls.WEIGHTS["profitability"]

                / 100

            ),

            "metric": margin,

            "unit": "%",

        }

        # ---------------------------------------------------------

        # 2. REVENUE GROWTH — 20 points

        # ---------------------------------------------------------

        revenue_growth = (

            business.revenue_growth_rate()

            if business

            else None

        )

        if revenue_growth is None:

            revenue_growth_score = 50

        elif revenue_growth >= 20:

            revenue_growth_score = 100

        elif revenue_growth >= 10:

            revenue_growth_score = 85

        elif revenue_growth > 0:

            revenue_growth_score = 70

        elif revenue_growth == 0:

            revenue_growth_score = 50

        elif revenue_growth >= -10:

            revenue_growth_score = 30

        else:

            revenue_growth_score = 0

        components["revenue_growth"] = {

            "score": revenue_growth_score,

            "weight": cls.WEIGHTS["revenue_growth"],

            "weighted_score": (

                revenue_growth_score

                * cls.WEIGHTS["revenue_growth"]

                / 100

            ),

            "metric": revenue_growth,

            "unit": "%",

        }

        # ---------------------------------------------------------

        # 3. CUSTOMER GROWTH — 15 points

        # ---------------------------------------------------------

        customer_growth = (

            business.customer_growth_rate()

            if business

            else None

        )

        if customer_growth is None:

            customer_growth_score = 50

        elif customer_growth >= 20:

            customer_growth_score = 100

        elif customer_growth >= 10:

            customer_growth_score = 85

        elif customer_growth > 0:

            customer_growth_score = 70

        elif customer_growth == 0:

            customer_growth_score = 50

        elif customer_growth >= -10:

            customer_growth_score = 30

        else:

            customer_growth_score = 0

        components["customer_growth"] = {

            "score": customer_growth_score,

            "weight": cls.WEIGHTS["customer_growth"],

            "weighted_score": (

                customer_growth_score

                * cls.WEIGHTS["customer_growth"]

                / 100

            ),

            "metric": customer_growth,

            "unit": "%",

        }

        # ---------------------------------------------------------

        # 4. RETENTION — 20 points

        # ---------------------------------------------------------

        retention = max(

            0.0,

            min(100.0, metrics.retention_rate)

        )

        retention_score = retention

        components["retention"] = {

            "score": retention_score,

            "weight": cls.WEIGHTS["retention"],

            "weighted_score": (

                retention_score

                * cls.WEIGHTS["retention"]

                / 100

            ),

            "metric": retention,

            "unit": "%",

        }

        # ---------------------------------------------------------

        # 5. CASH RUNWAY — 20 points

        # ---------------------------------------------------------

        runway = metrics.cash_runway_months

        if runway >= 12:

            runway_score = 100

        elif runway >= 9:

            runway_score = 90

        elif runway >= 6:

            runway_score = 75

        elif runway >= 3:

            runway_score = 50

        elif runway > 0:

            runway_score = 25

        else:

            runway_score = 0

        components["cash_runway"] = {

            "score": runway_score,

            "weight": cls.WEIGHTS["cash_runway"],

            "weighted_score": (

                runway_score

                * cls.WEIGHTS["cash_runway"]

                / 100

            ),

            "metric": runway,

            "unit": "months",

        }

        # ---------------------------------------------------------

        # FINAL SCORE

        # ---------------------------------------------------------

        health_score = round(

            sum(

                component["weighted_score"]

                for component in components.values()

            ),

            1,

        )

        strengths = []

        risks = []

        if profitability_score >= 70:

            strengths.append(

                "Profitability is currently healthy."

            )

        elif profitability_score < 40:

            risks.append(

                "Profitability is weak or negative."

            )

        if revenue_growth is not None:

            if revenue_growth >= 10:

                strengths.append(

                    "Revenue is growing."

                )

            elif revenue_growth < 0:

                risks.append(

                    "Revenue is declining."

                )

        if customer_growth is not None:

            if customer_growth >= 10:

                strengths.append(

                    "Customer base is growing."

                )

            elif customer_growth < 0:

                risks.append(

                    "Customer count is declining."

                )

        if retention >= 80:

            strengths.append(

                "Customer retention is strong."

            )

        elif retention < 60:

            risks.append(

                "Customer retention needs attention."

            )

        if runway >= 6:

            strengths.append(

                "Cash runway provides reasonable operating room."

            )

        elif runway > 0:

            risks.append(

                "Cash runway is limited."

            )

        else:

            risks.append(

                "Cash runway data is missing or exhausted."

            )

        if health_score >= 75:

            status = "Healthy"

        elif health_score >= 50:

            status = "Stable"

        else:

            status = "At Risk"

        return {

            "health_score": health_score,

            "status": status,

            "components": components,

            "strengths": strengths,

            "risks": risks,

        }

