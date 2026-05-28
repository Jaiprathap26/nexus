# 🚀 NEXUS AI — Freelancer Intelligence Suite

**NEXUS AI** is a production-ready business intelligence platform designed for freelancers and small agencies. It automates the "business" side of freelancing—client outreach, proposal writing, and competitive analysis—using the high-performance **Mercury-2 AI model**.

---

## ✨ Key Features

### 1. 📄 AI Proposal Agent
*   **What it does:** Generates 1,000+ word professional freelance proposals in seconds.
*   **Tech:** Uses Pydantic for strict schema enforcement and `tenacity` for reliable retries.
*   **Output:** Includes executive summary, scope, deliverables, timeline, and investment breakdown.

### 2. ✉️ Personalized Outreach Agent
*   **What it does:** Writes human-sounding cold emails tailored to a specific lead's industry and pain points.
*   **Tech:** Optimized prompts to bypass spam filters and maintain a peer-to-peer tone.

### 3. 🕵️ Competitor Spy Agent
*   **What it does:** Scrapes competitor websites and generates actionable business intelligence.
*   **Tech:** **Hybrid Scraper Engine** (HTTPX + Playwright). It automatically bypasses bot protection (403 errors) by launching a headless browser when needed.

---

## 🏗️ Production Architecture

*   **FastAPI Backend:** Asynchronous API handling for high performance.
*   **Async Job Queue:** Long-running AI tasks are processed in the background. Clients poll for status using a unique `job_id`.
*   **Reliability Layer:** Strict Pydantic validation on all LLM outputs and automated retries for flaky model responses.
*   **Observability:** Centralized logging for tracking token usage and scraping success rates.

---

## 🛠️ Setup & Installation

### 1. Clone & Install
```bash
git clone <your-repo-url>
cd nexus-ai
pip install -r requirements.txt
python -m playwright install chromium
```

### 2. Environment Configuration
**NEVER commit your `.env` file to GitHub.**
1. Copy the example file: `cp .env.example .env`
2. Open `.env` and add your keys:
```env
MERCURY_API_KEY=your_key_here
MERCURY_BASE_URL=https://api.mercury-ai.com/v1
MERCURY_MODEL=mercury-2
```

### 3. Run the Server
```bash
python -m uvicorn main:app --reload
```
Visit `http://127.0.0.1:8000/docs` to access the interactive API dashboard.

---

## 🧪 Testing
The project includes a full test suite:
```bash
python -m pytest tests/
```

## 🔒 Security Note
This project uses `.gitignore` to prevent sensitive API keys from being leaked. **Do not remove `.env` from the gitignore.** To share keys with teammates, use a secure password manager (like Bitwarden or 1Password) rather than committing them to source control.
