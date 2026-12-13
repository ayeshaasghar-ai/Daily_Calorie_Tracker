# AI Resume Assistant 📄

A simple, clean resume helper for students and job seekers. Upload your resume as a PDF (or paste the text) and the app reviews it, compares it with a job description, rewrites weak bullet points, and drafts a cover letter. Results are written in plain English and kept short, so they are easy to act on.

**Live app:** https://airesumeassistant-ai.streamlit.app/

**Level:** Beginner to intermediate · **Status:** Working MVP for personal and small-scale use (see [Project Level](#project-level))

> **Note: if the app is asleep.** This app is hosted on the free tier of Streamlit Community Cloud, which puts apps to sleep after a period of inactivity. If you see a message such as "This app has gone to sleep due to inactivity", simply click **"Yes, get this app back up!"** and wait about a minute while it restarts. Nothing is wrong with the app. Waking the app starts a fresh session, so any results on screen are cleared. Download results you want to keep (see [Data Storage and Privacy](#data-storage-and-privacy-important)).

## Table of Contents

- [Features](#features)
- [How to Use the App](#how-to-use-the-app)
- [How the Results Are Generated](#how-the-results-are-generated)
- [Quality Rules](#quality-rules)
- [Data Storage and Privacy (Important)](#data-storage-and-privacy-important)
- [AI Features (Groq)](#ai-features-groq)
- [Tech Stack and Project Structure](#tech-stack-and-project-structure)
- [Run Locally](#run-locally)
- [Deploy on Streamlit Community Cloud](#deploy-on-streamlit-community-cloud)
- [Configuration](#configuration)
- [Project Level](#project-level)
- [Known Limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Disclaimer](#disclaimer)

## Features

| Area | What it does |
|------|--------------|
| **Resume input** | Upload a PDF or paste the text in the sidebar. Status cards show whether the resume is ready and its word count, and a preview lets you check the extracted text. |
| **Resume Analysis** | Score out of 100, what is good, what to improve, keywords to add, formatting and ATS notes, and the top 5 fixes. An optional target role makes the review more specific. |
| **Job Match** | Match percentage against a pasted job description, the skills you already have and the ones you are missing, why each gap matters, and suggested edits. |
| **Bullet Improver** | Rewrites each bullet point with a strong action verb. Shows the original, the improved version, and why it is better. Missing numbers become placeholders such as [X%]. |
| **Cover Letter** | A 200 to 250 word letter in 3 or 4 short paragraphs. Choose the tone (Formal, Professional, Friendly, Bold) and optionally add a job description. |
| **Results** | Clear section headings, results stay on screen while you use the app, and every result can be downloaded as a Markdown file. |
| **AI models** | Four Groq-hosted models to choose from under Settings (default: GPT-OSS 120B). |
| **Design** | Styled header with the tagline "Make your resume match the opportunity", a sidebar for the resume, and simple tabs for each tool. |

## How to Use the App

1. Open the app: https://airesumeassistant-ai.streamlit.app/
2. In the sidebar, **upload your resume as a PDF** or **paste the text**. The *Resume status* card changes to **Ready** and shows the word count. Open *Preview extracted resume text* to check that the PDF was read correctly.
3. Go to the **📊 Resume Analysis** tab, optionally enter a target role (for example, Machine Learning Engineer), and press **Analyze resume**.
4. Go to the **🎯 Job Match** tab, paste a job description, and press **Check match**.
5. Go to the **✍️ Bullet Improver** tab, enter one bullet point per line, and press **Improve bullets**.
6. Go to the **💌 Cover Letter** tab, enter the company and role, pick a tone, optionally paste the job description, and press **Generate cover letter**.
7. Use **Download as Markdown** under any result to save it.
8. To change the AI model, open **Settings** in the sidebar and pick another one.
9. Always read the AI suggestions before using them in a real application.

## How the Results Are Generated

**Step 1: Read the resume.** A PDF is converted to text with pypdf. Pasted text is used as it is. If a PDF has no readable text (for example, a scan), the app tells you to paste the text instead.

**Step 2: Build the request.** Each tool sends the resume (and the job description, where needed) to the AI together with fixed instructions: the section structure to follow, a target length, and plain-language rules.

**Step 3: Call the model.** The request goes to the selected Groq model. Analysis and Job Match use a lower creativity setting (temperature 0.4), Bullet Improver uses 0.6, and Cover Letter uses 0.7.

**Step 4: Show the result.** The answer is shown under clear section headings and kept in the session so it does not disappear when you click something else.

What each tool returns:

| Tool | Sections in the result | Approximate length |
|------|------------------------|--------------------|
| Resume Analysis | Score, What's good, What to improve, Keywords to add, Formatting and ATS, Top 5 fixes | 250 to 300 words |
| Job Match | Match, Skills you already have, Skills you are missing, Gaps explained, Suggested edits | 230 to 280 words |
| Bullet Improver | One block per bullet: Original, Improved, Why it is better | Improved bullet under 30 words |
| Cover Letter | The letter only, in 3 or 4 short paragraphs | 200 to 250 words |

## Quality Rules

- **No invented facts.** The AI is told never to invent experience, employers, tools, or numbers that are not in your resume.
- **Placeholders for missing numbers.** If a bullet has no metric, the rewrite uses a placeholder such as [X%]. Replace it with your real figure before using the bullet.
- **Resume facts only.** The cover letter is built only from what is in your resume.
- **Plain language.** Answers use simple English, no jargon, no emojis, and no long introductions or closing remarks.
- **Review reminder.** Every result carries the note: "AI-generated suggestions. Please review before using them in your application."

## Data Storage and Privacy (Important)

This app does not use a database and does not save your resume or results to files. Everything is kept in memory for the current session only.

| Situation | Is data kept? |
|-----------|---------------|
| Using the app and switching between tabs | Yes, results stay on screen for the session |
| Refreshing or closing the browser tab | No, the session is cleared |
| Streamlit Community Cloud restarts, redeploys, or wakes the app after inactivity | No |
| Pressing **Download as Markdown** | Yes, the file is saved on your device |

**Recommended habit:** download any result you want to keep before leaving the page.

**Privacy notes:**

- Your resume text and job description are sent to the Groq API to generate the results. Consider removing sensitive details (ID numbers, home address) before uploading.
- If the app is public, anyone with the link can use it, and their requests use the app owner's Groq quota. To limit access, set the app to private in Streamlit Cloud (⋮ → Settings → Sharing) and invite only the people you choose.

## AI Features (Groq)

All four tools use AI, so an API key is required. The app uses models hosted on Groq. Pick one under **Settings** in the sidebar:

| Model | Best for |
|-------|----------|
| `openai/gpt-oss-120b` (default) | Best quality |
| `openai/gpt-oss-20b` | Balanced speed and quality |
| `llama-3.3-70b-versatile` | Versatile general use |
| `llama-3.1-8b-instant` | Fastest answers |

How the API key is found, in this order:

1. Streamlit Secrets (`GROQ_API_KEY`)
2. An environment variable named `GROQ_API_KEY`
3. A **Groq API key** field in the sidebar, shown only when neither of the above is set

When the owner's key is stored in Streamlit Secrets, visitors never need their own key and the key field is hidden.

This app has no built-in usage limits. Groq's free tier has its own rate limits. If one is reached, the app shows a friendly error message and you can try again later.

## Tech Stack and Project Structure

- Python 3
- [Streamlit](https://streamlit.io/) for the interface
- [Groq](https://console.groq.com/) (Python SDK) for AI features
- [pypdf](https://pypi.org/project/pypdf/) for reading PDF resumes

```
ai-resume-assistant/
├── app.py             # the whole application
├── requirements.txt   # dependencies
├── README.md          # this file
└── .streamlit/        # local only: secrets.toml (do not commit)
```

## Run Locally

1. Install Python 3.9 or newer.
2. Download or clone the repository, then open a terminal in the project folder.
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Create the file `.streamlit/secrets.toml` and add your key:
   ```
   GROQ_API_KEY = "gsk_your_key_here"
   ```
5. Start the app:
   ```
   streamlit run app.py
   ```
6. Open the address shown in the terminal (usually http://localhost:8501).

Recommended `.gitignore` so your key never reaches GitHub:

```
.streamlit/secrets.toml
__pycache__/
.env
venv/
```

## Deploy on Streamlit Community Cloud

1. **Get a Groq API key:** sign up at https://console.groq.com, open **API Keys**, and create a key.
2. **Upload to GitHub:** create a repository (for example, `ai-resume-assistant`) and upload `app.py`, `requirements.txt`, and `README.md`.
3. **Create the app:** go to https://share.streamlit.io, sign in with GitHub, choose **Create app**, then select the repository, branch `main`, and main file `app.py`.
4. **Add the secret:** under **Advanced settings → Secrets**, paste:
   ```
   GROQ_API_KEY = "gsk_your_key_here"
   ```
5. **Deploy.** To change the key later: ⋮ → **Settings → Secrets**.

Never put the API key inside `app.py` or commit it to GitHub. If a key is ever exposed, delete it in the Groq console and create a new one.

## Configuration

| Setting | Where | Purpose |
|---------|-------|---------|
| `GROQ_API_KEY` | Streamlit Secrets (or environment variable) | Enables all AI features |
| `MODELS` | Top of `app.py` | Models shown in the Settings dropdown. The first one is the default. Change it if Groq retires a model |
| `SYSTEM_PROMPT` | Top of `app.py` | General rules for the AI: plain language, no invented facts, heading style |
| Word limits and sections | Inside each tab's prompt in `app.py` | Controls how long each result is and which sections it has (for example, "Aim for 250 to 300 words") |
| Temperature | Each tool's `run_task` call in `app.py` | How creative the answer is (lower is more consistent) |
| `max_tokens` | `ask_groq` function in `app.py` | Upper limit on the length of an answer |

## Project Level

| | |
|---|---|
| **Difficulty** | Beginner to intermediate. The whole app is a single readable Python file (`app.py`, about 400 lines) with no database and no extra framework beyond Streamlit. |
| **Maturity** | Working MVP (minimum viable product). Suitable for personal use, learning, demos, and a small group of users. It is not yet a production-grade system. |

**Concepts it demonstrates**

- Building an interactive UI with Streamlit (sidebar, tabs, session state, custom styling)
- Extracting text from PDF files
- Writing prompts that give structured, short, plain-language answers
- Calling an external AI API (Groq) with error handling
- Keeping secrets out of code, and deploying from GitHub to Streamlit Community Cloud

**What would make it production-grade**

- User accounts and saved history (see [Data Storage and Privacy](#data-storage-and-privacy-important))
- Support for scanned PDFs (OCR) and Word files
- Export of results as PDF or Word
- Automated tests and checks on the quality of AI answers
- Usage limits per user to protect the shared API key

## Known Limitations

- No database or user accounts, so nothing is saved between sessions.
- Works best with text-based PDFs (for example, exported from Word or Google Docs). Scanned, image-only PDFs cannot be read; paste the text instead.
- PDFs with columns, tables, or unusual layouts may be read in the wrong order.
- The score and match percentage are AI estimates. They are not the numbers a real hiring system would produce.
- AI answers can differ slightly each time and must be reviewed by you.
- Very long resumes or job descriptions may exceed what a model can handle.
- No built-in usage limits. The shared API key is only protected by Groq's own rate limits.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "An API key is required" message | Add `GROQ_API_KEY` in Streamlit Secrets, then save and wait for the app to restart. Or paste a key in the sidebar field |
| "We couldn't complete the request" | Open **Error details** under the message. Check that the key is valid, that the selected model is still available on Groq, and that you have not hit the free rate limit |
| "No readable text found in this PDF" | The PDF is probably a scan. Paste your resume text in the sidebar instead |
| "This PDF could not be read" | Try another file, or paste the text |
| Results are too long or too short | Change the word limits inside the tab prompts in `app.py` |
| My results disappeared | The page was refreshed or the app restarted. Download results you want to keep |
| `ModuleNotFoundError` or deployment fails | Confirm `app.py` and `requirements.txt` are at the root of the repository |
| App is asleep | Free apps sleep after inactivity. Press the wake-up button and wait a moment |

## Disclaimer

This app provides general resume and career guidance generated by AI. It does not guarantee interviews, job offers, or any hiring outcome. Always check the suggestions for accuracy and make sure everything in your final resume and cover letter is true. Consider removing sensitive personal details before uploading your resume.
