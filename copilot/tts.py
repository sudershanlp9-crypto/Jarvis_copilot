import uuid
import os
from pathlib import Path

TTS_DIR = Path(__file__).resolve().parent / 'static' / 'tts'
TTS_DIR.mkdir(parents=True, exist_ok=True)

def _cleanup():
    files = sorted(TTS_DIR.glob('*.mp3'), key=os.path.getmtime)
    for f in files[:-50]:
        try:
            f.unlink()
        except Exception:
            pass

def generate_tts(text: str):
    try:
        from gtts import gTTS
        _cleanup()
        safe = text[:400]
        fname = uuid.uuid4().hex + '.mp3'
        fpath = TTS_DIR / fname
        gTTS(text=safe, lang='en', slow=False).save(str(fpath))
        return f'/static/tts/{fname}'
    except Exception as e:
        print(f'TTS error: {e}')
        return None
