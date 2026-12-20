# CHATBOT_FYP — Setup & Run Guide

This guide takes you from a brand-new computer to the running app: what to install, how to set up the
backend and frontend, how to download the built-in AI model, how to start everything, and how to fix common problems.
It covers Windows (main), macOS and Linux.

## Quick start checklist

If you have done this before, this is the whole job in order. Each step is explained in detail below.

**On Windows, steps 3–7 are automated:** double-click `setup.bat` once, then `start.bat` every time
(`make-admin.bat` makes a teacher an admin). The manual steps below do the same thing and work on
macOS and Linux too.

1. Install **Python 3.12** and **Node.js 24 LTS**.
2. Copy the project to a short path, e.g. `C:\Projects\CHATBOT_FYP`.
3. Delete `backend\venv` and `Past_Papers\node_modules` if they came with the copy.
4. Backend: create a venv, `pip install -r requirements.txt`, `python manage.py migrate`,
   `python manage.py download_llm` (one-time 5 GB download of the built-in AI and search models).
5. No API keys are needed. `backend\.env` only needs a `SECRET_KEY`.
6. Frontend: `npm ci` inside `Past_Papers`.
7. Start the backend (`python manage.py runserver`) and the frontend (`npm start`) in two terminals.
8. Open http://localhost:3000 and sign up.

## 1. What the project is

The project has two programs that run at the same time and talk to each other:

| Part | Folder | Built with | Runs at |
|---|---|---|---|
| Backend (API server) | `backend/` | Python, Django 4.2, Django REST Framework, SQLite, onnxruntime, pypdf | http://127.0.0.1:8000 |
| Frontend (website) | `Past_Papers/` | JavaScript, React 19 (Create React App) | http://localhost:3000 |

**No API keys, no online services.** Everything runs inside the backend on the computer's own CPU:

| Part | What it does | Where it lives |
|---|---|---|
| Built-in AI model: Microsoft Phi-4-mini-instruct (int4 ONNX, about 4.9 GB) | Answers chatbot questions and writes practice papers | `backend/llm_model/phi-4-mini-int4/` |
| Calculator | Works out the calculations the model writes, exactly, and checks simple sums it writes on its own | `backend/core/services/calculator.py` |
| Search model: `all-MiniLM-L6-v2` (about 90 MB) | Turns PDF text and questions into vectors so the right passages can be found | `backend/llm_model/all-MiniLM-L6-v2/` |
| Knowledge base | Stores each uploaded PDF's text chunks and vectors | `DocumentChunk` table in `backend/db.sqlite3` |

Internet is needed only once, to install packages and run `python manage.py download_llm`, which fetches
both models from Hugging Face (no account). After that the app works fully offline.

**How the calculator works.** The model is told to write each calculation between `<<` and `>>`, for
example `<<20/5>>`. While it is writing, the backend computes the value exactly and gives it back
(`= 4`), and the model carries on from the correct number. Students see `20 ÷ 5 = 4`. Any sum the model
writes without the markers (e.g. `20/5 = 10`) is checked afterwards and corrected. This removes most
arithmetic mistakes. The model can still set up a problem wrongly, as any AI can: in testing, one
practice-paper answer measured a distance from the 0 cm end of a metre rule instead of from its pivot,
and the calculator cannot notice that. Teachers should check generated answer keys before using them.

**Measuring accuracy.** `python manage.py eval_accuracy` asks the model 18 class 9/10 questions with
known answers (forces, energy, heat, circuits, percentages, facts) and prints a score; an answer counts as
right only if its final number is within 0.2% of the true value. Stop the backend first; it needs the
memory. Results on the development laptop (Ryzen 7 5850U, 12 GB RAM, no graphics card):

| Setup | Score | Time per answer |
|---|---|---|
| Previous model (Phi-3.5-mini), no calculator | 16 / 18 | about 53 s |
| Phi-4-mini with the calculator | 17 / 18 | about 27 s (longest 44 s) |
| Phi-4-mini, calculator, concept-question prompt, improved checker (this version) | 18 / 18 | about 30 s (longest 47 s; fact questions 16–21 s) |

The earlier miss was a circle area the model worked out in its head (155.04, later 155.936, instead of
153.94); the checker now also reads units in a sum (`3.1416 × (7 cm)^2`) and skips a label line such as
"Calculate the area:" before the result, so these are corrected. Questions with nothing to calculate
("What is inertia?") are now told to explain with an everyday example and never to invent a formula:
told to "write the formula" for every question, the model had answered that one with I = mv, which is
momentum. The check above does not include such a question, so it was confirmed on the website.

