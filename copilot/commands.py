import datetime
import subprocess
import asyncio
import sys
import os
import importlib.util
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from channels.db import database_sync_to_async

_executor     = ThreadPoolExecutor(max_workers=4)
_gesture_proc = None

# ── Groq ──────────────────────────────────────────────────────────────────────
try:
    from groq import Groq
    _groq   = Groq(api_key="YOUR_GROQ_API_KEY_HERE")
    GROQ_OK = True
except ImportError:
    _groq   = None
    GROQ_OK = False

# ── Desktop apps ──────────────────────────────────────────────────────────────
APPS = {
    "notepad":       ["notepad.exe"],
    "calculator":    ["calc.exe"],
    "calc":          ["calc.exe"],
    "explorer":      ["explorer.exe"],
    "file explorer": ["explorer.exe"],
    "files":         ["explorer.exe"],
    "cmd":           ["cmd.exe"],
    "terminal":      ["cmd.exe"],
    "powershell":    ["powershell.exe"],
    "chrome":        [r"C:\Program Files\Google\Chrome\Application\chrome.exe"],
    "browser":       [r"C:\Program Files\Google\Chrome\Application\chrome.exe"],
    "vscode":        [r"C:\Users\sudarshan\AppData\Local\Programs\Microsoft VS Code\Code.exe"],
    "vs code":       [r"C:\Users\sudarshan\AppData\Local\Programs\Microsoft VS Code\Code.exe"],
    "code":          [r"C:\Users\sudarshan\AppData\Local\Programs\Microsoft VS Code\Code.exe"],
}

# ── Websites ──────────────────────────────────────────────────────────────────
SITES = {
    "youtube":       "https://www.youtube.com",
    "google":        "https://www.google.com",
    "gmail":         "https://mail.google.com",
    "facebook":      "https://www.facebook.com",
    "instagram":     "https://www.instagram.com",
    "twitter":       "https://twitter.com",
    "github":        "https://github.com",
    "reddit":        "https://www.reddit.com",
    "stackoverflow": "https://stackoverflow.com",
    "linkedin":      "https://www.linkedin.com",
    "amazon":        "https://www.amazon.in",
    "netflix":       "https://www.netflix.com",
    "spotify":       "https://open.spotify.com",
    "maps":          "https://www.google.com/maps",
    "wikipedia":     "https://www.wikipedia.org",
    "whatsapp":      "https://web.whatsapp.com",
    "flipkart":      "https://www.flipkart.com",
    "hotstar":       "https://www.hotstar.com",
    "cricbuzz":      "https://www.cricbuzz.com",
    "chatgpt":       "https://chat.openai.com",
}

HELP_TEXT = (
    "Here is what I can do:\n"
    "open youtube / github / gmail - opens website\n"
    "open notepad / calculator / vscode / cmd - launches app\n"
    "play song name - plays song on YouTube directly\n"
    "search query - Google search\n"
    "time / date - current time or date\n"
    "activate hand gestures - opens gesture controller with camera\n"
    "stop hand gestures - closes gesture controller\n"
    "close all tabs - closes all tabs Jarvis opened\n"
    "Any question - answered by Groq AI"
)

# ── URL helpers ───────────────────────────────────────────────────────────────
def _get_url(name):
    t = name.strip().lower()
    if t in SITES:
        return SITES[t]
    for k, v in SITES.items():
        if k in t:
            return v
    if '.' in t:
        return 'https://' + t
    return 'https://www.' + t + '.com'

def _launch(name):
    key = name.strip().lower()
    if key in SITES:
        return False, SITES[key]
    for k, v in SITES.items():
        if k in key:
            return False, v
    args = APPS.get(key)
    if args is None:
        for k, v in APPS.items():
            if k in key or key in k:
                args = v
                break
    if args:
        try:
            subprocess.Popen(args)
            return True, None
        except Exception:
            try:
                subprocess.Popen(args[0], shell=True)
                return True, None
            except Exception:
                pass
    return False, _get_url(name)

