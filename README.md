# Motion YOLO Person Detector

Lightweight background person detection for a local camera or Hikvision RTSP stream.

The script does not run YOLO on every frame. It uses cheap OpenCV frame differencing as a motion gate, then runs YOLO only when motion appears or when a timed safety check is due. In practice this keeps CPU/GPU usage much lower than continuous detection while still reacting quickly enough for background use.

## Features

- Supports local webcam or RTSP camera input.
- Builds Hikvision RTSP URLs from IP, username, password, and channel.
- Uses YOLO11 nano model (`yolo11n.pt`) for person detection.
- Motion-gated inference reduces idle CPU/GPU usage.
- Optional trigger actions after a confirmed person detection:
  - focus VS Code on Windows
  - run a custom command
  - print a message
- Can run headless in the background, or show a debug camera window.

## Files

```text
motion_yolo_person.py            Main script
motion_yolo_person_config.json   Example config
run_motion_yolo_person.bat       Windows launcher
yolo11n.pt                       YOLO11 nano model
requirements.txt                 Tested Python package versions
```

## Tested Environment

```text
Python          3.10.16
ultralytics     8.3.146
opencv-python   4.11.0.86
torch           2.0.0
numpy           1.26.4
```

Windows is recommended because the default `focus-vscode` trigger uses Windows APIs. Detection itself can work on other systems if the trigger is changed to `print` or `command`.

## Install

Create an environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

For GPU acceleration, install the PyTorch build that matches your CUDA driver. CPU mode also works, but inference will be slower.

## Configure

Edit `motion_yolo_person_config.json`.

Local webcam:

```json
{
  "source": null,
  "camera": 0,
  "trigger_action": "print"
}
```

Hikvision RTSP camera:

```json
{
  "source": null,
  "hikvision_ip": "192.168.1.100",
  "hikvision_user": "your_user",
  "hikvision_password": "your_password",
  "hikvision_channel": "102"
}
```

`101` is usually the main stream. `102` is usually the lighter sub stream and is better for low background usage.

Do not commit real camera passwords. Keep private settings in a local copy such as `motion_yolo_person_config.local.json`.

## Run

```powershell
python motion_yolo_person.py --config motion_yolo_person_config.json
```

Or double-click:

```text
run_motion_yolo_person.bat
```

Override config from the command line:

```powershell
python motion_yolo_person.py --hikvision-ip 192.168.1.100 --hikvision-user admin --hikvision-password YOUR_PASSWORD
python motion_yolo_person.py --source 0 --trigger-action print
python motion_yolo_person.py --trigger-action command --trigger-cmd "echo person_detected"
```

## Performance Notes

Important knobs:

- `camera_width`, `camera_height`: lower resolution reduces decode and inference cost.
- `hikvision_channel`: use `102` for the lighter sub stream.
- `img_size`: lower values are faster.
- `motion_area_ratio`: higher values reduce YOLO checks for small motion.
- `force_yolo_interval`: increases or decreases timed fallback checks.
- `cooldown_seconds`: avoids repeated trigger spam.

The default config is tuned for light background use: 320x240 input, YOLO image size 320, motion checks every 0.1 seconds, and forced YOLO checks every 5 seconds.

## Repository Description

Suggested GitHub description:

```text
Lightweight motion-gated YOLO person detector for webcam/RTSP cameras, optimized for low background CPU/GPU usage.
```
