# Meta Lead Ads to CRM: write-up

**Tools and why.** Python/FastAPI for explicit control over retries and duplicates; Supabase Postgres as the
CRM and queue (unique keys enforce dedupe); Telegram for instant, free alerts; Render for hosting; cron-job.org
to trigger reconciliation.

**No loss, no duplicates.** Each signal's signature is checked and its `leadgen_id` saved before we reply 200.
`leadgen_id` is the primary key, so a repeated notification does nothing. Processing retries with backoff
(30 s, doubling, max 1 h) and never gives up; each failure is logged in `failures`, with a Telegram warning
on the fifth. The CRM row is written before the alert. The same phone on the same form stays one row, and the
new enquiry ID is appended to it. Every 5 minutes `/reconcile` compares all leads Meta holds with our inbox
and queues missing ones; this covers the daily check. An alert could repeat only if the process died between
sending it and recording it.

**If the system is down.** Meta redelivers failed webhooks for a limited period, and reconciliation recovers
anything still missing while Meta retains the lead (90 days).

**Bad phone numbers.** Indian numbers become +91XXXXXXXXXX. Anything else is kept as typed and flagged
`phone_valid = false`, never dropped.

**Hardest part of the Meta setup.** [FILL IN: what actually happened and how you fixed it]

**For 5 firms.** Add a `clients` table (Page ID, encrypted Page token, Telegram chat, form settings); route by
the webhook's Page ID; add `client_id` to every table and dedupe key; reconcile per client; per-client access
rules; a proper job queue with multiple workers; always-on paid hosting; Meta App Review and business
verification for access to other firms' Pages; monitoring per client.

**Hours spent.** [FILL IN]
