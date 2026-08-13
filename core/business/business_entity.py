from datetime import datetime

from typing import Dict, List, Optional

from pydantic import BaseModel, Field

class BusinessMetrics(BaseModel):

    revenue: float = 0.0

    expenses: float = 0.0

    customer_count: int = 0

    retention_rate: float = 0.0

    cash_runway_months: float = 0.0

    @property

    def net_profit(self) -> float:

        return self.revenue - self.expenses

    @property

    def profit_margin(self) -> float:

        if self.revenue <= 0:

            return 0.0

        return (self.net_profit / self.revenue) * 100

class BusinessMetricSnapshot(BaseModel):

    """

    Historical snapshot of measurable business performance.

    Each snapshot represents the business during one reporting period.

    """

    recorded_at: datetime = Field(default_factory=datetime.now)

    revenue: float = 0.0

    expenses: float = 0.0

    customer_count: int = 0

    retention_rate: float = 0.0

    cash_runway_months: float = 0.0

    @property

    def net_profit(self) -> float:

        return self.revenue - self.expenses

    @property

    def profit_margin(self) -> float:

        if self.revenue <= 0:

            return 0.0

        return (self.net_profit / self.revenue) * 100

class BusinessEntity(BaseModel):

    id: str

    name: str

    industry: str

    location: str

    stage: str = "startup"

    goals: List[str] = Field(default_factory=list)

    metrics: BusinessMetrics = Field(

        default_factory=BusinessMetrics

    )

    metric_history: List[BusinessMetricSnapshot] = Field(

        default_factory=list

    )

    memory_id: str

    created_at: datetime = Field(

        default_factory=datetime.now

    )

    def update_metrics_from_source(

        self,

        real_data: Dict,

    ) -> BusinessMetrics:

        """

        Update current metrics from externally supplied data.

        Unknown fields are ignored. This keeps external integrations

        from accidentally modifying unrelated BusinessEntity fields.

        """

        allowed_fields = set(

            BusinessMetrics.model_fields.keys()

        )

        updates = {

            key: value

            for key, value in real_data.items()

            if key in allowed_fields

        }

        for key, value in updates.items():

            setattr(self.metrics, key, value)

        return self.metrics

    def record_metric_snapshot(

        self,

        recorded_at: Optional[datetime] = None,

    ) -> BusinessMetricSnapshot:

        """

        Record the current metrics as a historical reporting snapshot.

        """

        snapshot = BusinessMetricSnapshot(

            recorded_at=recorded_at or datetime.now(),

            revenue=self.metrics.revenue,

            expenses=self.metrics.expenses,

            customer_count=self.metrics.customer_count,

            retention_rate=self.metrics.retention_rate,

            cash_runway_months=self.metrics.cash_runway_months,

        )

        self.metric_history.append(snapshot)

        return snapshot

    def record_reporting_period(

        self,

        real_data: Dict,

        recorded_at: Optional[datetime] = None,

    ) -> BusinessMetricSnapshot:

        """

        Update the business with a reporting period and immediately

        record a historical snapshot.

        This is the preferred public method for submitting a new

        business reporting period.

        Instead of:

            update_metrics_from_source(...)

            record_metric_snapshot(...)

        callers can use:

            record_reporting_period(...)

        """

        self.update_metrics_from_source(real_data)

        return self.record_metric_snapshot(

            recorded_at=recorded_at

        )

    def latest_snapshot(

        self,

    ) -> Optional[BusinessMetricSnapshot]:

        if not self.metric_history:

            return None

        return self.metric_history[-1]

    def previous_snapshot(

        self,

    ) -> Optional[BusinessMetricSnapshot]:

        if len(self.metric_history) < 2:

            return None

        return self.metric_history[-2]

    def revenue_growth_rate(self) -> Optional[float]:

        previous = self.previous_snapshot()

        if previous is None or previous.revenue == 0:

            return None

        current = self.latest_snapshot()

        if current is None:

            return None

        return (

            (current.revenue - previous.revenue)

            / previous.revenue

        ) * 100

    def expense_growth_rate(self) -> Optional[float]:

        previous = self.previous_snapshot()

        if previous is None or previous.expenses == 0:

            return None

        current = self.latest_snapshot()

        if current is None:

            return None

        return (

            (current.expenses - previous.expenses)

            / previous.expenses

        ) * 100

    def customer_growth_rate(self) -> Optional[float]:

        previous = self.previous_snapshot()

        if previous is None or previous.customer_count == 0:

            return None

        current = self.latest_snapshot()

        if current is None:

            return None

        return (

            (

                current.customer_count

                - previous.customer_count

            )

            / previous.customer_count

        ) * 100