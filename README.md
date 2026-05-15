# NexusAI - Cloud Chatbot

NexusAI is a Flask chatbot powered by Llama 3.3 through Groq, with conversation history stored in Aiven PostgreSQL.

## Features

- AI chat responses through Groq
- Persistent conversation history in PostgreSQL
- Create, load, and delete conversations
- Markdown rendering and code highlighting in the browser
- Responsive vanilla HTML/CSS/JS frontend

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- AI: Groq API using `llama-3.3-70b-versatile`
- Database: Aiven PostgreSQL

## Local Setup

1. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

3. Create `.env` from `.env.example` and fill in:

```env
DATABASE_URL=postgresql://avnadmin:YOUR_PASSWORD@YOUR_HOST:YOUR_PORT/defaultdb?sslmode=require
GROQ_API_KEY=gsk_your_groq_api_key_here
SECRET_KEY=change-this-to-any-random-string
```

Use the exact Aiven Service URI from the Aiven console. If Aiven rotates or resets the password, update `DATABASE_URL`.

4. Create database tables:

```powershell
python db_setup.py
```

5. Run the app:

```powershell
python app.py
```

Open `http://localhost:5000`.

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Serve chat UI |
| `GET` | `/api/health` | Check Groq and database status |
| `POST` | `/api/chat` | Send a message and receive an AI response |
| `GET` | `/api/conversations` | List conversations |
| `POST` | `/api/conversations` | Create a conversation |
| `GET` | `/api/conversations/<id>` | Load one conversation |
| `DELETE` | `/api/conversations/<id>` | Delete one conversation |

## Project Structure

```text
Cloud_computing_mini_project/
├── app.py
├── db_setup.py
├── requirements.txt
├── .env.example
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── README.md
```

## Troubleshooting

- If `/api/health` says `database: disconnected`, run `python db_setup.py` and check the exact Aiven error.
- `password authentication failed for user "avnadmin"` means the password in `DATABASE_URL` is wrong or outdated.
- Make sure the Aiven URI includes `sslmode=require`.
- If Groq is missing, add `GROQ_API_KEY` to `.env` and restart Flask.
