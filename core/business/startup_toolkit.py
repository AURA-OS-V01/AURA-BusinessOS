"""Deterministic tools for AURA's Start a Business workspace.

The functions in this module deliberately do not call an LLM.  They provide
reliable calculations and reusable planning structures that the Streamlit UI
can persist in a user's profile.  AURA's chat agent can then help the user
interpret and improve the saved work without inventing business facts.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil, isfinite
from typing import Iterable, Mapping, Optional, Sequence


@dataclass(frozen=True)
class StartupTool:
    slug: str
    title: str
    phase: str
    description: str
    outcome: str
    page: str
    action_label: str
    guided_prompt: str


@dataclass(frozen=True)
class RoadmapTask:
    task_id: str
    phase: str
    title: str
    detail: str
    tool_page: str


@dataclass(frozen=True)
class ValidationResult:
    score: int
    band: str
    summary: str
    next_action: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class UnitEconomics:
    selling_price: float
    variable_cost: float
    contribution_per_sale: float
    gross_margin_percent: float
    monthly_fixed_cost: float
    expected_monthly_sales: int
    break_even_units: Optional[int]
    expected_monthly_profit: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class LaunchWeek:
    week: int
    focus: str
    actions: tuple[str, ...]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["actions"] = list(self.actions)
        return data


@dataclass(frozen=True)
class LaunchPlan:
    goal: str
    audience: str
    channel: str
    weeks: int
    weekly_outreach: int
    total_planned_outreach: int
    schedule: tuple[LaunchWeek, ...]

    def to_dict(self) -> dict:
        return {
            "goal": self.goal,
            "audience": self.audience,
            "channel": self.channel,
            "weeks": self.weeks,
            "weekly_outreach": self.weekly_outreach,
            "total_planned_outreach": self.total_planned_outreach,
            "schedule": [item.to_dict() for item in self.schedule],
        }


STARTUP_TOOLS: tuple[StartupTool, ...] = (
    StartupTool(
        slug="idea_validator",
        title="Idea Validator",
        phase="Start",
        description=(
            "Score the evidence behind the problem, customer, demand, and "
            "ability to reach buyers."
        ),
        outcome="A readiness score and a focused customer interview guide.",
        page="Idea Validator",
        action_label="Validate my idea",
        guided_prompt=(
            "[AURA GUIDED ACTION: IDEA VALIDATION] Help me validate my business idea now. "
            "Use what you already know about my startup. Ask for only the required "
            "information that is missing, one question at a time. When you have enough, "
            "run the Idea Validator yourself, save the result, and explain my next step."
        ),
    ),
    StartupTool(
        slug="offer_builder",
        title="Offer Builder",
        phase="Start",
        description=(
            "Turn the customer, problem, solution, and promised outcome into "
            "one clear offer."
        ),
        outcome="A reusable one-sentence offer for outreach and testing.",
        page="Offer Builder",
        action_label="Create my offer",
        guided_prompt=(
            "[AURA GUIDED ACTION: OFFER] Help me create a clear customer offer now. Use "
            "what you already know, ask for missing customer, problem, solution, or outcome "
            "details one at a time, then build and save the offer yourself."
        ),
    ),
    StartupTool(
        slug="pricing_calculator",
        title="Pricing Calculator",
        phase="Run",
        description=(
            "Check contribution per sale, margin, break-even volume, and an "
            "expected monthly result."
        ),
        outcome="Transparent unit economics based only on your inputs.",
        page="Pricing Calculator",
        action_label="Check my pricing",
        guided_prompt=(
            "[AURA GUIDED ACTION: PRICING] Help me work out sustainable pricing now. Use "
            "known business details and ask one at a time for any missing price, variable "
            "cost, fixed cost, sales, or currency figures. Then calculate and save the result."
        ),
    ),
    StartupTool(
        slug="launch_planner",
        title="Launch Planner",
        phase="Grow",
        description=(
            "Convert a customer goal into a weekly outreach, follow-up, and "
            "learning plan."
        ),
        outcome="A practical launch schedule with a measurable activity target.",
        page="Launch Planner",
        action_label="Plan my launch",
        guided_prompt=(
            "[AURA GUIDED ACTION: LAUNCH] Help me build my launch plan now. Use what you "
            "already know, ask one question at a time for missing goal, audience, channel, "
            "outreach target, or timeline, then create and save the launch plan yourself."
        ),
    ),
)


_STAGE_ALIASES = {
    "just exploring": "explore",
    "exploring": "explore",
    "idea": "explore",
    "researching the market": "validate",
    "research": "validate",
    "validation": "validate",
    "building something": "build",
    "building": "build",
    "build": "build",
    "looking for first customers": "launch",
    "first customers": "launch",
    "launch": "launch",
    "already making some sales": "grow",
    "sales": "grow",
    "grow": "grow",
    "growth": "grow",
}

_RECOMMENDED_TOOL = {
    "explore": "idea_validator",
    "validate": "idea_validator",
    "build": "offer_builder",
    "launch": "launch_planner",
    "grow": "pricing_calculator",
}


def normalize_startup_stage(stage: object) -> str:
    """Return one stable startup stage for persisted or legacy labels."""

    normalized = str(stage or "").strip().casefold()
    return _STAGE_ALIASES.get(normalized, "explore")


def get_startup_tools() -> tuple[StartupTool, ...]:
    return STARTUP_TOOLS


def recommended_tool_slug(stage: object) -> str:
    return _RECOMMENDED_TOOL[normalize_startup_stage(stage)]


def build_startup_roadmap(
    context: Optional[Mapping[str, object]] = None,
) -> tuple[RoadmapTask, ...]:
    """Build the core start-run-grow roadmap for a new business user."""

    context = context or {}
    has_idea = bool(context.get("has_business_idea"))
    first_title = (
        "Write your business idea in one clear sentence"
        if has_idea
        else "Choose one customer problem worth investigating"
    )
    first_detail = (
        "Name the customer, the painful problem, and the result you want to "
        "help them achieve."
    )

    return (
        RoadmapTask(
            task_id="define_problem",
            phase="Start",
            title=first_title,
            detail=first_detail,
            tool_page="Idea Validator",
        ),
        RoadmapTask(
            task_id="interview_customers",
            phase="Start",
            title="Interview at least five potential customers",
            detail=(
                "Look for repeated past behavior and real spending, not polite "
                "opinions about your idea."
            ),
            tool_page="Idea Validator",
        ),
        RoadmapTask(
            task_id="define_offer",
            phase="Start",
            title="Build one focused offer",
            detail=(
                "Choose a specific customer, problem, solution, and measurable "
                "outcome before adding more services."
            ),
            tool_page="Offer Builder",
        ),
        RoadmapTask(
            task_id="check_pricing",
            phase="Run",
            title="Check the economics before selling",
            detail=(
                "Confirm that each sale contributes enough to cover fixed costs "
                "and leave room for profit."
            ),
            tool_page="Pricing Calculator",
        ),
        RoadmapTask(
            task_id="launch_outreach",
            phase="Grow",
            title="Run a consistent first-customer campaign",
            detail=(
                "Track outreach, replies, calls, objections, and sales so each "
                "week improves the next one."
            ),
            tool_page="Launch Planner",
        ),
        RoadmapTask(
            task_id="review_learning",
            phase="Grow",
            title="Review evidence and choose the next bottleneck",
            detail=(
                "Keep what is working, change one weak assumption at a time, "
                "and set the next measurable priority."
            ),
            tool_page="Startup Hub",
        ),
    )


def roadmap_progress(
    completed_task_ids: Iterable[str],
    roadmap: Optional[Sequence[RoadmapTask]] = None,
) -> tuple[int, int, int]:
    """Return completed count, total count, and rounded completion percent."""

    items = tuple(roadmap or build_startup_roadmap())
    known_ids = {item.task_id for item in items}
    completed = len(known_ids.intersection(set(completed_task_ids)))
    total = len(items)
    percent = round((completed / total) * 100) if total else 0
    return completed, total, percent


def calculate_validation_score(
    *,
    problem_clarity: int,
    customer_clarity: int,
    urgency: int,
    willingness_to_pay: int,
    customer_access: int,
) -> ValidationResult:
    """Score user-entered validation evidence; this is not a success forecast."""

    values = (
        problem_clarity,
        customer_clarity,
        urgency,
        willingness_to_pay,
        customer_access,
    )
    if any(
        isinstance(value, bool)
        or not isinstance(value, int)
        or not 1 <= value <= 5
        for value in values
    ):
        raise ValueError("Each validation rating must be an integer from 1 to 5.")

    score = round((sum(values) / 25) * 100)
    if score < 40:
        return ValidationResult(
            score=score,
            band="Needs evidence",
            summary=(
                "The idea currently rests on several weak or untested "
                "assumptions."
            ),
            next_action=(
                "Interview five people in the target group before building or "
                "spending money."
            ),
        )
    if score < 60:
        return ValidationResult(
            score=score,
            band="Early signal",
            summary=(
                "There is a possible opportunity, but the evidence is not yet "
                "strong enough to scale."
            ),
            next_action=(
                "Test the weakest rating with customer conversations or a small "
                "paid pilot."
            ),
        )
    if score < 80:
        return ValidationResult(
            score=score,
            band="Promising",
            summary=(
                "The opportunity has useful signals, with specific assumptions "
                "still needing proof."
            ),
            next_action=(
                "Offer a small paid version to real customers and record why "
                "they accept or refuse."
            ),
        )
    return ValidationResult(
        score=score,
        band="Strong evidence",
        summary=(
            "Your inputs show strong validation readiness across the five "
            "tested areas."
        ),
        next_action=(
            "Run a controlled launch, measure conversion and delivery cost, "
            "then update the score with real results."
        ),
    )


def build_customer_interview_questions(
    business_idea: object,
    target_customer: object,
) -> tuple[str, ...]:
    """Return non-leading questions that reveal real customer behavior."""

    idea = _required_text(business_idea, "business idea")
    customer = _required_text(target_customer, "target customer")
    return (
        f"What is the hardest part of this problem for {customer} today?",
        "When did this problem last happen, and what was going on?",
        "How did you try to solve it, and what did that cost in time or money?",
        "What was missing or frustrating about the solution you used?",
        "How often does this happen, and what happens if you do nothing?",
        "Who normally decides whether to pay for a solution like this?",
        (
            f"If I tested a small version of {idea}, what result would it need "
            "to produce to be worth paying for?"
        ),
    )


def build_offer_statement(
    *,
    target_customer: object,
    problem: object,
    solution: object,
    outcome: object,
) -> str:
    customer = _required_text(target_customer, "target customer")
    customer_problem = _required_text(problem, "problem")
    offered_solution = _required_text(solution, "solution")
    promised_outcome = _required_text(outcome, "outcome")
    return (
        f"We help {customer} who struggle with {customer_problem} "
        f"to {promised_outcome} through {offered_solution}."
    )


def calculate_unit_economics(
    *,
    selling_price: float,
    variable_cost: float,
    monthly_fixed_cost: float = 0.0,
    expected_monthly_sales: int = 0,
) -> UnitEconomics:
    price = _non_negative_number(selling_price, "selling price", allow_zero=False)
    variable = _non_negative_number(variable_cost, "variable cost")
    fixed = _non_negative_number(monthly_fixed_cost, "monthly fixed cost")

    if (
        isinstance(expected_monthly_sales, bool)
        or not isinstance(expected_monthly_sales, int)
        or expected_monthly_sales < 0
    ):
        raise ValueError("Expected monthly sales must be a non-negative integer.")

    contribution = price - variable
    margin = (contribution / price) * 100
    if contribution > 0:
        break_even_units = ceil(fixed / contribution)
    else:
        break_even_units = None
    monthly_profit = (contribution * expected_monthly_sales) - fixed

    return UnitEconomics(
        selling_price=round(price, 2),
        variable_cost=round(variable, 2),
        contribution_per_sale=round(contribution, 2),
        gross_margin_percent=round(margin, 1),
        monthly_fixed_cost=round(fixed, 2),
        expected_monthly_sales=expected_monthly_sales,
        break_even_units=break_even_units,
        expected_monthly_profit=round(monthly_profit, 2),
    )


def build_launch_plan(
    *,
    goal: object,
    audience: object,
    channel: object,
    weekly_outreach: int,
    weeks: int,
) -> LaunchPlan:
    goal_text = _required_text(goal, "launch goal")
    audience_text = _required_text(audience, "audience")
    channel_text = _required_text(channel, "channel")
    if isinstance(weekly_outreach, bool) or not isinstance(weekly_outreach, int):
        raise ValueError("Weekly outreach must be an integer.")
    if weekly_outreach < 1 or weekly_outreach > 10000:
        raise ValueError("Weekly outreach must be between 1 and 10,000.")
    if isinstance(weeks, bool) or not isinstance(weeks, int) or not 1 <= weeks <= 12:
        raise ValueError("Launch length must be between 1 and 12 weeks.")

    schedule = []
    for week in range(1, weeks + 1):
        if week == 1:
            focus = "Prepare and start"
            learning_action = "Record every reply and the words prospects use."
        elif week == weeks:
            focus = "Review and decide"
            learning_action = (
                "Review replies, calls, sales, objections, and delivery effort; "
                "then choose what to keep or change."
            )
        elif week % 2 == 0:
            focus = "Follow up and learn"
            learning_action = (
                "Follow up with earlier prospects and group repeated objections."
            )
        else:
            focus = "Improve and repeat"
            learning_action = (
                "Change only one weak part of the message or offer, then compare "
                "the response."
            )

        schedule.append(
            LaunchWeek(
                week=week,
                focus=focus,
                actions=(
                    (
                        f"Contact {weekly_outreach} {audience_text} through "
                        f"{channel_text}."
                    ),
                    learning_action,
                    "Update outreach, reply, meeting, and sale counts.",
                ),
            )
        )

    return LaunchPlan(
        goal=goal_text,
        audience=audience_text,
        channel=channel_text,
        weeks=weeks,
        weekly_outreach=weekly_outreach,
        total_planned_outreach=weekly_outreach * weeks,
        schedule=tuple(schedule),
    )


def _required_text(value: object, label: str) -> str:
    text = " ".join(str(value or "").strip().split())
    if not text:
        raise ValueError(f"{label.capitalize()} is required.")
    return text.rstrip(". ")


def _non_negative_number(
    value: object,
    label: str,
    *,
    allow_zero: bool = True,
) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label.capitalize()} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label.capitalize()} must be a number.") from exc
    if not isfinite(number) or number < 0 or (not allow_zero and number == 0):
        qualifier = "greater than zero" if not allow_zero else "zero or more"
        raise ValueError(f"{label.capitalize()} must be {qualifier}.")
    return number
