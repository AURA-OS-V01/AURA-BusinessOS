"""Owner-gated automation change requests for AURA."""

from __future__ import annotations

import json
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .automation_store import AutomationStore


class AutomationChangeRequestStore:
    ALLOWED_CHANGES = {"create", "update", "pause", "resume", "delete"}

    def __init__(self, storage_dir="aura_platform/automation_approvals"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, business_id: str) -> Path:
        safe = "".join(
            character if character.isalnum() or character in "-_" else "_"
            for character in str(business_id)
        ).strip("_")
        if not safe:
            raise ValueError("Automation request requires a valid business_id.")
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

    def propose(
        self,
        *,
        business_id: str,
        change_type: str,
        payload: Optional[dict] = None,
        automation_id: Optional[str] = None,
        reason: str = "",
        proposed_by: str = "aura_chat",
    ) -> dict:
        change_type = str(change_type or "").strip().casefold()
        if change_type not in self.ALLOWED_CHANGES:
            raise ValueError("Unsupported automation change request.")
        payload = {
            key: value for key, value in dict(payload or {}).items()
            if value is not None
        }
        if change_type == "create":
            required = {"name", "action_type", "instructions", "frequency"}
            missing = sorted(required - set(payload))
            if missing:
                raise ValueError("Create request is missing: " + ", ".join(missing))
        elif not automation_id:
            raise ValueError(f"{change_type.title()} request requires automation_id.")
        if change_type == "update" and not payload:
            raise ValueError("Update request requires at least one changed field.")

        records = self._load(business_id)
        for item in records:
            if (
                item.get("status") == "pending"
                and item.get("change_type") == change_type
                and item.get("automation_id") == automation_id
                and item.get("payload") == payload
            ):
                return {**item, "deduplicated": True}

        now = datetime.now(timezone.utc).isoformat()
        request = {
            "id": str(uuid.uuid4()),
            "business_id": business_id,
            "change_type": change_type,
            "automation_id": automation_id,
            "payload": payload,
            "reason": " ".join(str(reason or "").strip().split()),
            "proposed_by": proposed_by,
            "status": "pending",
            "owner_approval_required": True,
            "created_at": now,
            "resolved_at": None,
            "resolved_by": None,
            "result": None,
        }
        records.append(request)
        self._save(business_id, records)
        return dict(request)

    def list(self, business_id: str, status: Optional[str] = None) -> list[dict]:
        records = self._load(business_id)
        if status is not None:
            records = [item for item in records if item.get("status") == status]
        return [dict(item) for item in reversed(records)]

    def get(self, business_id: str, request_id: str) -> Optional[dict]:
        return next(
            (dict(item) for item in self._load(business_id) if item.get("id") == request_id),
            None,
        )

    def resolve(
        self,
        business_id: str,
        request_id: str,
        *,
        status: str,
        owner_id: str,
        result: Optional[dict] = None,
    ) -> Optional[dict]:
        if status not in {"approved", "rejected", "failed"}:
            raise ValueError("Invalid automation request resolution.")
        records = self._load(business_id)
        for item in records:
            if item.get("id") != request_id:
                continue
            if item.get("status") != "pending":
                return dict(item)
            item.update({
                "status": status,
                "resolved_at": datetime.now(timezone.utc).isoformat(),
                "resolved_by": owner_id,
                "result": result,
            })
            self._save(business_id, records)
            return dict(item)
        return None


class AutomationApprovalManager:
    """Apply automation changes only after an authenticated owner action."""

    def __init__(
        self,
        automation_store: Optional[AutomationStore] = None,
        request_store: Optional[AutomationChangeRequestStore] = None,
    ):
        self.automation_store = automation_store or AutomationStore()
        self.request_store = request_store or AutomationChangeRequestStore()

    def propose(self, **kwargs) -> dict:
        return self.request_store.propose(**kwargs)

    def approve(self, business_id: str, request_id: str, owner_id: str) -> dict:
        if not owner_id:
            raise ValueError("Owner identity is required for approval.")
        request = self.request_store.get(business_id, request_id)
        if request is None:
            return {"approved": False, "reason": "Request not found."}
        if request.get("status") != "pending":
            return {"approved": False, "reason": "Request is already resolved.", "request": request}

        action = request["change_type"]
        payload = request.get("payload") or {}
        automation_id = request.get("automation_id")
        try:
            if action == "create":
                result = self.automation_store.create(
                    business_id=business_id,
                    approved_by=owner_id,
                    approval_request_id=request_id,
                    **payload,
                )
            elif action == "update":
                result = self.automation_store.update(
                    business_id,
                    automation_id,
                    payload,
                    approved_by=owner_id,
                    approval_request_id=request_id,
                )
                if result is None:
                    raise ValueError("Automation not found.")
            elif action in {"pause", "resume"}:
                status = "paused" if action == "pause" else "active"
                changed = self.automation_store.set_status(
                    business_id,
                    automation_id,
                    status,
                    approved_by=owner_id,
                    approval_request_id=request_id,
                )
                if not changed:
                    raise ValueError("Automation not found.")
                result = self.automation_store.get(business_id, automation_id)
            elif action == "delete":
                if not self.automation_store.delete(business_id, automation_id):
                    raise ValueError("Automation not found.")
                result = {"deleted": True, "automation_id": automation_id}
            else:
                raise ValueError("Unsupported automation change request.")
        except (TypeError, ValueError) as exc:
            failed = self.request_store.resolve(
                business_id,
                request_id,
                status="failed",
                owner_id=owner_id,
                result={"error": str(exc)},
            )
            return {"approved": False, "reason": str(exc), "request": failed}

        resolved = self.request_store.resolve(
            business_id,
            request_id,
            status="approved",
            owner_id=owner_id,
            result=result,
        )
        return {"approved": True, "request": resolved, "result": result}

    def reject(self, business_id: str, request_id: str, owner_id: str) -> dict:
        if not owner_id:
            raise ValueError("Owner identity is required for rejection.")
        request = self.request_store.resolve(
            business_id,
            request_id,
            status="rejected",
            owner_id=owner_id,
        )
        return {
            "rejected": bool(request and request.get("status") == "rejected"),
            "request": request,
        }
