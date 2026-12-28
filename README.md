# Meta Lead Ads to CRM
Meta webhook -> FastAPI -> `inbox` table -> Graph API fetch -> `leads` table (CRM) -> Telegram.

## Setup
1. **Supabase:** new project, run `schema.sql` in the SQL editor. The CRM is Table editor > `leads`.
2. **Telegram:** create a bot with @BotFather, send it a message, then open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
3. **Meta:** create a test Page, an Instant Form (name, phone, budget, location) and a developer app with Webhooks.
4. **Deploy (Render):** build `pip install -r requirements.txt`, start
   `uvicorn app:app --host 0.0.0.0 --port $PORT`, add the variables from `.env.example`.
5. **Page token:** in Graph API Explorer pick your app, add `leads_retrieval`, `pages_manage_metadata`,
   `pages_show_list`, `pages_read_engagement`, `pages_manage_ads`, and generate a user token.
   Extend it in the Access Token Debugger, then call `GET /me/accounts`: that gives PAGE_ID and the Page token.
6. **Webhook:** app > Webhooks > Page: URL `https://<app>/webhook`, your VERIFY_TOKEN, subscribe `leadgen`.
7. **Subscribe the Page (easy to miss):** in Explorer, with the Page token:
   `POST /<PAGE_ID>/subscribed_apps?subscribed_fields=leadgen`
8. Set privacy policy URL to `https://<app>/privacy` and switch the app to **Live**.
9. **cron-job.org:** every 5 minutes, `POST https://<app>/reconcile` with header `X-Key: <RECONCILE_KEY>`.
   This also stops the free host sleeping.
10. Test at developers.facebook.com/tools/lead-ads-testing.

Local run: `uvicorn app:app --env-file .env`. Tests: `DATABASE_URL=<throwaway db> python test_app.py`
(**drops the tables**, so never point it at the real CRM).
