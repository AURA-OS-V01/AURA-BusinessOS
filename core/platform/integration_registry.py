"""Inactive-by-default connection catalogue for AURA.

Registration is not activation. External providers remain locked until a
future connection flow securely verifies credentials, scopes, webhooks, and an
explicit platform-level enable flag.
"""

from __future__ import annotations

import os


_INTEGRATIONS = [
    ("gmail", "Gmail / Google Workspace", "Inbox, drafts, approved sending and attachment intake", ["Google OAuth client", "Encrypted refresh token", "Pub/Sub topic"], ["gmail.readonly", "gmail.modify", "gmail.send"]),
    ("whatsapp_business", "WhatsApp Business", "Customer messaging, templates, delivery events and lead intake", ["Meta app", "Phone number ID", "System-user token", "Webhook secret"], ["whatsapp_business_messaging", "whatsapp_business_management"]),
    ("google_calendar", "Google Calendar", "Availability, appointments and reminders", ["Google OAuth client", "Encrypted refresh token", "Webhook endpoint"], ["calendar.events", "calendar.freebusy"]),
    ("google_drive", "Google Drive", "Authorized file knowledge and document export", ["Google OAuth client", "Encrypted refresh token"], ["drive.file", "drive.readonly"]),
    ("google_sheets", "Google Sheets", "Operational imports and approved report exports", ["Google OAuth client", "Encrypted refresh token"], ["spreadsheets"]),
    ("google_meet", "Google Meet", "Transcript and meeting-action intake", ["Google Workspace OAuth", "Events subscription"], ["meetings.space.readonly"]),
    ("google_ads", "Google Ads", "Campaign reporting and owner-approved optimization proposals", ["Developer token", "OAuth client", "Customer ID"], ["adwords"]),
    ("meta_ads", "Meta Ads", "Facebook and Instagram ad reporting and creative analysis", ["Meta app", "Business ID", "Ad account ID", "System-user token"], ["ads_read"]),
    ("google_analytics", "Google Analytics 4", "Website and funnel analytics", ["Google OAuth", "GA4 property ID"], ["analytics.readonly"]),
    ("google_search_console", "Google Search Console", "Organic search performance and SEO opportunities", ["Google OAuth", "Verified site property"], ["webmasters.readonly"]),
    ("shopify", "Shopify", "Products, customers, orders and fulfillment", ["Shop domain", "Custom app", "Admin API token", "Webhook secret"], ["read_products", "read_orders", "read_customers"]),
    ("woocommerce", "WooCommerce", "Products, customers and orders", ["Store URL", "REST API consumer key and secret", "Webhook secret"], ["read"]),
    ("stripe", "Stripe", "Payments, subscriptions, refunds and payouts", ["Restricted API key", "Webhook signing secret"], ["Read-only resources; narrowly scoped write actions later"]),
    ("paynow", "Paynow Zimbabwe", "Payment initiation and reconciliation", ["Integration ID", "Integration key", "Result and return URLs"], ["Merchant integration"]),
    ("ecocash", "EcoCash", "Merchant payment status and reconciliation", ["Approved merchant/API relationship", "Credentials", "Callback endpoint"], ["Provider-approved merchant scopes"]),
    ("xero", "Xero", "Invoices, bills, accounts and financial reporting", ["OAuth app", "Encrypted refresh token", "Tenant ID"], ["accounting.transactions", "accounting.reports.read"]),
    ("quickbooks", "QuickBooks Online", "Customers, invoices, expenses and reports", ["Intuit app", "OAuth tokens", "Realm ID"], ["com.intuit.quickbooks.accounting"]),
    ("hubspot", "HubSpot", "Contacts, companies, deals and activities", ["Private app or OAuth app", "Encrypted token"], ["crm.objects contacts/companies/deals read"]),
    ("salesforce", "Salesforce", "Leads, accounts, opportunities and activity", ["Connected app", "OAuth tokens", "Instance URL"], ["api", "refresh_token"]),
    ("slack", "Slack", "Internal alerts and controlled task intake", ["Slack app", "Bot token", "Signing secret"], ["chat:write", "channels:read", "selected history scopes"]),
    ("microsoft_teams", "Microsoft Teams", "Internal alerts and collaboration events", ["Microsoft Entra app", "OAuth credentials", "Tenant ID"], ["Selected Microsoft Graph scopes"]),
    ("notion", "Notion", "Authorized knowledge and project records", ["Notion integration", "Token", "Shared page/database IDs"], ["read_content", "insert_content"]),
    ("airtable", "Airtable", "Structured operational records", ["OAuth or personal access token", "Base IDs"], ["data.records:read", "schema.bases:read"]),
    ("twilio", "Twilio", "SMS and voice delivery", ["Account SID", "Restricted auth credentials", "Phone number", "Webhook validation"], ["Messaging/Voice as approved"]),
    ("social_channels", "Social channels", "Owner-approved publishing and engagement analytics", ["Each platform business account", "OAuth tokens", "Webhook subscriptions"], ["Minimum publishing and insights scopes"]),
    ("esignature", "Electronic signature provider", "Agreement delivery and signature tracking", ["Provider account", "OAuth/API app", "Webhook secret"], ["Templates, envelopes and status"]),
    ("sentry", "Sentry", "Production error and performance monitoring", ["Sentry project", "DSN", "Server auth token for release data"], ["Event ingest"]),
    ("cloud_storage", "Production object storage", "Encrypted documents, exports and backups", ["Private bucket", "Workload identity", "KMS key", "Lifecycle policy"], ["Least-privilege object access"]),
    ("identity_provider", "Production identity provider", "Verified email, password recovery and MFA", ["Tenant/project", "OAuth/OIDC client", "Redirect URLs"], ["openid", "profile", "email"]),
    ("push_notifications", "Mobile push provider", "Owner alerts on supported devices", ["Apple/Google push credentials", "App registration"], ["Push delivery"]),
    ("generic_webhook", "Custom API / Webhook", "Narrowly scoped connections to other business systems", ["HTTPS endpoint", "Authentication", "Signing secret", "JSON schema"], ["Explicit per-action scope"]),
]


def integration_catalog():
    return [
        {
            "provider": provider,
            "name": name,
            "intended_use": intended_use,
            "requirements": list(requirements),
            "permissions": list(permissions),
        }
        for provider, name, intended_use, requirements, permissions in _INTEGRATIONS
    ]


class IntegrationRegistry:
    """Reports readiness while enforcing the global inactive-by-default lock."""

    def __init__(self, external_enabled=None):
        if external_enabled is None:
            external_enabled = os.getenv("AURA_EXTERNAL_CONNECTIONS_ENABLED", "").casefold() == "true"
        self.external_enabled = bool(external_enabled)

    def status(self, provider):
        needle = str(provider or "").strip().casefold()
        record = next(
            (
                item for item in integration_catalog()
                if item["provider"].casefold() == needle
                or item["name"].casefold() == needle
            ),
            None,
        )
        if record is None:
            raise KeyError(f"Unknown integration: {provider}")
        # This release intentionally has no provider activation flow. The
        # platform flag alone cannot mark a connector as connected.
        return {
            **record,
            "configured": False,
            "active": False,
            "status": "not_connected",
            "activation_locked": True,
            "platform_external_connections_enabled": self.external_enabled,
        }

    def statuses(self):
        return [self.status(item["provider"]) for item in integration_catalog()]

    def checklist(self):
        return {
            "external_connections_active": False,
            "activation_policy": "Connection UI, encrypted credential storage, scope verification, webhook validation, and owner authorization must be implemented before activation.",
            "connections": self.statuses(),
        }
