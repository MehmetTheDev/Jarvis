# JARVIS User Guide

[Türkçe](KULLANIM_KILAVUZU.md) · **English** · [Back to home](../README.en.md)

This guide walks through everything a first-time user needs. In a hurry? [2. Installation](#2-installation) and [3. First launch](#3-first-launch-choosing-an-ai) are enough; come back for the rest when you need it.

> Jarvis speaks Turkish by default. Switch both the interface and Jarvis's speech to English in **Settings → General → Language**.

## Contents

1. [Requirements](#1-requirements)
2. [Installation](#2-installation)
3. [First launch: choosing an AI](#3-first-launch-choosing-an-ai)
4. [Interface tour](#4-interface-tour)
5. [Voice](#5-voice)
6. [Using it from your phone](#6-using-it-from-your-phone)
7. [What it can do: example commands](#7-what-it-can-do-example-commands)
8. [Mail setup](#8-mail-setup)
9. [Google Calendar setup](#9-google-calendar-setup)
10. [Settings](#10-settings)
11. [Approvals, privacy and your data](#11-approvals-privacy-and-your-data)
12. [Command line](#12-command-line)
13. [Troubleshooting](#13-troubleshooting)
14. [For developers](#14-for-developers)

---

## 1. Requirements

| | Minimum | Recommended |
|---|---|---|
| OS | Windows 10, macOS 12, a recent Linux | Windows 11 |
| Python | 3.10 | 3.12 or 3.13 |
| Memory | 4 GB | 8 GB |
| Internet | Needed for Gemini/Groq/paid models and voice services | |
| Browser | Chrome, Edge or Safari (for the microphone) | Chrome / Edge |

> **Local models** (Ollama, LM Studio) depend heavily on your hardware. Without a graphics card, large models are very slow; the free **Gemini** tier will feel much better on such machines.

---

## 2. Installation

### 2.1. Install Python

1. Download the latest Python from [python.org/downloads](https://www.python.org/downloads/).
2. **Windows:** on the first installer screen tick **"Add python.exe to PATH"**, then click **Install Now**.
3. Check with `python --version` (`python3 --version` on macOS/Linux). You should see 3.10 or newer.

### 2.2. Download Jarvis

- **Easy way:** on the GitHub page click the green **Code** button → **Download ZIP**, then extract it somewhere easy to find.
- **With git:** `git clone https://github.com/MehmetTheDev/Jarvis.git`

### 2.3. Install and start

**Windows**

1. Double-click **`install.bat`** in the extracted folder.
2. The window installs the packages (1–3 minutes) and puts a **Jarvis** shortcut on your desktop.
3. Double-click the **Jarvis** shortcut. That's how you'll open it from now on.

> If Windows shows "Windows protected your PC", click **More info → Run anyway**. This appears for any downloaded `.bat` file.

**macOS / Linux**

```bash
cd Jarvis
bash install.sh     # once
bash start.sh       # every time
```

**Manual (any OS)**

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt -r requirements-extra.txt
python -m jarvis
```

`requirements-extra.txt` is optional. It adds keyboard/mouse control, fast screenshots and exe/dll analysis.

### 2.4. Updating

Copy the new version over the old folder and run `install.bat` / `bash install.sh` once more, or just `git pull`. Your settings, keys and history live in `~/.jarvis`, so they survive updates.

---

## 3. First launch: choosing an AI

The arc reactor boots up and you land on **"Choose an AI"**:

![Choose an AI](screenshots/ilk-acilis.jpg)

### Free

| Provider | How to get a key |
|---|---|
| **Google Gemini** *(recommended)* | Sign in at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → **Create API key**. Fast, smart and understands images, so it's the best choice for "look at my screen". |
| **Groq** | [console.groq.com/keys](https://console.groq.com/keys) → **Create API Key**. Very fast, but the free tier has low per-minute limits. |

### Paid

| Provider | Where |
|---|---|
| **OpenAI (ChatGPT)** | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| **Anthropic Claude** | [console.anthropic.com](https://console.anthropic.com/settings/keys) |
| **xAI Grok** | [console.x.ai](https://console.x.ai) |
| **RouteLLM (Abacus.AI)** | [abacus.ai](https://abacus.ai/app/route-llm-apis) |

> A ChatGPT Plus or Claude Pro subscription is **not** an API key. API usage is billed separately, pay as you go.

### Local (offline)

| App | Preparation |
|---|---|
| **Ollama** | Install from [ollama.com](https://ollama.com/download), pull a model (`ollama pull qwen3:4b`) and keep Ollama running. |
| **LM Studio** | Install from [lmstudio.ai](https://lmstudio.ai), download a model, then **Developer → Start Server**. |

The server address is filled in for you (`http://localhost:11434/v1` and `http://localhost:1234/v1`).

### Connecting

1. Click a provider.
2. Use **Get a key here ↗**, paste the key.
3. Click **Connect**. Jarvis tests the key, lists the working models and picks a good one.

Errors are explained ("Invalid key", "Server unreachable", …). **Skip for now** lets you connect later from the model button in the top-left corner.

---

## 4. Interface tour

### Workshop view

In a window of at least 1080×600 pixels Jarvis opens in the workshop view. The cube icon at the top right switches between the workshop and the classic view; so does **Settings → General → View**.

- **Wake up:** type or say "Jarvis, wake up". The panels slide in and the system status is read out.
- **Enlarge:** double-click a panel header or press ⤢. Esc closes it.
- **Second monitor:** ⧉ opens the panel in its own window. Direct addresses: `/?panel=systems`, `missions`, `intel`, `holo`.
- **Missions:** type a job into the box or say "do … in the background". Two missions run at once, others wait. Sending mail, deleting files and running commands still ask for approval; without an answer in three minutes that step is skipped.
- **Protocols:** workshop, focus and night are built in. Add one with "Create a cinema protocol: …", remove it with "Delete the cinema protocol".
- **Hologram:** drag to turn, scroll to zoom. Drop an `.stl` or `.obj` file onto the window (up to 60 MB). The filament estimate assumes PLA and roughly 20% infill; your slicer gives the exact figure.
- **Robot arm:** move the mouse and the tip follows. J1 base, J2 shoulder, J3 elbow, J4 wrist, GRP gripper, all 0–180 degrees. Servo direction and zero point may differ on your arm; test slowly and without load first.
- **Markets:** data comes from Yahoo Finance and may be delayed. It is not investment advice.
- **Sentinel:** Jarvis speaks up when the battery drops to 20%, the disk passes 94% or memory stays above 93%. Turn it off in **Settings → General**.

### Classic view

![Main screen](screenshots/ana-ekran.jpg)

### Top bar

| Item | Purpose |
|---|---|
| **Model button** (top left) | Shows the current AI and model. Click to switch provider, change model or update the key. The dot shows the tier: green free, amber paid, blue local. |
| **Green dot** | The interface is connected. It turns red if the link drops and reconnects by itself. |
| 📱 **Phone** | Opens the QR code to connect your phone; shows a count when phones are connected. |
| 🖥️ **Shortcut** | Creates a desktop shortcut. |
| ▯ **Panel** | Opens chat history and the "Today" panel. |
| ⚙️ **Settings** | See [10. Settings](#10-settings). |

### The arc reactor

| Look | Meaning |
|---|---|
| Blue, slowly turning | Ready |
| Green, segments flicker with your voice | Listening |
| Amber, folded inward, spinning fast | Thinking or working |
| Pulsing with the audio | Speaking |
| Briefly red | Something went wrong; the reason is shown below |

Below the orb you'll see the status, Jarvis's reply streaming in live, and chips for the tools it's using.

### HUD panels

On wide screens two panels flank the orb:

- **Left:** clock and date, next reminder, today's lessons (if you saved a timetable) and today's tasks. Click a task's box to tick it off.
- **Right:** system status (AI, voice engine, link, connected devices), a voice meter and the recent conversation. Click the conversation to open the full history.

### Bottom bar

| Button | Action |
|---|---|
| 🔊 | Toggle spoken replies |
| 🖼️ | Attach images (homework photo, screenshot, chart…), up to 4 |
| Text box | Type and press Enter |
| 👁️ | **Look at my screen.** If you typed a question, it's sent along. |
| ➤ | Send |
| 🎙️ | Talk; your sentence is sent automatically when you stop |
| ■ | Appears while Jarvis thinks or speaks; stops it |

### Side panel

- **Chat:** full history, with **Clear chat** at the bottom. Clearing removes the conversation, not the facts Jarvis remembers about you.
- **Today:** lessons, all reminders (cancel with the bin) and your to-do list (add tasks by hand too).

### Shortcuts

| Keys | Action |
|---|---|
| **Ctrl + Space** (Ctrl on macOS too) | Start / stop talking |
| **Esc** | Stop Jarvis, close menus or panels |
| **Enter** | Send |

---

## 5. Voice

### 5.1. Talking

Press 🎙️ or **Ctrl + Space**, allow the microphone the first time, and speak. A short pause sends your sentence.

### 5.2. Always listening

Turn on **Settings → Voice → Always listen**. The mic stays on and only sentences starting with **"Jarvis"** are sent:

> "Jarvis, what time is it?" → sent
> "Mom says dinner is ready" → ignored

Saying just "Jarvis" gets a "Yes, sir?". You can change the wake word in the same place.

### 5.3. Jarvis's voice

**Settings → Voice → Voice engine:**

| Engine | Cost | Setup |
|---|---|---|
| **Microsoft Edge** | Free | Nothing to set up. Many English (e.g. `en-GB-RyanNeural`) and Turkish voices. |
| **Gemini TTS** | Gemini free tier | Works with your Gemini key. 30 voices (Charon, Kore, Puck…). |
| **ElevenLabs** | Free trial + paid | Create a key at [elevenlabs.io](https://elevenlabs.io) → profile → **API Keys**, paste it on the Voice tab, then pick a voice from the list. |
| **Fish Audio** | Paid | Create an API key on [fish.audio](https://fish.audio). Put the model id of a voice you like (the long code in its URL) into **Voice id**. |
| **Browser voice** | Free, offline | Your OS voice; quality varies. |

Use **Test voice** to hear it. If a service fails, Jarvis keeps talking with the browser voice.

### 5.4. Speech recognition

- **Browser** *(default, free)*: Chrome, Edge, Safari.
- **Groq Whisper**: for Brave, Opera, Firefox or better accuracy; a free Groq key is enough.
- **Gemini** / **OpenAI Whisper**: with the matching key.

### Live voice mode (Gemini Live)

In normal mode Jarvis turns your voice into text, thinks, then reads the answer aloud. In live mode all of that happens over one Gemini Live connection, like a phone call.

1. Enter your Gemini key in **Settings → API keys** (free at aistudio.google.com).
2. Turn on **Settings → Voice → Use live voice mode**.
3. Press the mic button. When it glows blue, talk; press it again to hang up.

- You can interrupt Jarvis while it speaks; it stops and listens.
- Every tool (mail, calendar, looking at the screen…) works in live mode. Actions that need approval are still asked on screen.
- Leave **Live model** on "Automatic": it tries the newest Gemini Live model and falls back if your account doesn't support it.
- Pick Jarvis's voice from **Live voice** (Charon is a deep, serious male voice).
- Typed chat and the model in the model selector are not affected.
- In live mode audio goes straight from the browser to Google. When you use it from your phone, your key is sent to the phone's browser too; only connect devices you trust.

---

## 6. Using it from your phone

![Connect phone](screenshots/telefon-qr.jpg)

1. Put the phone on the **same Wi-Fi** as your computer.
2. Click 📱 in Jarvis on the computer.
3. Scan the QR code with your camera.
4. If you see "Connection not private":
   - **iPhone (Safari):** *Show Details → visit this website → Visit Website*
   - **Android (Chrome):** *Advanced → Proceed to …*

   The connection is encrypted; the warning only means the certificate was made by Jarvis itself rather than a company.
5. Optionally **Share → Add to Home Screen** to use it like an app.

It's the same Jarvis: same history, reminders and settings. Answers to questions asked from the phone are spoken on the phone. Use 🖼️ to send a photo of your homework.

**Revoke access:** click **Revoke old links** in the QR window. Every connected phone is disconnected and a new QR is created.

> The phone works while Jarvis is running on your computer.

---

## 7. What it can do: example commands

Talk naturally; there are no magic phrases. These are just ideas.

### 7.1. Everyday

```
Good morning, Jarvis
Wake me up at 7 tomorrow
Every weekday at 22:30 remind me to put my phone down
Remind me to check the oven in 20 minutes
Set a 9-minute timer for the pasta
Show my reminders · Cancel the math reminder
Add to my to-do list: return the library book
Take a note: project idea, smart plant pot
I spent 85 lira at the canteen · How much did I spend this month?
Remember, my sister's birthday is March 3 · What do you know about me?
```

"Good morning" gives you the day: weather (if your city is set), lessons, calendar, reminders, tasks and headlines. When a reminder is due, Jarvis says it out loud and shows a notification. If the program is running but no Jarvis window is open, you get an OS notification.

### 7.2. School

```
Monday 8:30-9:10 Math, 9:20-10:00 Physics… save this to my timetable
Which lessons do I have tomorrow?
Chemistry exam on Friday: moles, gases, solutions. Make me a study plan and set reminders
Explain photosynthesis at an 8th-grade level with an example
Summarize this topic and save it as a Word document
Read homework.pdf in my Downloads and solve the questions
Start a 4-round, 25-minute pomodoro
```

- **Study plans** spread sessions across subjects, add review days and produce an **.ics calendar file** you can import into Google Calendar, Outlook or your iPhone.
- **Documents** are saved in `Jarvis/Belgeler` and open automatically. Formats: Word (.docx), HTML, Markdown and plain text.
- **Photo questions:** attach a photo with 🖼️ and say "solve this step by step".

### 7.3. Looking at your screen

```
Look at my screen, is there mate in one?
Help me solve the question on my screen
What does this error mean?
What do you see on my screen?
```

Or just press 👁️. Jarvis captures the screen, shows it to the AI and speaks the answer.

> The selected model must understand images. Gemini works best. If yours doesn't, Jarvis tries an image-capable model from the same provider. With detailed images like chessboards the AI can occasionally misread a piece, so double-check important moves.

### 7.4. Web and knowledge

```
What are today's top headlines? · Read me the tech news
What's the weather in London tomorrow?
How many euros is 100 dollars?
What does Wikipedia say about black holes?
Summarize this page: https://…
What is (12.5 × 8) / 3 + √144?
```

Jarvis doesn't make up things that change (news, prices, scores, weather). It checks every time.

### 7.5. Computer control

```
Open Spotify · Close Chrome
Play lo-fi on YouTube · Search Amazon for wireless earbuds
Set the volume to 30% · Mute
Next song · Pause the music
Take a screenshot
Lock my computer · Shut down in 30 minutes
How is my computer doing? (CPU, memory, battery)
```

Typing, key presses and clicks need the packages in `requirements-extra.txt` and ask for approval.

### 7.6. Mail and calendar

```
Do I have unread email?
Read the latest email from my teacher
Write a polite email to someone@example.com saying I can't make it tomorrow
Reply "thanks, got it" to that email
What's on my calendar this week?
Cinema with Alex on Saturday at 14:00, add it to my calendar
```

Set up [8](#8-mail-setup) and [9](#9-google-calendar-setup) first.

### 7.7. Code

```
Write a simple calculator in Python
Build me a personal website with HTML and CSS
Write a snake game with pygame and put a shortcut on my desktop
Run this code and tell me the result
Install the requests package with pip
```

Projects go to `Jarvis/Projeler`. Running Python asks first (unless trust mode is on); shell commands always ask.

### 7.8. Reverse engineer anything

```
Take apart https://example.com, what is it built with?
What does app.apk in my Downloads do?
Inspect program.exe on my desktop
Map out this project folder
Study this site's design and write me something similar
```

Jarvis inspects without running anything:

| Target | What you get |
|---|---|
| Website | Frameworks (React, Vue, WordPress…), API endpoints, forms, layout, headings, color palette, fonts |
| .exe / .dll | Architecture, sections, imported libraries, .NET detection, "may be packed" warning |
| .apk | Engine (Unity, Flutter, React Native, Kotlin), native libraries |
| .jar, .pyc, .db | Archive contents, Python function names and strings, database tables |
| Source / folder | Languages, stack, classes, functions, file tree, README |
| Any binary | Hashes, embedded URLs, emails and readable strings |

Jarvis asks before inspecting files outside its workspace. Use it on files and sites you have the right to study.

---

## 8. Mail setup

Jarvis uses an **app password**, never your real password.

### Gmail

1. Turn on **2-Step Verification** at [myaccount.google.com/security](https://myaccount.google.com/security).
2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords).
3. Name it `Jarvis` → **Create**, copy the 16-letter password.
4. In Jarvis: **Settings → Accounts**: enter your **Email address**, paste the **App password**, click **Save**.

### Outlook, Hotmail, Yahoo, iCloud, Yandex

Servers are detected automatically. Create an app password in each provider's security page.

### Others

Open **Server settings** and enter the IMAP and SMTP hosts from your provider's help page.

> Every send or reply opens an approval window showing the recipient, subject and text. Nothing goes out until you click **Approve**.

---

## 9. Google Calendar setup

Without linking, Jarvis can still add events by opening a prefilled "add to calendar" page for you to save. For fully automatic adding and reading events, do this once (about 10 minutes):

1. Open [console.cloud.google.com](https://console.cloud.google.com/), create a **New project** (e.g. `Jarvis`).
2. **APIs & Services → Library** → **Google Calendar API** → **Enable**.
3. **APIs & Services → OAuth consent screen**: user type **External**, app name `Jarvis`, your email as support email, and add your Gmail under **Test users**.
4. **Credentials → Create credentials → OAuth client ID** → application type **Desktop app** → **Create**. Copy the **Client ID** and **Client secret**.
5. In Jarvis: **Settings → Accounts → Google Calendar**: paste both and click **Connect with Google**.
6. Choose your account. If you see "Google hasn't verified this app", click **Continue**; it's your own app. Allow access.
7. When you see "Google Calendar connected ✓", close the tab.

> Google expires sign-ins for apps in "testing" status every 7 days. If you see "couldn't refresh Google session", click **Connect with Google** again, or set the app to **Publish** on the consent screen to make it permanent.

Linking must be done from the Jarvis window on the computer, not the phone.

---

## 10. Settings

Opened with ⚙️; changes are saved instantly.

### General

| Setting | Description |
|---|---|
| Your name | So Jarvis knows you |
| City | For weather and the morning brief |
| Language | Türkçe / English: both the interface and Jarvis's speech |
| Interface | **Python (desktop app):** its own window. **Web (browser):** your default browser. Applies on next start. |
| Orb style | Arc reactor or particle sphere |
| News sources | Turkey or world (English) |
| Trust mode | Skips approval for medium-risk actions: closing apps, keyboard/mouse, running Python. Mail, deletion, shell commands and shutdown **always** ask. |

### Voice

Engine, voice, test, speech recognition, always listen and wake word. See [5. Voice](#5-voice).

### Accounts

Mail and Google Calendar. See [8](#8-mail-setup) and [9](#9-google-calendar-setup).

### API keys

![API keys](screenshots/ayarlar-api.jpg)

All AI and voice keys in one place. A saved key shows "•••••• saved". Type a new one and **Save** to replace it; save an empty box to delete it.

> Keys can also come from environment variables: `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY`, `ROUTELLM_API_KEY`, `ELEVENLABS_API_KEY`, `FISH_AUDIO_API_KEY`.

### Advanced

| Setting | Description |
|---|---|
| Tool delivery | **Automatic** (recommended), **Always all** or **Only what's needed**. Groq and local models have request size limits, so Jarvis sends them only topic-relevant tools. |
| Ollama / LM Studio | Local server addresses; can point to another machine |
| Phone connection | Turn off to disable phone access completely (applies on restart) |
| Clear chat · Desktop shortcut · Quit Jarvis | |

---

## 11. Approvals, privacy and your data

### Approvals

![Approval window](screenshots/onay.jpg)

| Level | Examples | Behavior |
|---|---|---|
| Safe | Search, reminders, notes, opening apps | Runs directly |
| Medium | Closing apps, keyboard/mouse, running Python | Asks (unless trust mode is on) |
| Critical | Sending/replying to mail, deleting files, shell commands, shutdown, deleting calendar events | **Always** asks, with an amber window |

Jarvis also always asks before writing a file outside its workspace (`~/Jarvis`) or inspecting a file outside it. Unanswered approvals are cancelled after 3 minutes.

### Where your data lives

| Path | Contents |
|---|---|
| `~/.jarvis/config.json` | Settings and API keys (readable only by your user) |
| `~/.jarvis/jarvis.db` | History, reminders, tasks, notes, memory, spending, timetable |
| `~/.jarvis/certs/` | Certificate for the phone link |
| `~/Jarvis/` | Files Jarvis creates: `Belgeler` (documents), `Projeler` (projects), `Takvim` (calendar), `Ekran` (screenshots) |

- **Reset everything:** quit Jarvis and delete `~/.jarvis`.
- **Back up:** copy `~/.jarvis`.
- **Manage memory:** "What do you know about me?", "Forget what I told you about my school".

### Security

- The desktop UI listens only on `127.0.0.1`.
- The phone link is HTTPS and needs the secret token in the QR code.
- Every request is checked for Host and Origin, so a malicious website you open can't send commands to Jarvis in the background.
- When reading web pages, Jarvis refuses local network addresses.

---

## 12. Command line

```bash
python -m jarvis              # start (with the interface from settings)
python -m jarvis --no-window  # server only
python -m jarvis --no-lan     # no phone access
python -m jarvis --port 9000  # different port
python -m jarvis shortcut     # create a desktop shortcut
python -m jarvis phone        # show the phone QR code in the terminal
python -m jarvis doctor       # check the setup
python -m jarvis --version
```

Starting Jarvis while it's already running doesn't launch a second copy; the running one opens in a new window.

---

## 13. Troubleshooting

Always start with **`python -m jarvis doctor`**.

| Problem | Fix |
|---|---|
| `python` not found | "Add to PATH" wasn't ticked. Reinstall Python with it ticked, or try `py` on Windows. |
| `install.bat` failed | Read the error in the window; usually internet or an old Python. |
| No window appears | Set Interface to **Web**, or open `http://127.0.0.1:8765`. On Linux the Python window needs GTK or Qt (`pip install pywebview[qt]`); otherwise Jarvis falls back to the browser automatically. |
| The shortcut does nothing | In the Jarvis folder type `cmd` in the address bar, press Enter and run `.venv\Scripts\python -m jarvis`; the error shows up there. Details are in `%USERPROFILE%\.jarvis\jarvis.log`. |
| Microphone doesn't work | Allow it from the lock icon in the address bar; on Windows check **Settings → Privacy → Microphone**. If it fails only in the Python window, switch Interface to **Web**. |
| "Couldn't reach the speech service" | Brave/Opera lack built-in recognition. Settings → Voice → Speech recognition: **Groq Whisper**. |
| Jarvis is silent | 🔊 may be off. Settings → Voice → **Test voice**; check the service's key. |
| "Invalid API key" | Copy the key completely without spaces. Model menu → **Change API key**. |
| "Rate limit" | The free tier's limit was hit. Wait a moment or switch providers (Groq ↔ Gemini). |
| "Model no longer available" | Pick another from the model menu; Jarvis usually does this itself. |
| Ollama / LM Studio won't connect | Make sure the app is running and a model is loaded; in LM Studio click **Start Server**. |
| Phone can't connect | Same Wi-Fi? School and café networks often block devices from seeing each other; try home Wi-Fi or your phone's hotspot. Allow **Private networks** in Windows Firewall. |
| "Unauthorized" page on the phone | That's an old link; scan the QR again. |
| Mail fails | Use an **app password**, not your normal one (see [8](#8-mail-setup)). |
| "Couldn't refresh Google session" | Click **Connect with Google** again (see [9](#9-google-calendar-setup)). |
| Keyboard/mouse/screenshot don't work | `pip install -r requirements-extra.txt`. On macOS grant **Accessibility / Screen Recording** in System Settings → Privacy. |

Still stuck? Open a GitHub **issue** with the output of `python -m jarvis doctor`. Never share your API keys.

---

## 14. For developers

### Layout

```
jarvis/
├── __main__.py     command line
├── server.py       FastAPI, SSE event stream, desktop (HTTP) + phone (HTTPS)
├── agent.py        conversation loop, tool routing, approvals, personality
├── llm.py          8 providers, streaming, model discovery and fallback
├── voice.py        speech (Edge, ElevenLabs, Fish, Gemini) and recognition
├── guard.py        access control
├── scheduler.py    reminder scheduler
├── desktop.py      window and desktop shortcuts
├── config.py · store.py · bus.py · net.py · paths.py
├── tools/          tools
└── web/            interface (HTML, CSS, JS modules)
```

### Writing a plugin

Put a `.py` file into `~/.jarvis/plugins` (on Windows `C:\Users\<you>\.jarvis\plugins`) and restart Jarvis:

```python
import random

from jarvis.tools import integer, tool


@tool("roll_dice", "Rolls a die.", sides=integer("Number of sides (default 6)"))
def roll_dice(ctx, sides=6):
    return {"result": random.randint(1, max(2, int(sides or 6)))}
```

Say "list my plugins" to hear what loaded and what failed. A broken plugin does not stop Jarvis. Plugins run with full access to your computer; only add files you trust.

### Adding a tool

```python
from . import text, tool


@tool(
    "flip_coin",
    "Flips a coin.",
    summary=lambda a: a.get("call", ""),
    call=text("The user's call: heads or tails"),
)
def flip_coin(ctx, call=""):
    import random
    result = random.choice(["heads", "tails"])
    return {"result": result, "won": call == result}
```

- `level="ask"` or `level="critical"` requires approval.
- A `group` such as `"pc"` means Groq/local models only receive the tool when the conversation is about that topic.
- `ctx.cfg` reads settings, `ctx.store` the database, `ctx.confirm(...)` asks for extra approval.

New module files must be added to `MODULES` in `jarvis/tools/__init__.py`.

### Tests

```bash
pip install -r requirements-dev.txt
pytest
```

---

<div align="center"><sub>Enjoy, sir.</sub></div>
