# Meta Leads CRM 🚀
### Automated Meta Lead Ads Integration with FastAPI, PostgreSQL & Telegram

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql)](https://www.postgresql.org/)
[![Meta](https://img.shields.io/badge/Meta-Graph%20API-0866FF?logo=meta)](https://developers.facebook.com/)
[![Telegram](https://img.shields.io/badge/Telegram-Notifications-26A5E4?logo=telegram)](https://telegram.org/)

**Meta Leads CRM** is an automated lead management backend that captures leads from Meta (Facebook and Instagram) Lead Ads, processes and stores them in a PostgreSQL database, identifies repeat enquiries, and sends real-time notifications through Telegram.

Built with **FastAPI and PostgreSQL**, the system focuses on reliable webhook processing, data persistence, duplicate prevention, automatic retries, and recovery of missed leads.

---

## ✨ Key Features

- **Automated Lead Capture:** Receives new lead events directly through Meta Webhooks.
- **Secure Webhook Verification:** Validates incoming webhook requests using HMAC-SHA256 signatures.
- **Lead Enrichment:** Fetches complete lead information using the Meta Graph API.
- **PostgreSQL Integration:** Stores lead records and webhook events persistently using Supabase PostgreSQL.
- **Duplicate Detection:** Identifies repeat enquiries using normalized Indian phone numbers and form IDs.
- **Phone Number Validation:** Normalizes valid Indian mobile numbers into the `+91XXXXXXXXXX` format.
- **Telegram Notifications:** Automatically sends lead information to a configured Telegram chat.
- **Automatic Retry Mechanism:** Retries failed operations using exponential backoff, with delays capped at one hour.
- **Missed Lead Recovery:** Periodically reconciles Meta lead records against the local inbox to recover missed webhook events.
- **Failure Tracking:** Records processing errors in a dedicated database table for debugging and monitoring.
- **Background Processing:** Processes queued leads asynchronously without blocking webhook acknowledgement.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Meta Facebook / Instagram Lead Ads]
    B[Meta Webhook]
    C[FastAPI Backend]
    D[HMAC Signature Verification]
    E[(PostgreSQL Inbox Table)]
    F[Background Lead Processor]
    G[Meta Graph API]
    H[Lead Validation and Normalization]
    I[(PostgreSQL Leads Table)]
    J[Telegram Bot Notification]
    K[(Failures Table)]
    L[Automatic Retry]
    M[Meta Reconciliation]

    A --> B --> C --> D --> E
    E --> F
    F --> G --> H --> I
    I --> J
    F --> K
    K --> L --> F
    M --> E
    A -. Missed webhook recovery .-> M
```

### Lead Processing Workflow

1. A customer submits a Meta Instant Form.
2. Meta sends a `leadgen` webhook event to the FastAPI backend.
3. The backend validates the webhook signature.
4. The lead event is stored in the PostgreSQL `inbox` table.
5. A background processor retrieves the complete lead information through the Meta Graph API.
6. Phone numbers and form responses are normalized.
7. Duplicate enquiries are identified using a database-level deduplication key.
8. The lead is saved in the PostgreSQL `leads` table.
9. A Telegram notification is generated.
10. Failed operations are recorded and automatically retried.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | REST API and webhook endpoints |
| PostgreSQL | Persistent data storage |
| Supabase | Managed PostgreSQL database |
| Psycopg | PostgreSQL database connectivity |
| Meta Graph API | Fetching lead details |
| Meta Webhooks | Receiving lead events |
| Telegram Bot API | Lead notifications |
| HTTPX | External API requests |
| HMAC-SHA256 | Webhook signature verification |
| Render | Backend deployment |
| cron-job.org | Scheduled lead reconciliation |

---

## 🗄️ Database Design

The application uses three PostgreSQL tables.

### 1. `inbox`

Stores incoming webhook events before processing.

| Column | Description |
|---|---|
| `leadgen_id` | Unique Meta lead identifier |
| `source` | Event source: webhook or reconciliation |
| `status` | Processing status |
| `attempts` | Number of processing attempts |
| `next_try` | Next scheduled retry |
| `last_error` | Latest processing error |
| `raw` | Stored Meta lead response |
| `alerted_at` | Telegram notification timestamp |
| `received_at` | Event reception timestamp |

### 2. `leads`

Stores processed CRM lead records.

| Column | Description |
|---|---|
| `dedupe_key` | Unique deduplication key |
| `leadgen_ids` | Associated Meta lead identifiers |
| `name` | Customer name |
| `phone` | Normalized phone number |
| `phone_valid` | Phone validation status |
| `answers` | Original form responses in JSONB |
| `form_name` | Meta Instant Form name |
| `submitted_at` | Original submission timestamp |
| `submitted_ist` | Submission time in Indian Standard Time |
| `stage` | CRM stage (default: New) |

### 3. `failures`

Maintains a history of failed processing attempts.

| Column | Description |
|---|---|
| `id` | Unique failure record |
| `leadgen_id` | Associated Meta lead |
| `error` | Error details |
| `at` | Failure timestamp |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/privacy` | Privacy policy |
| GET | `/webhook` | Meta webhook verification |
| POST | `/webhook` | Receives and queues Meta lead events |
| POST | `/reconcile` | Recovers missed Meta leads |

### Example: Health Check

```http
GET /health
```

Response:

```json
{
  "ok": true
}
```

### Example: Meta Webhook

```http
POST /webhook
```

The endpoint verifies the HMAC-SHA256 signature, stores the incoming event, and schedules background processing.

### Example: Lead Reconciliation

```http
POST /reconcile
X-Key: YOUR_RECONCILE_KEY
```

Response:

```json
{
  "checked": 100,
  "recovered": 3
}
```

The values above illustrate the response structure.

---

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10 or higher
- Git
- Meta Developer Account
- Meta Facebook Page
- Supabase Account
- Telegram Account

### 1. Clone the Repository

```bash
git clone https://github.com/utkarsh4964-stack/meta-leads-crm.git

cd meta-leads-crm
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file using `.env.example` as a template.

```env
DATABASE_URL=your_supabase_postgresql_connection_string

APP_SECRET=your_meta_app_secret
VERIFY_TOKEN=your_webhook_verify_token

PAGE_ID=your_meta_page_id
PAGE_ACCESS_TOKEN=your_page_access_token

TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id

RECONCILE_KEY=your_secure_reconciliation_key

CONTACT_EMAIL=your_contact_email

GRAPH_VERSION=v26.0
```

**Important:** Never commit your `.env` file or expose access tokens, API credentials, or database connection strings.

### 5. Initialize the Database

1. Create a Supabase project.
2. Open the SQL Editor.
3. Execute the contents of `schema.sql`.
4. Verify that the following tables have been created:

   - `inbox`
   - `leads`
   - `failures`

### 6. Configure Telegram Notifications

1. Open Telegram.
2. Search for `@BotFather`.
3. Create a new bot using `/newbot`.
4. Copy the generated bot token.
5. Send a message to your bot.
6. Retrieve your chat ID using the Telegram Bot API.
7. Add both values to your `.env` file.

### 7. Configure Meta Webhooks

1. Create a Meta Developer App.
2. Configure Facebook Login and the required permissions.
3. Create or select a Facebook Page.
4. Create an Instant Form with fields such as name, phone, budget, and location.
5. Configure the Page Webhooks subscription for `leadgen`.
6. Set the callback URL:

```text
https://YOUR-DOMAIN/webhook
```

7. Enter the same verification token configured in `.env`.
8. Subscribe the Facebook Page to the application's `leadgen` webhook events.

### 8. Run the Application

```bash
uvicorn app:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

---

## 🧪 Testing

The repository includes an offline integration test that uses a real PostgreSQL database and mocked Meta Graph API and Telegram responses.

Run:

```bash
DATABASE_URL="YOUR_TEST_DATABASE_URL" python test_app.py
```

**Important:** The test script drops and recreates the `inbox`, `leads`, and `failures` tables. Always use a disposable test database. Never execute it against production data.

The tests cover:

- Invalid webhook signature rejection.
- Failed Meta API request handling.
- Automatic retry behaviour.
- Database persistence when Telegram delivery fails.
- Duplicate notification prevention.
- Recovery of missed leads.
- Phone number normalization.
- Indian Standard Time conversion.
- Webhook verification.

---

## 🚀 Deployment

The application can be deployed using Render and Supabase.

### Backend Deployment

1. Connect the GitHub repository to Render.
2. Select the Python web service configuration.
3. Configure the build command:

```bash
pip install -r requirements.txt
```

4. Configure the start command:

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

5. Add all required environment variables.
6. Deploy the application.

### Scheduled Reconciliation

Configure a scheduled request using cron-job.org.

**Method:** `POST`

**URL:**

```text
https://YOUR-APP.onrender.com/reconcile
```

**Header:**

```text
X-Key: YOUR_RECONCILE_KEY
```

Schedule it to execute every five minutes.

---

## 🔐 Security & Reliability

The application incorporates several reliability and security mechanisms:

- HMAC-SHA256 signature verification for incoming Meta webhooks.
- Environment-based configuration for sensitive credentials.
- Constant-time signature and reconciliation-key comparisons.
- PostgreSQL transactions for event persistence.
- Database-level unique constraints for deduplication.
- Advisory locking to prevent concurrent inbox processors.
- Exponential backoff for failed processing attempts.
- Persistent failure logging.
- PostgreSQL Row Level Security enabled on application tables.

---

## 📁 Project Structure

```text
meta-leads-crm/
│
├── app.py              # FastAPI application and processing logic
├── schema.sql          # PostgreSQL database schema
├── requirements.txt    # Python dependencies
├── test_app.py         # Integration tests
├── .env.example        # Environment configuration template
└── README.md           # Project documentation
```

---

## 🎯 Project Objective

The objective of this project is to build a reliable backend integration that eliminates manual lead collection and reduces the risk of losing customer enquiries.

By combining Meta Lead Ads, FastAPI, PostgreSQL, and Telegram, the system provides an automated workflow for capturing, processing, storing, and notifying businesses about incoming leads.

---

## 👨‍💻 Author

**Utkarsh Sharma**

- GitHub: [@utkarsh4964-stack](https://github.com/utkarsh4964-stack)
- LinkedIn: [Utkarsh Sharma](https://www.linkedin.com/in/utkarsh-sharma-62a00a311/)

---

⭐ If you find this project useful, consider giving it a star!
