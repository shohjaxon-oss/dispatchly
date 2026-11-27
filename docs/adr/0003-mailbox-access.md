# ADR 0003: Inbound Mailbox Access Architecture

**Status:** Accepted  
**Date:** 2026-11-27  
**Deciders:** Core Engineering Team  
**Scope:** Step 04 (Ingestion Pipeline)

---

## Context

Dispatchers in Uzbekistan receive load postings, rate confirmations (rate cons), and broker communications primarily via email (Outlook, Gmail, Google Workspace, or custom carrier domains). To extract load data automatically, YOLBARS needs to ingest these messages into the system safely and reliably.

We evaluated two architectural approaches:
1. **Direct OAuth Integration (Google Workspace / Microsoft Graph API)**: Connecting dispatchers' individual or shared mailboxes via OAuth2 read/sync permissions.
2. **Dedicated Forwarding Addresses (Inbound Webhook via Inbound Mail Provider)**: Generating a unique unguessable email address per tenant/carrier (e.g., `in-<token>@in.yolbars.app`) to which dispatchers or automated email rules forward broker emails.

---

## Comparison: OAuth vs. Forwarding Addresses

| Evaluation Criteria | Direct OAuth (Gmail / Microsoft 365) | Dedicated Forwarding Addresses (Webhook) |
|---|---|---|
| **Security Review & Compliance** | Extremely high burden. Google CASA Tier 2/3 third-party security assessment ($15,000–$75,000/yr) for restricted scopes (`gmail.readonly`). Microsoft partner verification required. | Zero third-party audit requirements. Only standard MX/DKIM/SPF domain setup. |
| **Attack Surface & Scope** | Grants access to dispatcher's entire mailbox (personal emails, sensitive financial docs). High liability for data leakage. | Strictly limited to emails intentionally forwarded or routed by dispatcher rules. Zero access to tenant's mailbox. |
| **Tenant Onboarding UX** | "Connect with Google" one-click button, but requires admin consent for corporate domains and periodic token refreshes. | 2-minute setup: Copy unique forward address, create auto-forward filter in Gmail/Outlook for broker keywords/domains. |
| **Operational Complexity** | High: token expiration, webhook renewals, rate limit quotas, mailbox sync state tracking. | Low: standard HTTP POST webhook, stateless, horizontal scaling behind load balancer. |
| **Suitability for Uzbekistan BPO Offices** | High friction: BPO agencies manage multiple client carriers with distinct email domains, frequently changing passwords or lacking Google Workspace admin rights. | Seamless: Any dispatcher can forward relevant emails without administrative domain delegation. |

---

## Inbound Email Provider Evaluation for Uzbekistan-based Operations

We evaluated major inbound email processing services:

1. **Postmark (Inbound Webhook)**:
   - *Features*: Industry gold standard JSON inbound webhooks, robust HMAC signature verification (`X-Postmark-Signature`), automatic SPF/DKIM/DMARC checks, file attachment decoding.
   - *Pricing*: \$15/month for 10,000 emails, transparent overage (\$1.20/1,000).
   - *Uzbekistan Billing*: Accepts standard international Visa/Mastercard cards; no regional sanctions or blocking.
2. **Mailgun (Routes)**:
   - *Features*: Inbound routes, signature verification (`timestamp, token, signature` via HMAC-SHA256), SPF/DKIM validation.
   - *Pricing*: Pay-as-you-go / Foundation plan (\$35/mo).
   - *Uzbekistan Billing*: Works with international cards, but aggressive automated fraud blocks on newly created CIS/Central Asian accounts.
3. **SendGrid (Inbound Parse)**:
   - *Features*: Multipart payload parsing, MX-based routing.
   - *Limitations*: No built-in signature verification on webhook; raw multipart requires custom server verification; frequent account verification delays.
4. **Self-Hosted SMTP (e.g. Haraka / Postfix)**:
   - *Features*: Zero SaaS vendor cost.
   - *Limitations*: High operational and security burden (spam filtering, TLS management, anti-abuse, DDoS protection).

---

## Decision

1. **Adopt Inbound Forwarding Addresses via Provider-Agnostic Adapter**.
2. **Primary Provider**: **Postmark / Mailgun compatible adapter** with standard webhook signature validation, replay protection (timestamp tolerance <= 300s), and raw MIME storage.
3. **Tenant Resolution**: Tenant identity is resolved solely from the unguessable recipient token in the destination address (`in-<token>@...`). Never trust external headers for tenant scoping.
4. **Safety Defaults**:
   - Raw MIME stored in S3/MinIO for auditability.
   - HTML is sanitized to plain text using strict allowlists (`bleach`); raw HTML is never rendered in UI.
   - No remote content (images, trackers, external URLs) is fetched by the backend.

---

## Consequences

- **Positive**: Zero CASA audit costs; instant onboarding for BPO agencies; strict tenant isolation.
- **Negative**: Requires dispatchers to set up an email filter or rule once per carrier. Clear onboarding guides for Gmail and Outlook must be provided in the UI.
