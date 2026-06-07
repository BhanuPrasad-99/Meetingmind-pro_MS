# -MeetingMind_MS
# 🧠 MeetingMind Pro
### Agentic Work Intelligence Platform
**Microsoft Build AI Hackathon 2026 — Theme: AI at Work: Productivity & Teamwork Reimagined**

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.1-black?logo=flask)](https://flask.palletsprojects.com)
[![Groq](https://img.shields.io/badge/Groq-LLaMA%203.3%2070B-orange)](https://groq.com)
[![Render](https://img.shields.io/badge/Deployed%20on-Render-46E3B7?logo=render)](https://meetingmind-pro.onrender.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

> **Live Demo:** [https://meetingmind-pro.onrender.com](https://meetingmind-pro.onrender.com)

---

## 📌 Overview

MeetingMind Pro is an AI-powered meeting intelligence platform that transforms raw meeting transcripts into structured, actionable insights. Built for the modern workplace, it uses **LLaMA 3.3 70B via Groq** to extract decisions, action items, and next steps — and layers on top a coaching engine, pattern detector, and analytics dashboard to help teams continuously improve their meeting culture.

---

## ✨ Features

### 🤖 AI-Powered Analysis
- **Smart Summarization** — Extracts 4 key insights from any meeting transcript
- **Action Item Extraction** — Identifies tasks with owner, deadline, and priority
- **Decision Logging** — Captures all decisions made during the meeting
- **Next Steps Planning** — Generates a structured follow-up agenda
- **Sentiment Analysis** — Detects overall meeting tone (Positive / Neutral / Negative)
- **Speaker Detection** — Identifies all participants from the transcript
- **Topic Tagging** — Labels the key discussion topics

### 📊 Meeting Effectiveness Score
- Python-calculated score (0–100) across 5 weighted dimensions:
  - Decision quality
  - Task ownership & deadlines
  - Next steps clarity
  - Participation level
  - Meeting sentiment
- Grade labels: **Excellent / Good / Average / Poor**

### 🏋️ AI Meeting Coach
- Rule-based coaching tips generated instantly (no extra API call)
- Flags unowned tasks, missing deadlines, low participation, negative sentiment
- Positive reinforcement for well-structured meetings

### 🔍 Cross-Meeting Pattern Detector
- Scans last 20 meetings for recurring topics and recurring blockers
- Surfaces patterns like "budget", "delays", "blockers" that appear repeatedly

### ✅ Task Management
- View all action items across all meetings in one place
- Toggle task completion status
- Filter by priority, owner, deadline

### 📈 Analytics Dashboard
- Average effectiveness score over time
- Grade distribution chart
- Weekly meeting frequency
- Task completion rate
- Top recurring topics and blockers

### 📤 Export & History
- Export any meeting as a formatted `.txt` report
- Full meeting history with scores
- Delete meetings from history

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, Flask 3.1 |
| AI / LLM | LLaMA 3.3 70B via Groq API |
| Database | SQLite (via Python `sqlite3`) |
| Frontend | HTML, CSS, JavaScript (Jinja2 templates) |
| Deployment | Render (Web Service) |
| API Client | OpenAI SDK (pointed at Groq base URL) |

---
### For example samples 
<img width="1568" height="675" alt="image" src="https://github.com/user-attachments/assets/b6cdc8a8-1abb-4c2e-be60-a9885d9c5e15" />
<img width="646" height="732" alt="image" src="https://github.com/user-attachments/assets/d8d874cc-5602-4618-a4fd-3c582f6cf512" />
<img width="1568" height="676" alt="image" src="https://github.com/user-attachments/assets/bbf9cd2b-6772-4ec3-bfd4-7ca9943790d0" />
<img width="1568" height="683" alt="image" src="https://github.com/user-attachments/assets/37538ff4-bde2-460a-9719-6614d9607f54" />

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A [Groq API Key](https://console.groq.com) (free tier available)

### Local Setup

```bash
# 1. Clone the repository
git clone https://github.com/BhanuPrasad-99/Meetingmind-pro_MS.git
cd Meetingmind-pro_MS

# 2. Install dependencies
pip install flask openai python-dotenv gunicorn

# 3. Create a .env file
echo "GROQ_API_KEY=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" > .env

# 4. Run the app
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

---

## 🌐 Deployment (Render)

1. Push your code to GitHub
2. Create a new **Web Service** on [Render](https://meetingmind-pro.onrender.com/)
3. Set **Build Command:** `pip install flask openai python-dotenv gunicorn`
4. Set **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
5. Add environment variable: `GROQ_API_KEY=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
`
6. Deploy — your app will be live at `https://meetingmind-pro.onrender.com/`

---

## 📁 Project Structure

```
Meetingmind-pro_MS/
├── app.py              # Main Flask application & all API routes
├── meetings.db         # SQLite database (auto-created)
├── templates/
│   └── index.html      # Single-page frontend UI
├── .gitignore
└── README.md
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main UI |
| GET | `/ping` | Health check |
| POST | `/summarize` | Analyze a transcript |
| GET | `/history` | List all past meetings |
| GET | `/history/<id>` | Get a specific meeting |
| GET | `/analytics` | Aggregated analytics data |
| GET | `/tasks` | All tasks across meetings |
| POST | `/tasks/toggle` | Mark a task complete/incomplete |
| GET | `/export/<id>` | Download meeting as `.txt` |
| DELETE | `/delete/<id>` | Delete a meeting |

---

## 💡 How It Works

1. **Paste** a meeting transcript into the UI
2. **Click Analyze** — the transcript is sent to LLaMA 3.3 70B via Groq
3. The model returns structured JSON with summary, action items, decisions, sentiment, speakers, and topics
4. MeetingMind Pro **calculates an effectiveness score** in Python (no LLM hallucination risk)
5. A **rule-based coaching engine** generates instant improvement tips
6. Everything is **saved to SQLite** for history, analytics, and task tracking

---

## 🏆 Hackathon Context

Built for the **Microsoft Build AI Hackathon 2026** under the theme *"AI at Work: Productivity & Teamwork Reimagined"*.

Key differentiators:
- Agentic pipeline: LLM extracts raw data → Python scores & coaches → DB persists → Analytics surfaces patterns
- No hallucination risk on scoring (pure Python calculation)
- Cross-meeting intelligence via pattern detection
- Zero-config deployment on Render

---

## 👤 Author

**Bhanu Prasad Boddu**
B.Tech Computer Science, Vignan Institute of Technology & Science, Hyderabad
- GitHub: [@BhanuPrasad-99](https://github.com/BhanuPrasad-99)

---

## 📄 License

This project is licensed under the MIT License.
