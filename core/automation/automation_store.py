"""File-backed automation schedules for AURA's current single-instance runtime."""

from __future__ import annotations

import json
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional


class AutomationStore:
    """Persist safe internal automations with deterministic scheduling."""

    ALLOWED_ACTIONS = {
        "startup_progress_review",
        "business_health_review",
        "memory_summary",
        "reminder",
    }
    ALLOWED_FREQUENCIES = {"manual", "daily", "weekly"}
    WEEKDAYS = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    def __init__(self, storage_dir="aura_platform/automations"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, business_id: str) -> Path:
        safe = "".join(
            character if character.isalnum() or character in "-_" else "_"
            for character in str(business_id)
        ).strip("_")
        if not safe:
            raise ValueError("Automation requires a valid business_id.")
        return self.storage_dir / f"{safe}.json"

    def _load(self, business_id: str) -> list[dict]:
        path = self._path(business_id)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError):
            return []
        return data if isinstance(data, list) else []

    def _save(self, business_id: str, records: list[dict]):
        path = self._path(business_id)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(records, indent=2), encoding="utf-8")
        temporary.replace(path)

    def create(
        self,
        *,
        business_id: str,
        name: str,
        action_type: str,
        instructions: str,
        frequency: str,
        time_of_day: str = "09:00",
        day_of_week: Optional[str] = None,
        now: Optional[datetime] = None,
        approved_by: Optional[str] = None,
        approval_request_id: Optional[str] = None,
    ) -> dict:
        name = " ".join(str(name or "").strip().split())
        instructions = " ".join(str(instructions or "").strip().split())
        action_type = str(action_type or "").strip().casefold()
        frequency = str(frequency or "").strip().casefold()
        day = str(day_of_week or "").strip().casefold() or None
        if not name:
            raise ValueError("Automation name is required.")
        if not instructions:
            raise ValueError("Automation instructions are required.")
        if action_type not in self.ALLOWED_ACTIONS:
            raise ValueError("Unsupported or unsafe automation action.")
        if frequency not in self.ALLOWED_FREQUENCIES:
            raise ValueError("Automation frequency must be manual, daily, or weekly.")
        hour, minute = self._parse_time(time_of_day)
        if frequency == "weekly" and day not in self.WEEKDAYS:
            raise ValueError("Weekly automation requires a valid day_of_week.")

        current = self._utc(now)
        record = {
            "id": str(uuid.uuid4()),
            "business_id": business_id,
            "name": name,
            "action_type": action_type,
            "instructions": instructions,
            "frequency": frequency,
            "time_of_day": f"{hour:02d}:{minute:02d}",
            "day_of_week": day,
            "status": "active",
            "approval_policy": "owner_required",
            "approved_by": approved_by,
            "approval_request_id": approval_request_id,
            "created_at": current.isoformat(),
            "last_run_at": None,
            "next_run_at": self._next_run(
                frequency=frequency,
                hour=hour,
                minute=minute,
                day_of_week=day,
                after=current,
            ),
        }
        records = self._load(business_id)
        records.append(record)
        self._save(business_id, records)
        return dict(record)

    def list(self, business_id: str) -> list[dict]:
        return [dict(item) for item in self._load(business_id)]

    def get(self, business_id: str, automation_id: str) -> Optional[dict]:
        return next(
            (
                dict(item)
                for item in self._load(business_id)
                if item.get("id") == automation_id
            ),
            None,
        )

    def set_status(
        self,
        business_id: str,
        automation_id: str,
        status: str,
        *,
        approved_by: Optional[str] = None,
        approval_request_id: Optional[str] = None,
    ) -> bool:
        if status not in {"active", "paused"}:
            raise ValueError("Automation status must be active or paused.")
        records = self._load(business_id)
        for item in records:
            if item.get("id") == automation_id:
                item["status"] = status
                item["last_change_approved_by"] = approved_by
                item["last_change_request_id"] = approval_request_id
                item["updated_at"] = self._utc(None).isoformat()
                self._save(business_id, records)
                return True
        return False

    def update(
        self,
        business_id: str,
        automation_id: str,
        changes: dict,
        *,
        approved_by: Optional[str] = None,
        approval_request_id: Optional[str] = None,
        now: Optional[datetime] = None,
    ) -> Optional[dict]:
        """Apply an owner-approved configuration update."""

        allowed = {
            "name", "action_type", "instructions", "frequency",
            "time_of_day", "day_of_week",
        }
        unexpected = set(changes) - allowed
        if unexpected:
            raise ValueError("Unsupported automation fields: " + ", ".join(sorted(unexpected)))

        records = self._load(business_id)
        for item in records:
            if item.get("id") != automation_id:
                continue
            merged = {**item, **{key: value for key, value in changes.items() if value is not None}}
            merged["name"] = " ".join(str(merged.get("name") or "").strip().split())
            merged["instructions"] = " ".join(
                str(merged.get("instructions") or "").strip().split()
            )
            merged["action_type"] = str(merged.get("action_type") or "").strip().casefold()
            merged["frequency"] = str(merged.get("frequency") or "").strip().casefold()
            day = str(merged.get("day_of_week") or "").strip().casefold() or None
            if not merged["name"] or not merged["instructions"]:
                raise ValueError("Automation name and instructions are required.")
            if merged["action_type"] not in self.ALLOWED_ACTIONS:
                raise ValueError("Unsupported or unsafe automation action.")
            if merged["frequency"] not in self.ALLOWED_FREQUENCIES:
                raise ValueError("Automation frequency must be manual, daily, or weekly.")
            hour, minute = self._parse_time(merged.get("time_of_day", "09:00"))
            if merged["frequency"] == "weekly" and day not in self.WEEKDAYS:
                raise ValueError("Weekly automation requires a valid day_of_week.")
            current = self._utc(now)
            merged.update({
                "day_of_week": day,
                "time_of_day": f"{hour:02d}:{minute:02d}",
                "updated_at": current.isoformat(),
                "last_change_approved_by": approved_by,
                "last_change_request_id": approval_request_id,
                "next_run_at": self._next_run(
                    frequency=merged["frequency"],
                    hour=hour,
                    minute=minute,
                    day_of_week=day,
                    after=current,
                ),
            })
            item.clear()
            item.update(merged)
            self._save(business_id, records)
            return dict(item)
        return None

    def delete(self, business_id: str, automation_id: str) -> bool:
        records = self._load(business_id)
        remaining = [item for item in records if item.get("id") != automation_id]
        if len(remaining) == len(records):
            return False
        self._save(business_id, remaining)
        return True

    def due(self, business_id: str, now: Optional[datetime] = None) -> list[dict]:
        current = self._utc(now)
        due_records = []
        for item in self._load(business_id):
            if item.get("status") != "active" or not item.get("next_run_at"):
                continue
            try:
                next_run = datetime.fromisoformat(item["next_run_at"])
            except (TypeError, ValueError):
                continue
            if self._utc(next_run) <= current:
                due_records.append(dict(item))
        return due_records

    def mark_run(
        self,
        business_id: str,
        automation_id: str,
        now: Optional[datetime] = None,
        result: Optional[dict] = None,
    ) -> Optional[dict]:
        current = self._utc(now)
        records = self._load(business_id)
        for item in records:
            if item.get("id") != automation_id:
                continue
            hour, minute = self._parse_time(item.get("time_of_day", "09:00"))
            item["last_run_at"] = current.isoformat()
            item["last_run_result"] = result
            item["next_run_at"] = self._next_run(
                frequency=item.get("frequency", "manual"),
                hour=hour,
                minute=minute,
                day_of_week=item.get("day_of_week"),
                after=current,
            )
            self._save(business_id, records)
            return dict(item)
        return None

    @staticmethod
    def _utc(value: Optional[datetime]) -> datetime:
        value = value or datetime.now(timezone.utc)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _parse_time(value: str) -> tuple[int, int]:
        try:
            hour_text, minute_text = str(value).split(":", 1)
            hour, minute = int(hour_text), int(minute_text)
        except (TypeError, ValueError) as exc:
            raise ValueError("time_of_day must use 24-hour HH:MM format.") from exc
        if not 0 <= hour <= 23 or not 0 <= minute <= 59:
            raise ValueError("time_of_day must use 24-hour HH:MM format.")
        return hour, minute

    def _next_run(
        self,
        *,
        frequency: str,
        hour: int,
        minute: int,
        day_of_week: Optional[str],
        after: datetime,
    ) -> Optional[str]:
        if frequency == "manual":
            return None
        candidate = after.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if frequency == "daily":
            if candidate <= after:
                candidate += timedelta(days=1)
            return candidate.isoformat()
        target = self.WEEKDAYS[str(day_of_week)]
        days_ahead = (target - after.weekday()) % 7
        candidate += timedelta(days=days_ahead)
        if candidate <= after:
            candidate += timedelta(days=7)
        return candidate.isoformat()
