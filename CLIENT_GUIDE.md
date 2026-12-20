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

Do this once per computer.

### Step 1 — Install Python and Node.js

Open **Windows PowerShell** (press the Windows key, type `PowerShell` and open it), then run these two
commands one at a time. Paste a command with a right-click, then press Enter. Type **Y** if asked to
accept the source agreements, and click **Yes** if Windows asks for permission:

```
winget install --id Python.Python.3.12 --exact
winget install --id OpenJS.NodeJS.24 --exact
```

**Restart the computer** afterwards (or at least sign out and in again) so Windows finds the new
programs.

### Step 2 — Get the app folder

Download the project from GitHub (green **Code** button, then **Download ZIP**) or use the folder you
received. Unzip it and move the folder that contains `setup.bat`, `backend` and `Past_Papers` to
`C:\Projects\CHATBOT_FYP`. Keep this short location: very long folder paths can make the setup fail.

### Step 3 — Run the setup

Open the folder and double-click `setup.bat`. If Windows shows "Windows protected your PC", click
**More info**, then **Run anyway**.

A black window shows each step: it installs the app's packages, creates its database and downloads the
built-in AI (about 5 GB, 15–45 minutes). It ends with **Setup complete**. If it stops with an error
(for example, the internet dropped), just double-click `setup.bat` again: it continues where it
stopped.

Setup is complete. The app starts with one sample past paper, **Physics Board 2024 (sample)**, so you
can try practice-paper generation straight away.

## 3. Starting the app (every day)

Double-click `start.bat`. Two windows open, **the engine** and **the website**. Keep both open while
the app is in use. After about a minute the browser opens http://localhost:3000 by itself; if it
doesn't, open that address yourself. The AI needs about 20 more seconds to load before its first
answer.

The website window says "Compiled with warnings": that's normal. Only "Failed to compile" is a real
error.

**Stopping the app:** close those two windows.

Other computers cannot open the app: it is only available on the computer it runs on.

## 4. Creating the first admin (teacher) account

For safety, the sign-up page only creates **student** accounts. A teacher becomes an admin like this:

1. With the app running, open http://localhost:3000, click **Sign Up**, and create an account with the
   teacher's name, email and a password of at least 6 characters (pick any class).
2. Double-click `make-admin.bat`, type that email and press Enter.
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

- **Answers appear as they are written.** The AI runs on the computer's own processor. A chatbot answer
  starts appearing after about 10–20 seconds and is finished in about half a minute. A practice paper
  starts appearing after about 45 seconds and takes about 2–2½ minutes for 5 questions (the default).
  Ask one question at a time.
- **Keep the page open** until a practice paper is finished. Closing or reloading the page loses it.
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
| The website says "Failed to fetch", or nothing happens when you log in | The engine window isn't running. Close any app windows and double-click `start.bat` again. |
| http://localhost:3000 doesn't open | The website window isn't running, or is still starting. Wait a minute, or run `start.bat` again. |
| `setup.bat` says Python 3.12 or Node.js is not installed | Repeat Step 1 of the setup, restart the computer, then run `setup.bat` again. |
| "Windows protected your PC" when opening a `.bat` file | Click **More info**, then **Run anyway**. |
| `That port is already in use` | The app is already running in other windows. Use those, or close them and run `start.bat` again. |
| The Admin Dashboard sends you back to the login page, or "Only an admin can do this" | You're not logged in as an admin. Make the account an admin (section 4) and log in again. |
| "No text could be read from this PDF" | The PDF is a scan. Use a PDF whose text can be selected. |
| The chatbot says "The built-in AI model could not run" | Close the app windows, run `setup.bat` again (it repairs the AI download), then `start.bat`. |
| `no such table` | Run `setup.bat` again. |
| A practice paper's answer guide stops part-way | Generate 8 questions or fewer. |
| Answers are very slow | Close other heavy programs. Only one question is answered at a time. |

A full technical guide for developers is in `SETUP.pdf` in the same folder.

## Quick reference

| Task | What to do (in `C:\Projects\CHATBOT_FYP`) |
|---|---|
| Set up, once (or repair) | Double-click `setup.bat` |
| Start the app | Double-click `start.bat` |
| Stop the app | Close the engine and website windows |
| Make an account an admin | Double-click `make-admin.bat` and type the email |
| Open the app | http://localhost:3000 |
| Back up | Stop the app, copy `backend\db.sqlite3` and `backend\media` |
