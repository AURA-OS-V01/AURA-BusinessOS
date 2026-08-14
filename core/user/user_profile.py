
from dataclasses import dataclass, asdict, field

from typing import Optional

@dataclass

class AURAUserProfile:

    user_id: str

    name: str = ""

    purpose: Optional[str] = None

    personal_intelligence_enabled: bool = True

    onboarding_complete: bool = False

    onboarding_context: dict = field(default_factory=dict)

    current_step: str = "setup_identity"

    workspace_visits: int = 0

    has_entered_workspace_before: bool = False

    def to_dict(self):

        return asdict(self)

    @classmethod

    def from_dict(cls, data: dict):

        return cls(

            user_id=data["user_id"],

            name=data.get("name", ""),

            purpose=data.get("purpose"),

            personal_intelligence_enabled=data.get(

                "personal_intelligence_enabled",

                True,

            ),

            onboarding_complete=data.get(

                "onboarding_complete",

                False,

            ),

            onboarding_context=data.get(

                "onboarding_context",

                {},

            ),

            current_step=data.get(

                "current_step",

                "setup_identity",

            ),

            workspace_visits=data.get(

                "workspace_visits",

                0,

            ),

            has_entered_workspace_before=data.get(

                "has_entered_workspace_before",

                False,

            ),

        )