**Speed on the website** (same laptop). The model reads the prompt at about 0.04 s per token, then
writes about 5–6 tokens a second. Answers are **streamed**: the website shows the text as it is
written, then replaces it with the finished, checked answer.

| Request | First words appear | Finished |
|---|---|---|
| Chat question without numbers ("What is inertia?") | about 7–10 s | about 20–30 s |
| Chat question with numbers (uses the calculator text) | about 18 s | about 25–40 s |
| 5-question practice paper (the default) | about 45 s | about 2–2½ min |

To keep this fast, questions with no digits and no calculation words skip the calculator
instructions (about 200 tokens, 8–10 s of reading), and generation stops as soon as the model starts
repeating itself (in testing, a paper's last answer once repeated one phrase until the length
limit). Papers of up to about 8 questions get a complete answer key; the page offers 1–10.

## 2. What you need

- **Computer:** Windows 10/11, macOS or Linux, 64-bit, at least 8 GB RAM, 12 GB or more recommended
  (the built-in AI model uses about 5–6 GB while the backend runs).
- **Disk space:** about 6 GB free (Python packages ~260 MB, Node packages ~400 MB, search model
  ~90 MB, built-in AI model ~4.9 GB).
- **Internet:** needed only for installing and the one-time model download.
- **Python 3.12** (64-bit). This is the version the backend was tested with (3.12.9).
- **Node.js 24 LTS**. npm comes with it. The frontend has been tested on Node 24.22.3 (`npm ci`,
  `npm start` and `npm run build` all work). The build tool (`react-scripts` 5) dates from 2022, so prefer
  24 over the newest Node release. Node 20 and older are out of support.
- **Git** (optional): only if you download the project from GitHub instead of a zip.

## 3. Get the project onto the new machine

**Option A — as a zip file.** On https://github.com/mhd-bilal77/CHATBOT_FYP click **Code**, then
**Download ZIP** (or use a zip you were given). Extract it, then move the project folder to a short
path such as `C:\Projects\CHATBOT_FYP`. A short path keeps commands easy to type and avoids Windows'
260-character path limit, which deeply nested folders like `Downloads\CHATBOT_FYP\CHATBOT_FYP` can hit.

**Option B — with Git:**

```
git clone https://github.com/mhd-bilal77/CHATBOT_FYP.git C:\Projects\CHATBOT_FYP
```

The project folder should look like this (the files marked "created" appear during setup):

```
CHATBOT_FYP/
  SETUP.md                  this guide
  setup.bat                 Windows: one-time setup (sections 6 and 8, automated)
  start.bat                 Windows: starts the backend and the website
  make-admin.bat            Windows: makes an account an admin
  backend/                  Django API server
    manage.py
    requirements.txt        Python packages
    .env                    optional settings (you create it, section 7)
    db.sqlite3              database (users, notes, papers); created
    media/                  uploaded PDF files; created
    backend/settings.py     Django settings
    core/                   app code (models, views, built-in AI and knowledge-base services)
    llm_model/              built-in AI model and search model (created by download_llm)
  Past_Papers/              React website
    package.json            JavaScript packages
    package-lock.json
    public/
    src/                    pages, components, API client
```

All commands below are run from inside this project folder unless stated otherwise.

## 4. Install the prerequisites

### Windows

**Fastest way** — in PowerShell (Windows 10/11 include `winget`), run these two commands and click
**Yes** if Windows asks for administrator permission:

```
winget install --id Python.Python.3.12 --exact
winget install --id OpenJS.NodeJS.24 --exact
```

Then skip to step 3 below. **Or install by hand:**

1. Download **Python 3.12** from https://www.python.org/downloads/ (scroll to "Looking for a specific
   release?"). In the installer, tick **"Add python.exe to PATH"**, then click Install.
2. Download **Node.js 24 LTS** from https://nodejs.org/en/download (pick version 24, Windows Installer
   .msi) and install it with the default options.
3. Optional but recommended — allow long file paths. Open PowerShell **as Administrator** and run:

```
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
  -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force
```

4. Close and reopen PowerShell, then check the versions:

```
py -3.12 --version
node --version
npm --version
```

You should see `Python 3.12.x`, `v24.x.x` and an npm version number.

### macOS

Install Homebrew from https://brew.sh/, then:

```
brew install python@3.12 node@24
python3.12 --version
node --version
```

### Linux (Ubuntu/Debian)

```
sudo apt update
sudo apt install python3.12 python3.12-venv
curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
sudo apt install nodejs
```

