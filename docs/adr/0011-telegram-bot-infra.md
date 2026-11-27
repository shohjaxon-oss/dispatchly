# ADR-0011: Multi-Tenant Telegram Driver Bot Infrastructure & Protocol Limits

## Status
Accepted

## Context
Commercial freight dispatch requires reliable, low-friction mobile communication between fleet dispatchers and long-haul truck drivers.
Drivers frequently operate in transit across North America with variable mobile connectivity and speak primary languages including Uzbek, Russian, and English.
Prior to Step 07, the platform contained mock simulator buttons (`DriverPanel.tsx`) without real Telegram connectivity.

## Telegram Bot API Specifications & Enforced Limits
Based on the official [Telegram Bot API Documentation](https://core.telegram.org/bots/faq#broadcasting-to-users):

1. **Global Sending Limit**: Maximum **30 messages per second** across all chats combined. Exceeding this triggers HTTP 429 `Too Many Requests` with `retry_after`.
2. **Individual Chat Limit**: Maximum **1 message per second** to a specific user chat. Bursts are permitted up to ~3 messages before throttling.
3. **Group Chat Limit**: Maximum **20 messages per minute** per group.
4. **Message Text Capacity**: Maximum **4,096 UTF-8 characters** per message body. Messages exceeding 4,096 characters must be paginated or chunked.
5. **Media Caption Capacity**: Maximum **1,024 characters** for photos and documents.
6. **File Intake Limit**: Maximum **20 MB** download payload limit via standard Bot API endpoint. Large document transfers must validate content-length before downloading.

## Architectural Decisions

### 1. Webhook Ingestion with Secret Token Authentication
- Incoming updates are received over HTTPS via `POST /v1/telegram/webhook`.
- Every incoming request MUST be validated against the `X-Telegram-Bot-Api-Secret-Token` header.
- If the secret token is missing or does not match the securely configured `TELEGRAM_WEBHOOK_SECRET`, the request is immediately rejected with **HTTP 403 Forbidden**.
- Production environments fail closed if `TELEGRAM_BOT_TOKEN` or `TELEGRAM_WEBHOOK_SECRET` are not configured.

### 2. Idempotent Deduplication (Update ID Dedup)
- Telegram guarantees at-least-once delivery; network timeouts cause Telegram to retry the same `update_id`.
- The webhook handler performs atomic deduplication using an immutable `telegram_update_log` persistence store with a unique constraint on `update_id`.
- If an update with an identical `update_id` has already been recorded, the handler immediately returns **HTTP 200 OK** without reprocessing or duplicating side-effects.

### 3. Asynchronous Outbox Dispatching (Zero Direct Outbound Calls)
- Webhook request handlers and dispatcher API endpoints **NEVER** make direct HTTP calls to `https://api.telegram.org/bot<token>/sendMessage`.
- Outbound messages are recorded as `telegram.outbound` events in the transactional outbox (`outbox_event` table) within the same database transaction.
- Background worker processes (`arq` / asyncio worker) consume the outbox queue, enforcing the 30 msg/sec global and 1 msg/sec per-chat rate limits with token-bucket scheduling and exponential backoff on HTTP 429.

### 4. Resilient Error Handling
- **Blocked Bot (`403 Forbidden: bot was blocked by the user`)**: The system marks `DriverChannel.status = 'blocked'`, suspends location polling, and alerts the dispatcher in the Load Hub.
- **Chat Not Found (`400 Bad Request: chat not found`)**: The channel is marked as `'unreachable'`, notifying the dispatcher to re-issue a deep-link invitation.

### 5. Structured Privacy & PII Protection
- Webhook request logs strictly omit message text, personal phone numbers, and raw GPS coordinates. Logs record only metadata: `update_id`, `update_type`, `chat_id_hash`, and latency.

## Token Rotation Runbook
1. Create a secondary token in Telegram `@BotFather` using `/token`.
2. Update the environment secret `YOLBARS_TELEGRAM_BOT_TOKEN` in Kubernetes / Docker secrets.
3. Deploy updated worker pods.
4. Execute `setWebhook` API call pointing to the new secret token:
   `POST https://api.telegram.org/bot<NEW_TOKEN>/setWebhook?url=https://<domain>/v1/telegram/webhook&secret_token=<NEW_SECRET>`
5. Revoke the old token in `@BotFather`.
