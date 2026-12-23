<div align="center">

<img src="docs/banner-en.jpg" alt="JARVIS: the open-source personal AI assistant" width="100%">

[Türkçe](README.md) · **English**

[![License: MIT](https://img.shields.io/badge/license-MIT-5ee7ff.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-5ee7ff.svg)
![Windows · macOS · Linux](https://img.shields.io/badge/platform-Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-5ee7ff.svg)
![Runs on free models](https://img.shields.io/badge/free-Gemini%20%C2%B7%20Groq-46f0a0.svg)

[Install](#-two-minute-install) · [User Guide](docs/USER_GUIDE.md) · [Features](#-what-it-can-do) · [FAQ](#-faq)

</div>

---

## Remember?

Remember the first time you watched Iron Man as a kid?

The suit, the boots, the explosions: all great. But the thing that really stayed with you was something else: the calm voice that greeted Tony Stark in his workshop. The one that turned on the lights before he asked, knew the weather, read his mail, ran the hardest numbers in a second, and still found room for a dry little joke.

**JARVIS.**

We know what went through your head in that scene, because it went through all of ours:

> *"I wish I had one of those."*

For years it stayed a movie scene. Not anymore.

This project puts that scene on your own computer. Say "Jarvis" and the arc reactor on your screen turns green and listens. Ask something and it starts thinking: the orb turns amber and folds inward. Then it answers out loud, politely, and with a bit of wit when the moment is right:

> **You:** Jarvis, I have a math exam at eight tomorrow, and I need to call my mom tonight.
>
> **Jarvis:** Reminders set, sir. I'll remind you about your mother at half past seven and the exam at seven tomorrow morning. It is also past midnight; may I note that sleep is a form of system maintenance.

It explains your homework. It looks at the chess position on your screen and hunts for mate. It drafts your email but never sends it without your approval. It adds calendar events, sums up the news, opens your apps, writes code, and can even take apart a program or a website to show how it was built.

It isn't a closed app from some company, and there's no monthly subscription. It's **open source**, it **runs on free models**, and your data **stays on your own machine**. You can also reach the Jarvis on your computer from your phone with a QR code.

That scene you watched as a kid is on your desk now.

<div align="center">
<img src="docs/screenshots/workshop-en.jpg" alt="Jarvis workshop view" width="100%">
</div>

---

## ✦ What it can do

| | |
|---|---|
| 🎙️ **Talk to it** | Push the mic or, in always-listen mode, just say "Jarvis…". Replies are spoken with Microsoft Edge (free), ElevenLabs, Fish Audio or Gemini voices. |
| ⚡ **Live voice mode** | Talk to it like a phone call with Gemini Live: instant replies, and you can interrupt while Jarvis is speaking. Every tool still works. |
| 👁️ **It sees your screen** | "Look at my screen, is there mate in one?" · "Help me solve this question" · "What does this error mean?" |
| 📚 **Study buddy** | Keeps your timetable, builds study plans with calendar files, explains topics like a tutor, writes your homework as a Word document, reads PDFs. Snap a photo of your homework on your phone and send it. |
| ⏰ **Everyday life** | Repeating reminders, timers, pomodoro, to-dos, notes, spending, and a morning brief when you say "good morning". It gets to know you and remembers what you tell it. |
| 🌐 **Web** | Searches, reads pages, checks Wikipedia, converts currency, brings the weather and the latest news. |
| 📧 **Mail** | Reads, searches and replies to your inbox. Nothing is sent **without your approval**. |
| 📅 **Google Calendar** | Adds, lists and deletes events. |
| 🖥️ **Computer control** | Opens and closes apps and sites, sets the volume, controls music, takes screenshots, locks or shuts down your PC. |
| 💻 **Writes code** | Single files or whole projects, runs Python, runs shell commands (with approval), adds desktop shortcuts for what it builds. |
| 🔍 **Reverse engineer anything** | Takes apart an exe, dll, apk, jar, pyc, database file, a project folder or a website: what it's built with, which APIs it calls, which colors and fonts it uses. It can then write something similar from scratch. |
| 🛠️ **Works in the background** | Say "Build me a budget app with charts" and get back to your day. Jarvis researches, writes and tests; you watch the steps and the code live, and it tells you when it is done. |
| 🎬 **Protocols** | "Night protocol" runs a whole list of steps. Create your own by voice: "Create a cinema protocol: set the volume to 60, open Netflix." |
| 📈 **Markets** | Currencies, gold, indices, stocks and crypto. |
| 🧩 **Plugins** | Drop a `.py` file into `~/.jarvis/plugins` and Jarvis gains a new skill. |
| 📱 **On your phone too** | Tap the phone icon, scan the QR code, and the same Jarvis runs on your phone, mic included. |

### Pick its brain

| Free | Paid | Local (offline) |
|---|---|---|
| **Google Gemini** (recommended) · **Groq** | **ChatGPT** · **Claude** · **Grok** · **RouteLLM** | **Ollama** · **LM Studio** |

Switch any time from the top-left corner. Jarvis lists each provider's current models and moves to a working one by itself if your model gets retired.

---

## ✦ The workshop

On a wide screen Jarvis opens in the workshop view: the arc reactor in the middle with four glass panels around it. Say **"Jarvis, wake up"** and the panels slide into place while it reports the system status.

| Panel | What it shows |
|---|---|
| **01 Systems** | CPU, memory, disk, battery, network graph, heaviest programs |
| **02 Missions** | Background jobs, their steps and the code being written; protocol buttons |
| **03 Intel** | Clock, next reminder, lessons, to-dos, markets |
| **04 Hologram** | Robot arm, drone, turbine or **your own STL/OBJ file** |

<div align="center">
<img src="docs/screenshots/hologram-stl.jpg" alt="Hologram of an STL file" width="100%">
</div>

- **Got a 3D printer?** Drag an STL onto the window: turn its hologram and see the size, volume and estimated filament weight.
- **Building a robot arm?** The arm hologram follows your mouse and shows the servo angle of every joint. Click the angles to copy them as an Arduino line.
- **Second monitor?** Use ⧉ on a panel to open it in its own window and move it over.
- Prefer it simple? The cube icon at the top right switches to the orb-only view. Phones always use it.

---

## ✦ The arc reactor

<table>
<tr>
<td align="center"><img src="docs/screenshots/ana-ekran.jpg" width="100%"><br><b>Blue</b>: ready</td>
<td align="center"><img src="docs/screenshots/dinlerken.jpg" width="100%"><br><b>Green</b>: listening, lights up with your voice</td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/dusunurken.jpg" width="100%"><br><b>Amber</b>: thinking, folds inward</td>
<td align="center"><img src="docs/screenshots/parcacik-kure.jpg" width="100%"><br>Optional <b>particle sphere</b></td>
</tr>
</table>

While speaking, the orb pulses with the voice. The HUD panels on each side show the time, your next reminder, today's tasks, system status and the recent conversation.

---

## ✦ Two-minute install

All you need is **Python 3.10+** ([python.org](https://www.python.org/downloads/)). On Windows, tick **"Add Python to PATH"** during setup.

**Windows:** click **Code → Download ZIP**, extract it, double-click **`install.bat`**, then open **Jarvis** from your desktop.

**macOS / Linux:**

```bash
git clone https://github.com/MehmetTheDev/Jarvis.git
cd Jarvis
bash install.sh
bash start.sh
```

On first launch, pick an AI. The easiest is **Google Gemini**: grab a free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and paste it in. Then press the mic (or **Ctrl + Space**) and talk.

Everything else is in the **[User Guide](docs/USER_GUIDE.md)**.

---

## ✦ Things to say

```
"Good morning, Jarvis"                       → weather, lessons, reminders, news
"Add my dentist appointment tomorrow at 3 pm"
"Wake me up every weekday at 7:30"
"I have a physics exam on Friday, make me a 4-day study plan"
"Explain derivatives with an example, then save it as a Word document"
"Look at my screen, is there mate in one?"
"Read my latest emails"
"Open Spotify" · "Set the volume to 30%" · "Play lo-fi on YouTube"
"Write me a simple snake game and put a shortcut on my desktop"
"Take this website apart, how was it built?"
"Remember, my favorite color is navy"
```

> Jarvis speaks Turkish by default. Switch to English in **Settings → General → Language**.

---

## ✦ Privacy

- Settings, keys, chat history and everything Jarvis remembers about you stay **on your machine** (`~/.jarvis`). Messages go only to the AI provider you choose.
- Sending mail, deleting files, running commands and shutting down **always ask first**.
- The phone link works only on your local network, over HTTPS, and requires the secret token in the QR code. One click revokes every old link.

---

## ✦ FAQ

<details><summary><b>Is it really free?</b></summary>

Yes. Jarvis itself is free and open source, the free tiers of Gemini and Groq cover daily use, and the Edge voices are free. You only pay if you pick a paid model (ChatGPT, Claude…) or a paid voice (ElevenLabs…).
</details>

<details><summary><b>Will it run on a weak computer?</b></summary>

Yes. With Gemini or Groq the heavy lifting happens in the cloud. Only local models (Ollama, LM Studio) need a strong machine.
</details>

<details><summary><b>The microphone doesn't work.</b></summary>

Allow microphone access from the lock icon in the address bar. If the Python window gives you trouble, switch to **Web (browser)** in Settings → General → Interface. On Brave/Opera choose **Groq Whisper** in Settings → Voice.
</details>

More in **[User Guide → Troubleshooting](docs/USER_GUIDE.md#13-troubleshooting)**.

---

## ✦ Contributing

Found a bug or have an idea? [Open an issue](../../issues). Adding a skill is easy: write a function in `jarvis/tools/` and decorate it with `@tool(...)`. See [CONTRIBUTING.md](CONTRIBUTING.md).

If you like it, a ⭐ helps the next feature arrive sooner.

---

<sub>This is an independent fan project and is not affiliated with Marvel, Disney or the rights holders of the Iron Man films. The name "JARVIS" is a tribute to the character. License: [MIT](LICENSE). Copyright © 2026 MehmetTheDev.</sub>