If `python3.12` is not available on your Ubuntu version, install it from the deadsnakes PPA
(`sudo add-apt-repository ppa:deadsnakes/ppa`) or with `pyenv`.

## 5. Remove folders that belong to another computer

A copy of the project may include `backend/venv` (Python packages) and `Past_Papers/node_modules`
(JavaScript packages). These are built for the computer they were made on and **do not work** when
copied. The included `venv`, for example, points to `C:\Users\DELL\...\Python312`, which does not exist
on any other PC. Delete them; the next steps recreate them.

Windows (PowerShell):

```
Remove-Item -Recurse -Force backend\venv
Remove-Item -Recurse -Force Past_Papers\node_modules
```

macOS / Linux:

```
rm -rf backend/venv Past_Papers/node_modules
```

If a folder does not exist, that's fine; just carry on.

## 6. Set up the backend

### Windows (PowerShell)

```
cd backend
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py download_llm
python manage.py load_samples
```

If PowerShell says running scripts is disabled when you activate the venv, run this once and try again:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

In Command Prompt (cmd) instead of PowerShell, activate with `venv\Scripts\activate.bat`.

### macOS / Linux

```
cd backend
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py download_llm
python manage.py load_samples
```

### What these steps do

- `venv` creates a private Python environment for this project, so its packages don't clash with others.
- **Activate** switches the terminal to that environment. The prompt then starts with `(venv)`. You
  must activate it in every new terminal before running backend commands.
- `pip install -r requirements.txt` installs Django, Django REST Framework, django-cors-headers,
  python-dotenv, onnxruntime, onnxruntime-genai, tokenizers, huggingface-hub, numpy, pypdf, Pillow and
  gunicorn. It takes about 1–2 minutes.
- `migrate` creates or updates the database tables in `db.sqlite3`. It is safe to run again.
- `download_llm` downloads the search model (about 90 MB) and the built-in AI model (about 4.9 GB) into
  `backend/llm_model/` and shows its progress. It can take 15–45 minutes depending on the connection.
  If it is interrupted, run it again: it continues where it stopped.
- `load_samples` adds the sample past paper that comes with the project (`backend/samples/`,
  "Physics Board 2024 (sample)", class 9) so the Past Papers page has something to try. It is safe to run
  again: a sample already in the app is skipped.
- If you copied in a `db.sqlite3` from an older version of the project (which kept document text in
  Pinecone), run `python manage.py reindex_documents` once to rebuild the local knowledge base from the
  PDFs in `media/`. Older documents are also indexed automatically the first time they are used.

### Why no PyTorch?

The original project used `sentence-transformers` (which needs PyTorch) and `PyMuPDF`. Windows 11's
**Smart App Control** blocks both of their program files ("An Application Control policy has blocked this
file"). The backend now runs the same `all-MiniLM-L6-v2` model through `onnxruntime` and reads PDFs with
`pypdf`, which work with Smart App Control on, and the install is about 1 GB smaller.

Keep `tokenizers` below version 1.0 (as `requirements.txt` does): version 1.0 changed its API.

### Optional: Django admin panel

To log in to the built-in Django admin at http://127.0.0.1:8000/admin/ (to view or edit users, notes
and papers directly), create a superuser and follow the prompts:

```
python manage.py createsuperuser
```

This is separate from the app's own Admin accounts in section 10.

## 7. Settings (backend/.env)

The backend reads its settings from the file `backend/.env` every time it starts. No API keys are
needed; this is all it has to contain:

```
SECRET_KEY=replace-with-any-long-random-string
DEBUG=True
```

| Setting | What it is |
|---|---|
| `SECRET_KEY` | Django's secret for signing logins. Any long random text works. |
| `LOCAL_LLM_MAX_TOKENS` | Optional: the longest answer the built-in model writes, in tokens (default `1400`; chat answers ask for at most 700, practice papers up to 1400). Lower it for faster, shorter answers. |

Older copies of `.env` may still contain `PINECONE_...` and `GROQ_LLM` lines. They are no longer used
and can be deleted. Restart the backend after changing `.env`; it is only read at startup.

## 8. Set up the frontend

Open a terminal in the project folder:

```
cd Past_Papers
npm ci
```

`npm ci` installs exactly the package versions listed in `package-lock.json` (about 1,350 packages,
1–3 minutes). If it fails, delete `node_modules` and run `npm install` instead.

Expect many `npm warn deprecated ...` lines and a note about `core-js` install scripts. These are normal
for this project's 2022-era tools and do not stop anything; only an `npm error` means it failed.

