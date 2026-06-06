# 🤖 Jarvis Copilot — AI Personal Assistant

A **Siri-style AI personal assistant** built with Django, WebSockets, and Groq AI.  
Just say **"Jarvis open YouTube"** or **"Jarvis what is machine learning"** — it responds instantly with voice!

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-4.2-green)
![Groq AI](https://img.shields.io/badge/Groq-LLaMA3.3_70B-purple)
![WebSocket](https://img.shields.io/badge/WebSocket-Django_Channels-orange)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎙 **Wake Word Detection** | Always listening for "Jarvis" — no button needed, like Siri |
| 🤖 **Groq AI Answers** | LLaMA 3.3 70B answers any question in 1-2 seconds (free) |
| 🌐 **Real-Time Web Search** | DuckDuckGo integration for live scores, news, weather |
| 🎵 **Direct YouTube Play** | Opens exact video URL with autoplay — song starts immediately |
| 💻 **Desktop App Launch** | Opens Notepad, Calculator, VS Code, CMD by voice |
| 🖐 **Hand Gesture Control** | MediaPipe + OpenCV — control media with webcam gestures |
| 🔊 **Text-to-Speech** | Every reply spoken aloud via browser SpeechSynthesis API |
| 📜 **Command History** | All commands logged to MySQL database |

---

## 🗂 Project Structure

```
copilot_project/
├── manage.py
├── requirements.txt
├── .gitignore
├── README.md
├── copilot_project/
│   ├── settings.py          ← Configure DB + secret key here
│   ├── settings_example.py  ← Copy this to settings.py
│   ├── asgi.py              ← ASGI entry point (WebSocket)
│   ├── routing.py           ← WebSocket URL routing
│   └── urls.py
└── copilot/
    ├── commands.py          ← All commands + Groq AI + gesture launch
    ├── consumers.py         ← WebSocket ChatConsumer
    ├── models.py            ← CommandLog database model
    ├── tts.py               ← gTTS text-to-speech
    ├── gesture_controller.py← MediaPipe hand gesture controller
    ├── views.py
    ├── urls.py
    ├── migrations/
    ├── templates/copilot/
    │   ├── chat.html        ← Main UI (wake word, TTS, WebSocket)
    │   └── history.html
    └── static/tts/          ← Generated audio files
```

---

## 🚀 Setup & Run

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/jarvis-copilot.git
cd jarvis-copilot/copilot_project
```

### 2. Install dependencies
```bash
pip install django channels daphne pymysql gTTS groq
```

### 3. Install gesture packages
```bash
pip install mediapipe==0.10.14 opencv-python pyautogui
```

### 4. Configure settings
```bash
# Copy the example settings file
copy copilot_project\settings_example.py copilot_project\settings.py

# Edit settings.py and fill in:
# - Your MySQL password
# - Your Groq API key (get free at https://console.groq.com)
```

### 5. Add your Groq API key in commands.py
```python
# In copilot/commands.py — replace:
_groq = Groq(api_key="YOUR_GROQ_API_KEY_HERE")
# With your actual key from https://console.groq.com
```

### 6. Create MySQL database
```sql
CREATE DATABASE copilot_db CHARACTER SET utf8mb4;
```

### 7. Run migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Start the server
```bash
daphne -p 8000 copilot_project.asgi:application
```

### 9. Open in Chrome
```
http://127.0.0.1:8000
```
- Click **Enable** in the green bar
- Allow microphone access
- Say **"Jarvis open YouTube"** 🎤

---

## 🎤 Voice Commands

| Command | Action |
|---|---|
| `Jarvis open YouTube` | Opens youtube.com |
| `Jarvis open notepad` | Launches Notepad |
| `Jarvis open vs code` | Launches VS Code |
| `Jarvis play Kesariya` | Plays song on YouTube with autoplay |
| `Jarvis search Python` | Google search |
| `Jarvis time` | Speaks current time |
| `Jarvis date` | Speaks today's date |
| `Jarvis what is AI?` | Groq AI answers |
| `Jarvis which IPL match today?` | Web search + AI answer |
| `Jarvis activate hand gestures` | Opens gesture controller |
| `Jarvis close all tabs` | Closes all Chrome tabs |
| `Jarvis history` | Shows command history |
| `Jarvis help` | Shows all commands |

---

## 🖐 Hand Gesture Controls

Activate by saying: **"Jarvis activate hand gestures"**

| Gesture | Action |
|---|---|
| ✋ 4 fingers (hold 0.8s) | Activate system |
| ✊ Fist | Pause system |
| 👉 Swipe Right | Next video |
| 👈 Swipe Left | Previous video |
| 👆 Swipe Up | Play/Pause |
| 🤏 Pinch close | Volume Down |
| 🖐 Pinch open | Volume Up |

---

## 🛠 Tech Stack

- **Backend:** Django 4.2 + Django Channels
- **Server:** Daphne (ASGI)
- **AI:** Groq API (LLaMA 3.3 70B Versatile)
- **Web Search:** DuckDuckGo API (no key needed)
- **Voice:** Browser Web Speech API (Chrome)
- **TTS:** gTTS + Browser SpeechSynthesis
- **Gesture:** MediaPipe + OpenCV + pyautogui
- **Database:** MySQL
- **Language:** Python 3.11

---

## ⚠️ Requirements

- **Google Chrome** (voice input uses Chrome's Web Speech API)
- **Python 3.8+**
- **MySQL** installed and running
- **Internet connection** (for Groq AI, gTTS, web search)

---

## 👨‍💻 Developer

**Sudarshan Laxman Pulgamwar** (25771)  
BCA T.Y | Dayanand College of Commerce, Latur | 2025-26  
Project Guide: Prof. Patil P.P

---

## 📄 License

MIT License — free to use, modify, and distribute.
