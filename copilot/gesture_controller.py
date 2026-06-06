"""
Jarvis Gesture Controller
Compatible with mediapipe 0.10.x (new Tasks API) AND older versions.

GESTURES:
  4 fingers held 0.8s  -> Activate
  Fist                 -> Pause
  Swipe Right          -> Next video (Shift+N)
  Swipe Left           -> Previous video
  Swipe Up             -> Play/Pause (K)
  Swipe Down           -> Switch app (Alt+Tab)
  Pinch close          -> Volume Down
  Pinch open           -> Volume Up
  ESC                  -> Quit
"""

import sys, os, time, math, traceback
from collections import deque

def crash(msg):
    print("\n" + "="*60)
    print("  JARVIS GESTURE ERROR")
    print("="*60)
    print(msg)
    print("="*60)
    input("\nPress Enter to close this window...")
    sys.exit(1)

# ── Package checks ────────────────────────────────────────────────────────────
try:
    import cv2
    print(f"[OK] opencv     {cv2.__version__}")
except ImportError:
    crash("Run: pip install opencv-python")

try:
    import mediapipe as mp
    print(f"[OK] mediapipe  {mp.__version__}")
except ImportError:
    crash("Run: pip install mediapipe")

try:
    import pyautogui
    pyautogui.FAILSAFE = False   # disable corner failsafe
    print(f"[OK] pyautogui  {pyautogui.__version__}")
except ImportError:
    crash("Run: pip install pyautogui")

import cv2, mediapipe as mp, pyautogui

# ── Detect API ────────────────────────────────────────────────────────────────
HAS_LEGACY = False
try:
    _ = mp.solutions.hands
    HAS_LEGACY = True
    print("[OK] mediapipe legacy API")
except AttributeError:
    print("[OK] mediapipe new Tasks API (0.10.x)")

# ── Camera ────────────────────────────────────────────────────────────────────
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    crash("Cannot open camera!\n\nFix: close other camera apps (Teams/Zoom) or restart PC")
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)
print("[OK] Camera opened")
for _ in range(15): cap.read()

# ── Tuned CONFIG ─────────────────────────────────────────────────────────────
# Gesture thresholds — tuned for reliable detection
SWIPE_THRESH   = 0.14   # min wrist travel to register swipe (increased for fewer false triggers)
SWIPE_COOLDOWN = 0.8    # seconds between swipes
PINCH_CLOSE    = 0.05   # thumb-index distance for volume down
PINCH_OPEN     = 0.10   # thumb-index distance for volume up
HOLD_TIME      = 0.8    # seconds to hold 4 fingers for activation (longer = less accidental)
MOVE_THRESH    = 0.012  # wrist movement threshold
PINCH_COOLDOWN = 0.5    # seconds between volume changes
PREV_BTN       = (500, 720)

# ── Load hand model ───────────────────────────────────────────────────────────
class FakeLM:
    def __init__(self, x, y): self.x = x; self.y = y