The website sends its requests to `http://127.0.0.1:8000/api` by default, so no settings are needed.
To use a different backend address, create a file named `.env` directly inside `Past_Papers` (not inside
`src`) containing, for example:

```
REACT_APP_API_URL=http://127.0.0.1:8001/api
```

Restart `npm start` after creating or changing it.

## 9. Run the project (every time)

You need **two terminals open at the same time**, one for each part. Start the backend first.

**Terminal 1 — backend (Windows):**

```
cd C:\Projects\CHATBOT_FYP\backend
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

On macOS / Linux use `source venv/bin/activate` instead of the second line.

Wait for `Starting development server at http://127.0.0.1:8000/`. The backend then loads the built-in
AI model and the search model in the background (about 10–30 seconds) and logs "Built-in AI model
ready" and "Search model ready". Questions asked before that just wait for it.

**Terminal 2 — frontend:**

```
cd C:\Projects\CHATBOT_FYP\Past_Papers
npm start
```

The browser opens http://localhost:3000 automatically after a short build. If not, open it yourself.

The frontend terminal shows **"Compiled with warnings"** with a `react-hooks/exhaustive-deps` note
about `ChatbotPage.js`, plus a `DeprecationWarning: fs.F_OK` and a "Browserslist ... is old" message.
All of these are harmless; the app still runs. Only "Failed to compile" is a real error.

**Stopping:** press `Ctrl + C` in each terminal.

**Ports:** the backend only accepts requests from the website on port **3000 or 3001**. If port 3000 is
busy, `npm start` asks to use another port; answer `Y` and it uses 3001. Any other port will cause
"Failed to fetch"/CORS errors (see section 13).

## 10. First use

1. Open http://localhost:3000. You land on the **Sign up** page.
2. **Create an Admin account.** The sign-up page only creates students, so an admin is made in two
   steps: sign up with the admin's email, name, password (at least 6 characters) and any class; then,
   in the backend folder with the venv active, run `python manage.py make_admin teacher@example.com`.
   Log in with that email. You'll see the **Admin Dashboard**. Only admins can open it, and only a
   logged-in admin can upload, edit or delete notes and past papers. Accounts that already had the
   Admin role stay admins.
3. **Upload content as Admin:**
   - **Manage Notes:** add a title, subject, class (9th or 10th) and a **PDF** file.
   - **Manage Past Papers:** add a title, year, exam type, subject, class and a **PDF** file.
   Each upload reads the PDF's text into the built-in knowledge base (a few seconds for a short PDF).
   PDFs must contain real text; for scanned images of pages the dashboard says no text could be read.
4. **Create a Student account:** log out, sign up again with another email and choose a class. Log in
   to see the **Student Dashboard**.
5. **Chatbot:** ask questions in general mode, or select uploaded notes in the side panel so the bot
   answers only from those notes.
6. **Past Papers:** pick a subject and a paper, choose difficulty and number of questions, and generate
   a new practice paper based on it.
7. **Videos:** the video links on this page are placeholder examples in the code, not real videos.

The supported subjects are Physics, Chemistry, Biology, Maths, Computer, English, Urdu, Islamiat and
Pakistan Studies, and the classes are 9th and 10th.

## 11. Moving your data to another machine

Everything the app stores lives in two places:

| Data | Where | How to move it |
|---|---|---|
| Users, note/paper records, searchable text of the PDFs | `backend/db.sqlite3` | Copy the file |
| Uploaded PDF files | `backend/media/` | Copy the folder |

Copy `db.sqlite3` and `media/` together; one without the other gives missing files or missing records.
To start with an empty app instead, delete `db.sqlite3` and the contents of `media/`, then run
`python manage.py migrate` again (and `python manage.py load_samples` for the sample past paper).

## 12. Sharing the project with someone else

- Before zipping, **leave out** `backend/venv`, `Past_Papers/node_modules` and any `__pycache__`
  folders. They don't work on other computers and make the zip hundreds of MB larger. The receiver
  recreates them in sections 6 and 8.
- Also leave out `backend/llm_model` (5 GB) unless the receiver has a slow connection or no internet;
  it works on any computer, so including it saves them the `download_llm` step.
- `backend/.env` holds only `SECRET_KEY` and `DEBUG`; the receiver can use their own (section 7).
- Include `db.sqlite3` and `media/` if they should get your users and uploaded documents.
- Send this guide (SETUP.md or SETUP.pdf) along with it.

## 13. Troubleshooting

