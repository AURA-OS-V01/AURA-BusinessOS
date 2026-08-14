# AURA external connections checklist

All providers below are registered but inactive. Do not paste secrets into AURA
chat or commit them to source control.

Before any provider is activated, AURA needs:

- encrypted, tenant-isolated credential storage;
- a secure OAuth/consent flow or narrowly scoped service identity;
- minimum required scopes and an owner-facing permission summary;
- webhook signature, timestamp, replay, and idempotency verification;
- owner approval controls for consequential actions;
- provider sandbox tests, retries, dead-letter handling, and monitoring;
- revocation, token rotation, deletion, audit, and incident procedures.

## Existing AI runtime and future Google Workspace connections

- **Google Gemini is the existing AURA intelligence runtime**, not one of the
  future inactive business-system connections. It still requires the existing
  `GEMINI_API_KEY` for chat, grounded research, voice, image, and document work.
- **Gmail / Google Workspace:** OAuth client, encrypted refresh token, Gmail
  scopes, Cloud Pub/Sub topic, and mailbox watch renewal.
- **Google Calendar:** OAuth, event/free-busy scopes, notification channel, and
  owner confirmation before event creation.
- **Google Drive:** OAuth, owner-selected files/folders, minimal file scopes, and
  change notifications.
- **Google Sheets:** OAuth, selected spreadsheets/ranges, and separate read/write
  permission controls.
- **Google Meet:** Workspace OAuth and event subscriptions for authorized
  transcripts and meeting artifacts.
- **Google Ads:** approved developer token, OAuth, customer ID, read access first,
  and a separate approval layer before any future campaign changes.
- **Google Analytics 4:** OAuth/service identity and selected GA4 property.
- **Google Search Console:** OAuth and a verified site property.

## Messaging, collaboration, and publishing

- **WhatsApp Business Cloud API:** Meta app, business/phone IDs, system-user
  token, approved templates, webhook endpoint, verification token, and signing
  secret.
- **Slack:** app, bot token, signing secret, selected channel access, and minimal
  message scopes.
- **Microsoft Teams:** Microsoft Entra app, tenant consent, Graph scopes, and
  selected teams/channels.
- **Twilio:** account, restricted credentials, number, status callbacks, and
  webhook validation for future SMS/voice.
- **Social channels:** separate authorized business accounts for Facebook,
  Instagram, LinkedIn, TikTok, YouTube, or X; minimum publishing/insight scopes;
  owner approval before publishing.
- **Mobile push provider:** Apple/Google push credentials and registered mobile
  applications.

## Sales, commerce, payments, and accounting

- **HubSpot:** OAuth/private app with contacts, companies, deals, owners, and
  activity scopes.
- **Salesforce:** connected app, OAuth tokens, instance URL, and selected CRM
  object permissions.
- **Shopify:** shop domain, custom app, Admin API scopes, and webhook secret.
- **WooCommerce:** HTTPS store URL, scoped REST credentials, and webhook secret.
- **Stripe:** restricted API key, webhook signing secret, read-only resources
  first, and separate owner approval for any future write action.
- **Paynow Zimbabwe:** merchant approval, integration ID/key, signed result URL,
  return URL, and reconciliation rules.
- **EcoCash:** an approved merchant/API relationship, provider credentials,
  callback verification, and reconciliation rules.
- **Xero:** OAuth app, tenant ID, encrypted refresh token, and minimum accounting
  scopes.
- **QuickBooks Online:** Intuit app, OAuth tokens, realm ID, and minimum
  accounting scopes.

## Knowledge, operations, and platform infrastructure

- **Notion:** integration token and explicitly shared pages/databases.
- **Airtable:** OAuth/personal access token and selected base/table permissions.
- **Electronic signature provider:** OAuth/API app, approved templates, and
  signed status webhooks.
- **Sentry:** project DSN and restricted release/issue access for production
  observability.
- **Production object storage:** private bucket, workload identity, encryption
  key, lifecycle policy, and tested backups.
- **Production identity provider:** OIDC/OAuth tenant for email verification,
  password recovery, MFA, and role claims.
- **Custom APIs/webhooks:** HTTPS endpoints, explicit JSON schemas, narrow
  authentication, signing secret, rate limits, and per-action approval rules.

No connection should be marked active until an authoritative health check has
verified the real provider and its granted scopes.