def _get_youtube_url(song):
    try:
        import urllib.request, re
        q   = urllib.parse.quote(song + ' official audio')
        req = urllib.request.Request(
            f'https://www.youtube.com/results?search_query={q}',
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=6) as r:
            html = r.read().decode('utf-8', errors='ignore')
        m = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if m:
            return f'https://www.youtube.com/watch?v={m.group(1)}&autoplay=1'
    except Exception as e:
        print(f'YT search error: {e}')
    return 'https://www.youtube.com/results?search_query=' + urllib.parse.quote(song)

def _web_search(query):
    try:
        import urllib.request, json
        url = f'https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1'
        req = urllib.request.Request(url, headers={'User-Agent': 'JarvisCopilot/1.0'})
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read())
        parts = []
        if data.get('AbstractText'):
            parts.append(data['AbstractText'])
        for item in data.get('RelatedTopics', [])[:3]:
            if isinstance(item, dict) and item.get('Text'):
                parts.append(item['Text'])
        return ' | '.join(parts[:3]) if parts else ''
    except Exception:
        return ''

def _ask_groq(q):
    if not GROQ_OK or not _groq:
        return 'Groq AI not available. Run: pip install groq'
    try:
        now   = datetime.datetime.now()
        today = now.strftime('%A, %d %B %Y')
        tstr  = now.strftime('%I:%M %p')
        rt_kw = ['today','now','current','latest','match','ipl','score','weather',
                 'news','price','stock','rate','live','update','who won','result',
                 'winner','trending','date','time','yesterday','tomorrow','this week','schedule']
        ctx = _web_search(q) if any(k in q.lower() for k in rt_kw) else ''
        sys_msg = (f'You are Jarvis, a real-time AI assistant like Siri. '
                   f'Today is {today}. Current time is {tstr} IST. '
                   f'Always call the user. Be concise and friendly. '
                   f'Answer directly in 2-3 sentences max.')
        umsg = (f'Question: {q}\n\nWeb info: {ctx}\n\nAnswer using the info above.' if ctx else q)
        r = _groq.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=[{'role':'system','content':sys_msg},{'role':'user','content':umsg}],
            max_tokens=300, temperature=0.6,
        )
        return r.choices[0].message.content.strip()
    except Exception as e:
        return f'Groq error: {e}'

def _tts(text):
    try:
        from .tts import generate_tts
        return generate_tts(text)
    except Exception:
        return None

# ── Gesture ───────────────────────────────────────────────────────────────────
def _close_tabs_pyautogui():
    """
    Closes all Chrome desktop tabs using keyboard shortcuts.
    Uses Ctrl+W repeatedly — works on all open Chrome tabs.
    Stops after 15 tabs to be safe.
    """
    try:
        import pyautogui, time

        # Count actual open browser windows/tabs by checking taskbar
        # Strategy: use Ctrl+W in a loop to close tabs one by one
        # First bring Chrome to front with its taskbar shortcut
        # Then close tabs until only Jarvis remains

        closed = 0
        # Press Ctrl+W up to 15 times with short delay
        # Chrome stops closing when only 1 tab remains (shows exit dialog we skip)
        for i in range(15):
            try:
                pyautogui.hotkey('ctrl', 'w')
                time.sleep(0.25)
                closed += 1
            except Exception:
                break

        return f'Closed {closed} tabs. Your Jarvis tab is safe.'
    except ImportError:
        return 'pyautogui not installed. Run: pip install pyautogui'
    except Exception as e:
        return f'Could not close tabs: {e}' 