if HAS_LEGACY:
    _mp_h  = mp.solutions.hands
    _mp_d  = mp.solutions.drawing_utils
    _model = _mp_h.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.75,
        min_tracking_confidence=0.75,
    )
    print("[OK] Hand model loaded")

    def detect(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = _model.process(rgb)
        rgb.flags.writeable = True
        if res.multi_hand_landmarks:
            hand = res.multi_hand_landmarks[0]
            _mp_d.draw_landmarks(frame, hand, _mp_h.HAND_CONNECTIONS)
            return hand.landmark
        return None

    def cleanup(): _model.close()

else:
    try:
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import (
            HandLandmarker, HandLandmarkerOptions, RunningMode)
    except ImportError:
        crash("mediapipe Tasks API not found.\nFix:\n  pip uninstall mediapipe -y\n  pip install mediapipe==0.10.14")

    MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")
    if not os.path.exists(MODEL):
        print("[..] Downloading hand model (~9MB)...")
        try:
            import urllib.request
            urllib.request.urlretrieve(
                "https://storage.googleapis.com/mediapipe-models/hand_landmarker"
                "/hand_landmarker/float16/1/hand_landmarker.task", MODEL)
            print("[OK] Downloaded")
        except Exception as e:
            crash(f"Download failed: {e}\nFix:\n  pip uninstall mediapipe -y\n  pip install mediapipe==0.10.14")

    try:
        _model = HandLandmarker.create_from_options(HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=MODEL),
            running_mode=RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.75,
            min_hand_presence_confidence=0.75,
            min_tracking_confidence=0.75,
        ))
        print("[OK] Hand model loaded (Tasks API)")
    except Exception as e:
        crash(f"Model load failed:\n{e}\nFix:\n  pip uninstall mediapipe -y\n  pip install mediapipe==0.10.14")

    _ts = 0
    _BONES = [(0,1),(1,2),(2,3),(3,4),(5,6),(6,7),(7,8),(9,10),(10,11),(11,12),
              (13,14),(14,15),(15,16),(17,18),(18,19),(19,20),
              (0,5),(5,9),(9,13),(13,17),(0,17)]

    def detect(frame):
        global _ts
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        _ts += 33
        res = _model.detect_for_video(img, _ts)
        if res.hand_landmarks:
            pts = res.hand_landmarks[0]
            h, w = frame.shape[:2]
            for a, b in _BONES:
                cv2.line(frame,(int(pts[a].x*w),int(pts[a].y*h)),
                               (int(pts[b].x*w),int(pts[b].y*h)),(0,200,80),2)
            for p in pts:
                cv2.circle(frame,(int(p.x*w),int(p.y*h)),4,(255,100,50),-1)
            return [FakeLM(p.x, p.y) for p in pts]
        return None

    def cleanup(): _model.close()

# ── Ready ─────────────────────────────────────────────────────────────────────
print()
print("  [READY]")
print("  Show 4 fingers, HOLD for 0.8s  ->  ACTIVATE")
print("  Fist                            ->  PAUSE")
print("  Swipe Right                     ->  Next video")
print("  Swipe Left                      ->  Previous video")
print("  Swipe Up                        ->  Play/Pause")
print("  Swipe Down                      ->  Switch app")
print("  Pinch (thumb+index close)       ->  Volume Down")
print("  Pinch (thumb+index open)        ->  Volume Up")
print("  ESC in window                   ->  Quit")
print()