| Problem | Cause and fix |
|---|---|
| `py` or `python` is not recognized | Python is not installed or not on PATH. Reinstall and tick "Add python.exe to PATH". |
| `No matching distribution found for ...` | Usually a brief network drop; run the `pip install` again. If it persists, check you are using Python 3.12. |
| `An Application Control policy has blocked this file` | Windows Smart App Control blocked a package. Make sure `requirements.txt` is the current one (no `torch`, `sentence-transformers` or `PyMuPDF`), delete `venv` and reinstall. |
| `'Tokenizer' object has no attribute ...` | `tokenizers` 1.0 got installed. Run `pip install "tokenizers<1.0"`. |
| winget: `Installer failed with exit code: 2147942405` | Windows blocked the installer from the temp folder. Download the installer from python.org yourself and run it from your Downloads folder. |
| `pip install` fails with a path or "No such file" error on Windows | Path too long. Move the project to `C:\Projects\CHATBOT_FYP` and enable long paths (section 4). |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| `Couldn't import Django` / `No module named ...` | The venv is not activated. Activate it; the prompt should start with `(venv)`. |
| `no such table` error (e.g. `authtoken_token` at login) | Run `python manage.py migrate` in the backend folder. |
| Admin Dashboard sends you back to the login page, or "Only an admin can do this" | You're not logged in as an admin. Log in with an admin account; to make one, run `python manage.py make_admin <email>` and log in again. |
| `npm` is not recognized | Node.js is not installed, or the terminal was opened before installing it. Reopen it. |
| `npm ci` fails | Delete `node_modules` and run `npm install`. |
| "Failed to fetch" or CORS error in the browser | The backend isn't running, or the website isn't on port 3000/3001. |
| `Error: That port is already in use` (backend) | Something else uses port 8000. Run `python manage.py runserver 8001` and set `REACT_APP_API_URL=http://127.0.0.1:8001/api` (section 8). |
| Practice paper's answer key stops part-way | Long papers hit the model's length limit. Generate about 8 questions or fewer at a time. |
| Chatbot answers are slow | The built-in model runs on the CPU: words start appearing after 7–20 seconds and a whole answer takes 25–40 seconds. Close other heavy programs, or set `LOCAL_LLM_MAX_TOKENS=400` in `backend/.env` for shorter, faster answers. Only one question is answered at a time. |
| Chatbot says "The built-in AI model could not run" | The model download is missing or broken. Stop the backend, run `python manage.py download_llm`, then start it again. If it still fails, delete `backend/llm_model` and download again. |
| `download_llm` stops with a network error | Run it again; it resumes. |
| First upload or chat is very slow | The models were not downloaded beforehand and are downloading now (one time only). Wait, or run `python manage.py download_llm` first. |
| Backend log says "To support symlinks on Windows..." or "unauthenticated requests to the HF Hub" | Harmless notes from the model download. Ignore them. |
| Upload says "no text could be read from this PDF" | The PDF is scanned images. Use a PDF with selectable text. |
| Chatbot or paper generator can't find anything in an older document | Run `python manage.py reindex_documents` in the backend folder. |

## 14. Security notes

These matter if the project goes anywhere beyond your own computer:

- The app no longer uses Groq or Pinecone, and the Pinecone key that was hard-coded in the source has
  been removed from it. Older copies on GitHub still contain that key; its owner should revoke it in the
  Pinecone console.
- Uploading, editing and deleting notes and past papers need a logged-in **Admin** (logging in gives the
  browser a token, and the backend checks it on every change). Sign-up only creates students; admins
  are made with `python manage.py make_admin <email>`. Logging out ends the token.
- Reading notes and papers, the chatbot and paper generation are open without logging in, as before.
- Deleting a note or paper removes it from the app but leaves its PDF in `backend/media/`.
- `DEBUG = True` and the development server (`runserver`) are for local use only.

## Quick reference

| Item | Value |
|---|---|
| Website | http://localhost:3000 |
| Backend API | http://127.0.0.1:8000/api/ |
| Django admin | http://127.0.0.1:8000/admin/ |
| Activate venv (Windows) | `.\venv\Scripts\Activate.ps1` |
| Activate venv (macOS/Linux) | `source venv/bin/activate` |
| Windows: set up once / start / make admin | Double-click `setup.bat` / `start.bat` / `make-admin.bat` |
| Start backend | `python manage.py runserver` |
| Start frontend | `npm start` |
| Update database tables | `python manage.py migrate` |
| Make an account an app Admin | `python manage.py make_admin <email>` |
| Create Django superuser | `python manage.py createsuperuser` |
| Stop a server | `Ctrl + C` |