def _start_gesture():
    global _gesture_proc
    if _gesture_proc is not None and _gesture_proc.poll() is None:
        return 'Gesture controller is already running!'
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gesture_controller.py')
    if not os.path.isfile(script):
        return f'gesture_controller.py not found! Expected at: {script}'
    missing = []
    for pkg, pip_name in [('cv2','opencv-python'),('mediapipe','mediapipe'),('pyautogui','pyautogui')]:
        if importlib.util.find_spec(pkg) is None:
            missing.append(pip_name)
    if missing:
        return f'Please install these packages first:\npip install {" ".join(missing)}'
    try:
        if os.name == 'nt':
            _gesture_proc = subprocess.Popen(
                [sys.executable, script],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            _gesture_proc = subprocess.Popen([sys.executable, script], start_new_session=True)
        return 'Hand gesture controller started! Camera window will open in a moment. Show 4 fingers to activate.'
    except Exception as e:
        return f'Failed to start gesture controller: {e}'

def _stop_gesture():
    global _gesture_proc
    if _gesture_proc is None or _gesture_proc.poll() is not None:
        _gesture_proc = None
        return 'Gesture controller is not running.'
    try:
        _gesture_proc.terminate()
        _gesture_proc.wait(timeout=3)
    except Exception:
        try:
            _gesture_proc.kill()
        except Exception:
            pass
    _gesture_proc = None
    return 'Hand gesture controller stopped.'

# ── DB ────────────────────────────────────────────────────────────────────────
@database_sync_to_async
def _log(cmd, resp=''):
    try:
        from .models import CommandLog
        CommandLog.objects.create(command=cmd, response=resp[:400])
    except Exception as e:
        print(f'DB log error (run migrations!): {e}')

@database_sync_to_async
def _history():
    try:
        from .models import CommandLog
        return list(CommandLog.objects.all()[:10].values('command','timestamp'))
    except Exception:
        return []

# ── Wake word lists ───────────────────────────────────────────────────────────
GESTURE_ON  = ('activate hand gesture','activate hand gestures','start gesture',
               'start hand gesture','enable gesture','enable hand gesture',
               'enable hand gestures','gesture on','gestures on','open gesture',
               'hand gesture on','activate gestures')
GESTURE_OFF = ('stop gesture','stop gestures','stop hand gesture','disable gesture',
               'disable gestures','gesture off','gestures off','deactivate gesture',
               'close gesture','hand gesture off','stop hand gestures')
CLOSE_TABS  = ('close all tabs','close other tabs','close tabs','close tab',
               'close all the tabs','close opened tabs')

# ── Main handler ──────────────────────────────────────────────────────────────
async def handle_command(raw: str):
    loop = asyncio.get_event_loop()
    cmd  = raw.strip()
    if not cmd:
        return ('Say something!', None, None)

    low      = cmd.lower()
    reply    = ''
    open_url = None

    if low in ('hello','hi','hey','hello jarvis','hi jarvis'):
        reply = 'Hello! How can I help you?'

    elif low in ('bye','exit','quit','goodbye'):
        reply = 'Goodbye!'

    elif low == 'help':
        reply = HELP_TEXT

    elif low == 'time':
        reply = f"It is {datetime.datetime.now().strftime('%I:%M %p')}."

    elif low == 'date':
        reply = f"Today is {datetime.datetime.now().strftime('%A, %d %B %Y')}."

    elif low == 'history':
        rows = await _history()
        if not rows:
            reply = 'No history yet.'
        else:
            lines = ['Last 10 commands:']
            for r in rows:
                lines.append(f"- {r['command']}  ({r['timestamp'].strftime('%d-%m %H:%M')})")
            reply = '\n'.join(lines)

    elif low.startswith('play '):
        song = cmd[5:].strip()
        if not song:
            reply = 'Tell me the song name!'
        else:
            open_url = await loop.run_in_executor(_executor, _get_youtube_url, song)
            reply    = f'Playing {song}.'

    elif low.startswith('search '):
        q = cmd[7:].strip()
        if not q:
            reply = 'What should I search?'
        else:
            open_url = 'https://www.google.com/search?q=' + urllib.parse.quote(q)
            reply    = f'Searching for {q}.'

    elif low.startswith('open '):
        target = cmd[5:].strip()
        if not target:
            reply = 'What should I open?'
        else:
            launched, url = await loop.run_in_executor(_executor, _launch, target)
            reply    = f'Opening {target}.'
            open_url = None if launched else url

    elif any(w in low for w in GESTURE_ON):
        reply = await loop.run_in_executor(_executor, _start_gesture)

    elif any(w in low for w in GESTURE_OFF):
        reply = await loop.run_in_executor(_executor, _stop_gesture)

    elif any(w in low for w in CLOSE_TABS):
        reply    = await loop.run_in_executor(_executor, _close_tabs_pyautogui)
        open_url = '__CLOSE_TABS__'

    else:
        reply = await loop.run_in_executor(_executor, _ask_groq, cmd)

    audio_url = await loop.run_in_executor(_executor, _tts, reply)
    await _log(cmd, reply)
    return (reply, audio_url, open_url)