# ── Main loop ─────────────────────────────────────────────────────────────────
try:
    cv2.namedWindow("Jarvis Gesture Control", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Jarvis Gesture Control", 700, 520)

    active  = False
    gtxt    = "Show 4 fingers to activate"
    a_start = None

    # Use separate deques for swipe detection on index finger tip + wrist
    wrist_path = deque(maxlen=12)   # longer buffer = smoother swipe detection
    t_swipe    = 0.0
    t_vol      = 0.0
    locked     = False

    # Track previous pinch state for edge detection
    was_pinching_close = False
    was_pinching_open  = False

    # Progress bar for activation
    activate_progress = 0.0

    while True:
        ret, frame = cap.read()
        if not ret: continue
        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (700, 520))

        lm     = detect(frame)
        moving = False

        if lm:
            wx, wy = lm[0].x, lm[0].y
            wrist_path.append((wx, wy))

            # Movement detection
            if len(wrist_path) >= 3:
                dx = abs(wrist_path[-1][0] - wrist_path[-3][0])
                dy = abs(wrist_path[-1][1] - wrist_path[-3][1])
                if dx > MOVE_THRESH or dy > MOVE_THRESH:
                    moving = True

            # Finger count (4 fingers = index+middle+ring+pinky up)
            up  = sum(1 for tip in [8, 12, 16, 20] if lm[tip].y < lm[tip-2].y)
            now = time.time()

            # ── Activation (4 fingers held) ───────────────────────────────
            if up == 4:
                if a_start is None:
                    a_start = now
                progress = min((now - a_start) / HOLD_TIME, 1.0)
                activate_progress = progress
                if progress >= 1.0 and not active:
                    active  = True
                    gtxt    = "ACTIVE"
                    a_start = None
                    activate_progress = 0.0
                    print("[+] ACTIVATED")
            else:
                a_start = None
                activate_progress = 0.0

            # ── Deactivation (fist = all fingers down) ────────────────────
            if up == 0 and active:
                active  = False
                gtxt    = "PAUSED — show 4 fingers to resume"
                wrist_path.clear()
                print("[-] PAUSED")

            if active:
                # ── SWIPE (wrist trajectory over last N frames) ───────────
                if len(wrist_path) >= 8 and not locked and now - t_swipe > SWIPE_COOLDOWN:
                    # Use first and last point of the buffer
                    tdx = wrist_path[-1][0] - wrist_path[0][0]
                    tdy = wrist_path[-1][1] - wrist_path[0][1]

                    if abs(tdx) > SWIPE_THRESH and abs(tdx) > abs(tdy) * 1.5:
                        if tdx > 0:
                            pyautogui.hotkey('shift', 'n')
                            gtxt = ">> NEXT VIDEO"
                            print("[>] Next video")
                        else:
                            pos = pyautogui.position()
                            pyautogui.moveTo(PREV_BTN[0], PREV_BTN[1], duration=0.1)
                            pyautogui.click()
                            pyautogui.moveTo(pos.x, pos.y, duration=0.1)
                            gtxt = "<< PREVIOUS VIDEO"
                            print("[<] Previous video")
                        locked  = True
                        t_swipe = now
                        wrist_path.clear()

                    elif abs(tdy) > SWIPE_THRESH and abs(tdy) > abs(tdx) * 1.5:
                        if tdy < 0:
                            pyautogui.press('k')
                            gtxt = "|| PLAY / PAUSE"
                            print("[|] Play/Pause")
                        else:
                            pyautogui.hotkey('alt', 'tab')
                            gtxt = "v SWITCH APP"
                            print("[v] Switch app")
                        locked  = True
                        t_swipe = now
                        wrist_path.clear()

                # ── VOLUME (pinch — edge triggered, not continuous) ────────
                pinch = math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y)

                if not moving and now - t_vol > PINCH_COOLDOWN:
                    if pinch < PINCH_CLOSE and not was_pinching_close:
                        pyautogui.press('volumedown')
                        gtxt  = "VOL  -"
                        t_vol = now
                        print("[v] Volume down")
                    elif pinch > PINCH_OPEN and not was_pinching_open:
                        pyautogui.press('volumeup')
                        gtxt  = "VOL  +"
                        t_vol = now
                        print("[^] Volume up")

                was_pinching_close = (pinch < PINCH_CLOSE)
                was_pinching_open  = (pinch > PINCH_OPEN)

            if not moving:
                locked = False
        else:
            wrist_path.clear()
            activate_progress = 0.0
            was_pinching_close = False
            was_pinching_open  = False

        # ── HUD ───────────────────────────────────────────────────────────
        # Status bar
        color = (30, 220, 80) if active else (50, 80, 220)
        cv2.rectangle(frame, (0, 0), (700, 55), (15, 15, 35), -1)
        label = ('  ACTIVE  |  ' if active else '  PAUSED  |  ') + gtxt
        cv2.putText(frame, label, (10, 36),
            cv2.FONT_HERSHEY_SIMPLEX, 0.68, color, 2)

        # Activation progress bar (shown when holding 4 fingers)
        if activate_progress > 0 and not active:
            bar_w = int(activate_progress * 700)
            cv2.rectangle(frame, (0, 50), (bar_w, 55), (80, 200, 255), -1)
            pct = int(activate_progress * 100)
            cv2.putText(frame, f"Activating... {pct}%", (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 200, 255), 1)

        # Bottom hint bar
        cv2.rectangle(frame, (0, 490), (700, 520), (15, 15, 35), -1)
        cv2.putText(frame,
            "ESC=quit  4fingers=activate  fist=pause  swipe=control  pinch=volume",
            (6, 510), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (150, 150, 200), 1)

        cv2.imshow("Jarvis Gesture Control", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            print("[Gesture] Quit.")
            break

except KeyboardInterrupt:
    print("\n[Gesture] Stopped by user.")
except Exception as e:
    print(f"\n[Gesture] Runtime error:\n{traceback.format_exc()}")
    input("Press Enter to close...")
finally:
    try:
        cap.release()
        cv2.destroyAllWindows()
        cleanup()
        print("[Gesture] Cleaned up.")
    except Exception:
        pass
