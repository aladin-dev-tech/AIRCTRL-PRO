# AIRCTRL Pro — Touchless AI Control Suite

AIRCTRL Pro is a lightweight, real-time touchless desktop control suite built with Python, OpenCV, MediaPipe Tasks (`HandLandmarker`), PyAutoGUI, `pycaw`, and CustomTkinter. It is tuned for standard webcams (`640×480`) on Windows laptops with **8 GB RAM** and compatible with **Python 3.14**.

## Modes & Features
Switch seamlessly between three operating modes using the segmented selector in the dashboard sidebar:

### 1. Mouse Mode (Default)
- Preserves the 4 reliable air-mouse gestures:
  - **Index finger up only** → Move cursor (ROI mapping + EMA smoothing + dead zone)
  - **Thumb + Index pinch** → Left click (release hysteresis + cooldown)
  - **Index + Middle up & pinched** → Right click (release hysteresis + cooldown)
  - **Index + Middle up & apart** → Vertical scroll
- Live sliders for **Sensitivity**, **Smoothing (EMA α)**, and **Scroll Speed**.

### 2. Volume Mode
- Real-time system volume control via **thumb-index pinch distance** (with EMA smoothing, dead zone, and update cooldown).
- Live visual **percentage readout**, color-coded **progress bar**, and on-frame pinch indicator + vertical bar.
- Quick preset buttons (**Mute**, **50%**, **100%**) and a **Volume Smoothing** slider.
- Safe OS audio handling via `pycaw` + `comtypes` on Windows (with proper per-thread COM initialization and automatic graceful fallback to simulated mode if unavailable or on non-Windows systems).

### 3. Air Canvas Mode
- Dedicated **Air Canvas** overlay window (`CTkToplevel`) plus real-time stroke blending directly over the live camera feed.
- **Raise index finger** → Draw smooth anti-aliased strokes (EMA-smoothed).
- **Bring index + middle finger together** (or use any other pose) → Pause / lift the pen cleanly.
- Includes **color palette swatches**, native **Color Picker**, **Brush Thickness** slider, **Clear Canvas**, and **Open / Hide Canvas Window** controls.

### Architecture & Safety
- **Decoupled CV worker thread**: Webcam capture, MediaPipe `HandLandmarker` inference, OS mouse actions, `pycaw` audio updates, and stroke drawing run off the CustomTkinter main thread.
- **Thread-safe state**: `threading.Lock` protects snapshots, audio state, mouse smoothing, and the canvas buffer; COM is initialized and released per thread.
- **Built-in failsafe**: `pyautogui.FAILSAFE = True` (slam your physical mouse into any screen corner to pause immediately), `pyautogui.PAUSE = 0`, and clean shutdown of camera, tracker, COM, and windows on exit.

## Project Structure
```text
AIRCTRL/
├── .venv/               # Local virtual environment
├── .gitignore
├── requirements.txt
├── README.md
├── main.py              # Entry point
├── models/              # MediaPipe hand_landmarker.task (auto-downloaded)
└── src/
    ├── __init__.py
    ├── config.py        # Centralized constants, mode defaults, and theme palette
    ├── tracker.py       # HandTracker (MediaPipe wrapper + OpenCV overlays)
    ├── gestures.py      # Mode-aware GestureRecognizer state machine
    ├── controller.py    # MouseController (PyAutoGUI + EMA smoothing + failsafe)
    ├── volume.py        # VolumeController (Windows pycaw + graceful fallback)
    ├── canvas.py        # AirCanvas (smooth stroke buffer + overlay rendering)
    └── app.py           # CustomTkinter AIRCTRL Pro dashboard + Air Canvas window
```

## Setup (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Launch
```powershell
.\.venv\Scripts\python.exe main.py
```

## Controls & Gesture Guide
| Mode | Gesture | Action | Notes |
| --- | --- | --- | --- |
| **Mouse** | Index finger up only | Move cursor | Maps fingertip inside ROI box to screen |
| **Mouse** | Thumb + Index pinch | Left click | Fires once per pinch (hysteresis + cooldown) |
| **Mouse** | Index + Middle pinched | Right click | Fires once per pinch (hysteresis + cooldown) |
| **Mouse** | Index + Middle apart | Vertical scroll | Move hand up to scroll up, down to scroll down |
| **Volume** | Thumb + Index pinch / spread | Adjust system volume | Narrow pinch = 0%, wide spread = 100% |
| **Canvas** | Index finger up only | Draw smooth stroke | Blended on camera feed & Air Canvas window |
| **Canvas** | Index + Middle together | Lift / pause pen | Breaks the current stroke cleanly |

## Troubleshooting
- **Webcam unavailable or in use:** Close Zoom, Teams, Camera, or browser tabs using the webcam, then click **Start AIRCTRL** again. Check Windows **Settings → Privacy & security → Camera**.
- **Volume shows `Simulated (...)`:** Install `pycaw` and `comtypes` in your virtual environment (`pip install -r requirements.txt`) and ensure an active Windows audio output device is connected.
- **Volume pinch range feels too tight or too wide:** Adjust `VOLUME_MIN_PINCH_PX` and `VOLUME_MAX_PINCH_PX` in `src/config.py`.
- **Cursor feels jittery or slow:** Lower **Smoothing (EMA α)** for steadier movement, or raise **Sensitivity** to reach screen corners comfortably.
- **Emergency stop:** Move your physical mouse rapidly into any screen corner to trigger PyAutoGUI's failsafe, which pauses AIRCTRL Pro immediately.
- **Model file missing offline:** Download `hand_landmarker.task` from the URL in `src/config.py` and place it at `models/hand_landmarker.task`.
