# Chatbot Learning App — Client Setup & User Guide

This guide shows how to install the app on a Windows computer, start and stop it, create teacher (admin)
accounts, and use it every day. No programming knowledge is needed: copy each command exactly as shown.

## At a glance

| Item | Details |
|---|---|
| What it is | A study website for class 9 and 10 students: an AI chatbot, answers from uploaded notes, and AI practice papers made from past papers |
| Who uses it | **Admins** (teachers) upload notes and past papers. **Students** ask questions and make practice papers |
| Internet | Needed only once, during setup. After that the app works fully offline |
| Accounts or API keys | None. The AI runs on the computer itself |
| Website address | http://localhost:3000 |
| Setup time | About 1 hour, mostly waiting for a one-time 5 GB download |

## 1. What the computer needs

- Windows 10 or 11, 64-bit.
- At least **8 GB of memory (RAM)**; 12 GB or more is recommended. The AI uses about 5–6 GB while running.
- About **6 GB of free disk space**.
- An internet connection for the one-time setup.

## 2. One-time setup

Do this once per computer. All commands are typed into **Windows PowerShell**: press the Windows key,
type `PowerShell` and open it. Paste a command with a right-click, then press Enter.

### Step 1 — Install Python and Node.js

Run these two commands, one at a time. Type **Y** if asked to accept the source agreements, and click
**Yes** if Windows asks for permission:

```
winget install --id Python.Python.3.12 --exact
winget install --id OpenJS.NodeJS.24 --exact
```

Then allow PowerShell to run the setup tools (answer **Y** if asked):

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Close PowerShell and open it again** so it finds the new programs.

### Step 2 — Put the app folder in place

Copy the app folder you received (the one containing the `backend` and `Past_Papers` folders) to
`C:\Projects\CHATBOT_FYP`. Keep this short location: very long folder paths can make the setup fail.

If the copy contains the folders `backend\venv` or `Past_Papers\node_modules`, delete them. They only
work on the computer they were made on; the next steps rebuild them.

### Step 3 — Set up the backend (the app's engine)

Run these commands one at a time:

```
cd C:\Projects\CHATBOT_FYP\backend
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py download_llm
```

The last command downloads the built-in AI (about 5 GB) and shows its progress. It can take 15–45
minutes. If it stops because of a network problem, run it again: it continues where it left off. If
the `llm_model` folder came with your copy, it finishes in a few seconds.

### Step 4 — Set up the website

```
cd C:\Projects\CHATBOT_FYP\Past_Papers
npm ci
```

This takes 1–3 minutes. Many yellow `npm warn` lines are normal; only a line starting with
`npm error` means something went wrong.

Setup is complete.

## 3. Starting the app (every day)

The app has two parts that must both be running. Open **two PowerShell windows** and leave both open
while the app is in use.

**Window 1 — the engine.** Start this one first:

```
cd C:\Projects\CHATBOT_FYP\backend
.\venv\Scripts\python.exe manage.py runserver
```

Wait until it shows `Starting development server at http://127.0.0.1:8000/` and, about 20 seconds
later, `Built-in AI model ready`.

**Window 2 — the website:**

```
cd C:\Projects\CHATBOT_FYP\Past_Papers
npm start
```

The browser opens http://localhost:3000 by itself. If it doesn't, open that address yourself. The message
"Compiled with warnings" is normal; only "Failed to compile" is a real error.

**Stopping the app:** click in each window and press `Ctrl + C` (answer **Y** if asked), or simply close
both windows.

Other computers cannot open the app: it is only available on the computer it runs on.

## 4. Creating the first admin (teacher) account

For safety, the sign-up page only creates **student** accounts. A teacher becomes an admin like this:

1. With the app running, open http://localhost:3000, click **Sign Up**, and create an account with the
   teacher's name, email and a password of at least 6 characters (pick any class).
2. In a **third** PowerShell window, run the following, putting the teacher's own email in place of
   `teacher@school.com`:

```
cd C:\Projects\CHATBOT_FYP\backend
.\venv\Scripts\python.exe manage.py make_admin teacher@school.com
```

3. It replies "... is now an admin". Log in with that email: you'll see the **Admin Dashboard**.

Repeat these steps for each teacher. Each email can have only one account, so a teacher who also wants
a student account needs a second email.

