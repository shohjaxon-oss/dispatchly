# Dispatchly Public API & Webhooks Documentation (`v1`)

**API Version:** `v1`  
**Stability Policy:** Additive fields within `/v1/*` are backwards-compatible. Breaking changes require a new major prefix (`/v2/*`) with minimum 180-day deprecation notice.

---

## 1. Authentication & Scopes

Authenticate Public API calls with your tenant API key in the `X-API-Key` header:

```bash
curl -H "X-API-Key: dsp_live_your_token_here" https://api.dispatchly.app/v1/public/loads
```

### Route Scope Matrix (100% Enforced)

| Method & Path | Required Scope | Description |
|---|---|---|
| `GET /v1/public/loads` | `loads:read` | List tenant loads |
| `POST /v1/public/loads` | `loads:write` | Create load record |
| `GET /v1/public/brokers` | `brokers:read` | List tenant brokers and verification status |
| `GET /v1/public/invoices` | `invoices:read` | List tenant invoices |

---

## 2. Outgoing Webhooks & HMAC Signature Verification

All outgoing webhook deliveries include:
- `X-Dispatchly-Event`: Event type (e.g. `load.created`, `load.status_changed`, `document.added`, `invoice.paid`, `compliance.expiring`)
- `X-Dispatchly-Delivery`: Unique delivery UUID
- `X-Dispatchly-Signature`: `t=<unix_timestamp>,v1=<hmac_sha256_hex>`

### Verification Example (Python)

```python
import hashlib
import hmac
import time

def verify_dispatchly_webhook(secret: str, sig_header: str, raw_body: str, tolerance_s: int = 300) -> bool:
    parts = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
    ts = int(parts["t"])
    if abs(int(time.time()) - ts) > tolerance_s:
        return False  # Replay protection window exceeded
    expected = hmac.new(
        secret.encode("utf-8"),
        f"{ts}.{raw_body}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(parts["v1"], expected)
```
