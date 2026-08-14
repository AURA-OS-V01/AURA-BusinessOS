"""Approval-gated WhatsApp Business and Gmail delivery adapters."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request

from email.message import EmailMessage
from pathlib import Path


class WhatsAppConnector:
    def __init__(self):
        self.token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
        self.graph_version = os.getenv("WHATSAPP_GRAPH_API_VERSION", "").strip()

    def status(self) -> dict:
        credential_fields_present = bool(self.token and self.phone_number_id and self.graph_version)
        return {
            "provider": "whatsapp_business",
            "name": "WhatsApp Business",
            "configured": False,
            "active": False,
            "activation_locked": True,
            "credential_fields_present": credential_fields_present,
            "missing": [
                name
                for name, value in (
                    ("WHATSAPP_ACCESS_TOKEN", self.token),
                    ("WHATSAPP_PHONE_NUMBER_ID", self.phone_number_id),
                    ("WHATSAPP_GRAPH_API_VERSION", self.graph_version),
                )
                if not value
            ],
        }

    def send_text(self, recipient: str, message: str) -> dict:
        if not self.status()["configured"]:
            raise RuntimeError("WhatsApp Business is registered but intentionally inactive in this release.")
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": str(recipient).strip(),
            "type": "text",
            "text": {"preview_url": False, "body": str(message).strip()},
        }
        url = (
            f"https://graph.facebook.com/{self.graph_version}/"
            f"{self.phone_number_id}/messages"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        return _json_request(request)


class GmailConnector:
    def __init__(self):
        self.token_file = os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "").strip()

    def status(self) -> dict:
        exists = bool(self.token_file and Path(self.token_file).is_file())
        return {
            "provider": "gmail",
            "name": "Gmail / Google Workspace",
            "configured": False,
            "active": False,
            "activation_locked": True,
            "credential_fields_present": exists,
            "missing": [] if exists else ["GOOGLE_OAUTH_TOKEN_FILE"],
        }

    def _access_token(self) -> str:
        if not self.status()["configured"]:
            raise RuntimeError("Gmail is registered but intentionally inactive in this release.")
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials

        credentials = Credentials.from_authorized_user_file(self.token_file)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            Path(self.token_file).write_text(credentials.to_json(), encoding="utf-8")
        if not credentials.valid or not credentials.token:
            raise RuntimeError("Google OAuth credentials are invalid or expired.")
        return credentials.token

    def send_email(self, recipient: str, subject: str, body: str) -> dict:
        message = EmailMessage()
        message["To"] = str(recipient).strip()
        message["Subject"] = str(subject).strip()
        message.set_content(str(body).strip())
        encoded = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
        request = urllib.request.Request(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            data=json.dumps({"raw": encoded}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._access_token()}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        return _json_request(request)


def _json_request(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Provider request failed ({exc.code}): {detail}") from exc