## 5. Using the app as an admin

Log in with an admin account. The **Admin Dashboard** has two sections:

- **Manage Notes:** upload study notes as PDF files, choosing a title, subject and class (9th or 10th).
  Students can then ask the chatbot questions answered from these notes.
- **Manage Past Papers:** upload past exam papers as PDF files with a title, year, exam type, subject and
  class. Students use them to generate new practice papers.

Each upload is read into the app's knowledge base in a few seconds. Use the **Edit** and **Delete**
buttons in each list to correct or remove an item.

**PDFs must contain real text.** A scanned page (a photo of paper) cannot be read; the dashboard says so.
If you can select and copy words in the PDF, it will work.

Subjects: Physics, Chemistry, Biology, Maths, Computer, English, Urdu, Islamiat and Pakistan Studies.

To log out, click your name at the top right and choose **Log Out**.

## 6. Using the app as a student

1. Open http://localhost:3000, click **Sign Up**, and enter your name, class, email and password.
   Then log in. You'll see the **Student Dashboard**.
2. **Chatbot:** in **General Q&A**, ask any class 9/10 question, e.g. "What is Newton's third law?".
   In **RAG Mode**, tick one or more notes in the side panel first; the bot then answers only from
   those notes.
3. **Past Papers:** pick a subject and a past paper, choose the difficulty and number of questions, and
   click **Generate Paper**. You get a new practice paper with an answer guide at the end.

## 7. Good to know

- **Answers take time.** The AI runs on the computer's own processor. A chatbot answer takes about
  20 seconds to 1 minute. A practice paper takes about 1–2 minutes for 5 questions and about 4 minutes
  for 10. Ask one question at a time.
- **Keep the page open** until a practice paper appears. Closing or reloading the page loses it.
- **Choose 8 questions or fewer** per practice paper. Longer papers may have their answer guide cut
  short.
- **Check answer guides before using them.** The app's calculator makes the arithmetic exact, but like
  any AI it can occasionally set up a question wrongly.
- The video links on the Videos page are examples only.

## 8. Backing up your data

Everything the app stores is in two places inside `C:\Projects\CHATBOT_FYP\backend`:

| What | Where |
|---|---|
| Accounts, note and paper lists, the knowledge base | the file `db.sqlite3` |
| Uploaded PDF files | the folder `media` |

To back up, **stop the app first**, then copy both to a USB drive or another folder. To restore, stop
the app and copy them back. Always keep the two together.

## 9. Solving common problems

| What you see | What to do |
|---|---|
| The website says "Failed to fetch", or nothing happens when you log in | Window 1 (the engine) isn't running. Start it as in section 3. |
| http://localhost:3000 doesn't open | Window 2 (the website) isn't running. Start it as in section 3. |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer Y, and try again. |
| `py` or `npm` is not recognized | Close and reopen PowerShell. If it persists, repeat Step 1 of the setup. |
| `That port is already in use` | The app is already running in another window. Use that one, or close it and start again. |
| The Admin Dashboard sends you back to the login page, or "Only an admin can do this" | You're not logged in as an admin. Make the account an admin (section 4) and log in again. |
| "No text could be read from this PDF" | The PDF is a scan. Use a PDF whose text can be selected. |
| The chatbot says "The built-in AI model could not run" | Stop the app, run the `download_llm` command from Step 3 again, then start the app. |
| `no such table` | Run `.\venv\Scripts\python.exe manage.py migrate` inside the `backend` folder. |
| A practice paper's answer guide stops part-way | Generate 8 questions or fewer. |
| Answers are very slow | Close other heavy programs. Only one question is answered at a time. |

A full technical guide for developers is in `SETUP.pdf` in the same folder.

## Quick reference

| Task | Command (in PowerShell) |
|---|---|
| Go to the engine folder | `cd C:\Projects\CHATBOT_FYP\backend` |
| Start the engine | `.\venv\Scripts\python.exe manage.py runserver` |
| Go to the website folder | `cd C:\Projects\CHATBOT_FYP\Past_Papers` |
| Start the website | `npm start` |
| Make an account an admin | `.\venv\Scripts\python.exe manage.py make_admin <email>` (in the engine folder) |
| Stop either part | `Ctrl + C` in its window |
| Open the app | http://localhost:3000 |
