# CHATBOT_FYP — Chatbot Learning App

A study website for class 9 and 10 students, built as a final-year project:

- **Chatbot:** answers class 9/10 questions, or answers only from notes a teacher uploaded (RAG mode).
- **Practice papers:** generates new practice papers, with an answer guide, from uploaded past papers.
- **Admin dashboard:** teachers upload, edit and delete notes and past papers.

Answers are shown as they are written: a chat answer starts appearing after about 7–20 seconds, a
5-question practice paper after about 45 seconds, on a laptop CPU. Everything runs on the computer itself: a built-in AI model (Microsoft Phi-4-mini, int4 ONNX) with an
exact calculator for its arithmetic, and a local search model for the notes. No API keys and no online
services; internet is needed only once, to install packages and download the models.

| Part | Folder | Built with |
|---|---|---|
| Backend (API) | `backend/` | Python 3.12, Django 4.2, Django REST Framework, SQLite, onnxruntime-genai |
| Frontend (website) | `Past_Papers/` | React 19 (Create React App) |

## Getting started

- **Clients and teachers:** follow [Client_Setup_Guide.pdf](Client_Setup_Guide.pdf) (Windows, step by step).
- **Developers:** see [SETUP.md](SETUP.md) for the full setup, settings, tests and troubleshooting.

**Quickest way on Windows:** install Python 3.12 and Node.js 24, download this repository
(**Code → Download ZIP**), unzip it to a short path such as `C:\Projects\CHATBOT_FYP`, then:

1. Double-click **`setup.bat`** once (about an hour, mostly the one-time 5 GB AI download).
2. Double-click **`start.bat`** whenever you want to use the app. It opens http://localhost:3000.
3. Sign up, then double-click **`make-admin.bat`** to make a teacher's account an admin.

The same by hand (from the project folder):

```
cd backend
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py download_llm
.\venv\Scripts\python.exe manage.py load_samples
.\venv\Scripts\python.exe manage.py runserver
```

In a second terminal:

```
cd Past_Papers
npm ci
npm start
```

Then open http://localhost:3000. Sign-up creates student accounts; make a teacher an admin with
`python manage.py make_admin <email>`.

A sample past paper, "Physics Board 2024 (sample)" (`backend/samples/`), is added by setup, so a
new install can generate a practice paper straight away.

## Not in this repository

The AI models (~5 GB, fetched by `download_llm`), the database, uploaded PDFs, `.env` settings files,
`venv` and `node_modules` are created on each machine and are deliberately left out.
