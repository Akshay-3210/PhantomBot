# Chatbot with Persistent Chat History

A Streamlit chatbot with account registration, email OTP verification, Google sign-in, and per-user conversation history. LangGraph runs the chat flow and stores checkpoints in PostgreSQL.

## Features

- Register and log in with email and password
- Verify an email address with a short-lived OTP, or request a new OTP
- Optional Google sign-in
- Stream responses from Groq's `openai/gpt-oss-20b` model
- Save each conversation as a LangGraph thread in PostgreSQL
- List, reopen, and delete the signed-in user's threads
- Store thread ownership separately so users only access their own conversations

> The current chatbot is a general chat assistant. Resume upload and resume-grounded retrieval are not implemented yet.

## Stack

Python, Streamlit, LangGraph, LangChain Groq, PostgreSQL, Psycopg, bcrypt, and SMTP email delivery.

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/Akshay-3210/Chatbot_With_Resume-Chathistory_features.git
cd Chatbot_With_Resume-Chathistory_features
```

### 2. Create a virtual environment and install packages

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Then install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the repository root:

```env
DATABASE_URL="postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require"
GROQ_API_KEY="your-groq-api-key"
SMTP_EMAIL="your-email@gmail.com"
SMTP_PASSWORD="your-gmail-app-password"
```

The database URL must point to the PostgreSQL database used by both authentication and LangGraph checkpoints. For Gmail SMTP, use an App Password. Keep `.env` private; it is excluded by `.gitignore`.

### 4. Create the authentication and thread tables

Run this SQL once in the target PostgreSQL database. The `user_id` types must match `users.id`.

```sql
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT,
    google_id TEXT UNIQUE,
    email_verified BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS email_verifications (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    otp_hash TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS email_verifications_user_created_idx
    ON email_verifications (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS chat_threads (
    thread_id TEXT PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS chat_threads_user_created_idx
    ON chat_threads (user_id, created_at DESC);
```

On startup, `PostgresSaver.setup()` creates or updates LangGraph's checkpoint tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, and `checkpoint_migrations`).

### 5. Optional: configure Google sign-in

Create `.streamlit/secrets.toml`:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "a-long-random-secret"
client_id = "your-google-oauth-client-id"
client_secret = "your-google-oauth-client-secret"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Add `http://localhost:8501/oauth2callback` as an authorized redirect URI in the Google OAuth client. Keep `secrets.toml` private; it is excluded by `.gitignore`. Email/password login works without Google OAuth configuration.

### 6. Start the app

Run from the repository root:

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Database model

- `users.id` identifies the account.
- `chat_threads.user_id` maps a thread to its owner.
- `chat_threads.thread_id` is the same ID LangGraph stores in its checkpoint tables.
- LangGraph checkpoint tables store conversation state; `chat_threads` provides user ownership.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
