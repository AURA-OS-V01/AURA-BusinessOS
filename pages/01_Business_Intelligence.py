
import os

import sqlite3

from typing import Optional

import streamlit as st

from core.business.business_entity import BusinessEntity

from core.business.business_health import BusinessHealthEngine

from core.business.recommendations.business_recommendation_engine import (

    BusinessRecommendationEngine,

)

DB_FILE = "aura_startup.db"

def get_business_for_user(user_id: str) -> Optional[BusinessEntity]:

    """

    Load the current business from the existing AURA database.

    This page intentionally reads the existing database rather than

    creating a second business-data system.

    """

    conn = sqlite3.connect(DB_FILE)

    try:

        cursor = conn.cursor()

        cursor.execute(

            """

            SELECT

                id,

                name,

                industry,

                revenue,

                expenses,

                runway

            FROM businesses

            WHERE user_id = ?

            LIMIT 1

            """,

            (user_id,),

        )

        row = cursor.fetchone()

        if row is None:

            return None

        business_id, name, industry, revenue, expenses, runway = row

        return BusinessEntity(

            id=business_id,

            name=name,

            industry=industry,

            location="",

            stage="startup",

            memory_id=f"business-memory-{business_id}",

            metrics={

                "revenue": revenue or 0.0,

                "expenses": expenses or 0.0,

                "cash_runway_months": runway or 0.0,

            },

        )

    finally:

        conn.close()

def render_recommendation(recommendation: dict):

    priority = recommendation.get("priority", "low").upper()

    if priority == "CRITICAL":

        icon = "🔴"

    elif priority == "HIGH":

        icon = "🟠"

    elif priority == "MEDIUM":

        icon = "🟡"

    else:

        icon = "🔵"

    st.markdown(

        f"""

        <div style="

            border:1px solid rgba(255,255,255,0.08);

            border-radius:14px;

            padding:18px;

            margin-bottom:12px;

            background:rgba(255,255,255,0.025);

        ">

            <div style="

                font-size:0.75rem;

                font-weight:700;

                color:#94A3B8;

                margin-bottom:6px;

            ">

                {icon} {priority} PRIORITY

            </div>

            <div style="

                font-size:1.05rem;

                font-weight:700;

                color:#F8FAFC;

                margin-bottom:8px;

            ">

                {recommendation.get("title", "Recommendation")}

            </div>

            <div style="

                color:#CBD5E1;

                margin-bottom:10px;

            ">

                {recommendation.get("recommendation", "")}

            </div>

            <div style="

                color:#64748B;

                font-size:0.85rem;

            ">

                <strong>Reason:</strong>

                {recommendation.get("reason", "")}

            </div>

        </div>

        """,

        unsafe_allow_html=True,

    )

st.set_page_config(

    page_title="AURA Business Intelligence",

    page_icon="📊",

    layout="wide",

)

if "user_id" not in st.session_state or not st.session_state.user_id:

    st.warning(

        "Please sign in through the main AURA OS application first."

    )

    st.stop()

business = get_business_for_user(

    st.session_state.user_id

)

if business is None:

    st.error(

        "No business workspace was found for the current user."

    )

    st.stop()

health_engine = BusinessHealthEngine()

recommendation_engine = BusinessRecommendationEngine()

health = health_engine.calculate_health_score(

    business.metrics,

    business=business,

)

recommendations = recommendation_engine.generate(

    business,

    health,

)

# ============================================================

# HEADER

# ============================================================

st.title("📊 Business Intelligence")

st.caption(

    f"{business.name} • "

    f"{business.industry}"

)

# ============================================================

# TOP METRICS

# ============================================================

summary = health

c1, c2, c3, c4 = st.columns(4)

c1.metric(

    "Health Score",

    f"{summary['health_score']:.1f}/100",

)

c2.metric(

    "Net Profit",

    f"${business.metrics.net_profit:,.2f}",

)

c3.metric(

    "Profit Margin",

    f"{business.metrics.profit_margin:.1f}%",

)

c4.metric(

    "Cash Runway",

    f"{business.metrics.cash_runway_months:.1f} mo",

)

st.divider()

# ============================================================

# HEALTH

# ============================================================

left, right = st.columns(2)

with left:

    st.subheader("Business Health")

    status = summary["status"]

    if status == "Healthy":

        st.success(f"Status: {status}")

    elif status == "At Risk":

        st.error(f"Status: {status}")

    else:

        st.warning(f"Status: {status}")

    components = summary.get("components", {})

    for name, component in components.items():

        score = component.get("score", 0)

        weight = component.get("weight", 0)

        label = name.replace("_", " ").title()

        st.write(

            f"**{label}** — "

            f"{score}/100 "

            f"(weight {weight}%)"

        )

        st.progress(

            max(0, min(100, int(score)))

        )

with right:

    st.subheader("Current Business Metrics")

    metrics = business.metrics

    st.write(

        f"**Revenue:** "

        f"${metrics.revenue:,.2f}"

    )

    st.write(

        f"**Expenses:** "

        f"${metrics.expenses:,.2f}"

    )

    st.write(

        f"**Net Profit:** "

        f"${metrics.net_profit:,.2f}"

    )

    st.write(

        f"**Customers:** "

        f"{metrics.customer_count:,}"

    )

    st.write(

        f"**Retention:** "

        f"{metrics.retention_rate:.1f}%"

    )

    st.write(

        f"**Cash Runway:** "

        f"{metrics.cash_runway_months:.1f} months"

    )

st.divider()

# ============================================================

# STRENGTHS & RISKS

# ============================================================

strength_col, risk_col = st.columns(2)

with strength_col:

    st.subheader("Strengths")

    strengths = summary.get("strengths", [])

    if strengths:

        for strength in strengths:

            st.success(strength)

    else:

        st.info("No major strengths identified yet.")

with risk_col:

    st.subheader("Risks")

    risks = summary.get("risks", [])

    if risks:

        for risk in risks:

            st.warning(risk)

    else:

        st.success("No major risks identified.")

st.divider()

# ============================================================

# DETERMINISTIC RECOMMENDATIONS

# ============================================================

st.subheader("Evidence-Based Recommendations")

st.caption(

    "These recommendations are generated from deterministic "

    "business metrics. They are not invented by the LLM."

)

if recommendations:

    for recommendation in recommendations:

        render_recommendation(recommendation)

else:

    st.info(

        "No recommendations are currently available."

    )

st.divider()

# ============================================================

# DATA STATUS

# ============================================================

st.subheader("Business Intelligence Status")

st.info(

    """

    The Business Intelligence layer currently uses the existing

    AURA Business OS database as its source of truth.

    Deterministic intelligence:

    • Business metrics

    • Profitability

    • Health score

    • Growth calculations

    • Risk detection

    • Evidence-based recommendations

    AI departments remain separate and will consume this evidence

    rather than creating the underlying business facts.

    """

)

