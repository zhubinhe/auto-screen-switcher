# -*- coding: utf-8 -*-
"""Lightweight camera person detection: motion gate + timed YOLO checks.

The loop keeps OpenCV frame differencing cheap and only runs YOLO when:
1. motion is detected, respecting YOLO_MIN_INTERVAL, or
2. FORCE_YOLO_INTERVAL has elapsed since the last YOLO check.

Run:
    python motion_yolo_person.py
    python motion_yolo_person.py --source rtsp://user:pass@192.168.1.100:554/Streaming/Channels/102
    python motion_yolo_person.py --hikvision-ip 192.168.1.100 --hikvision-user user --hikvision-password ***
    python motion_yolo_person.py --trigger-cmd "echo person_detected"
"""

import argparse
import ctypes
import ctypes.wintypes
import json
import os
import subprocess
import time
from dataclasses import dataclass
from urllib.parse import quote

import cv2
from ultralytics import YOLO


CAMERA_WIDTH = 320
CAMERA_HEIGHT = 240
CAMERA_FPS = 10

YOLO_MODEL = "yolo11n.pt"
IMG_SIZE = 320
CONF_THRESHOLD = 0.45

MOTION_CHECK_INTERVAL = 0.1
YOLO_MIN_INTERVAL = 0.2
FORCE_YOLO_INTERVAL = 3.0

MOTION_THRESHOLD = 25
MOTION_AREA_RATIO = 0.02

REQUIRED_HITS = 1
COOLDOWN_SECONDS = 10.0

PERSON_CLASS_ID = 0

DEFAULT_CONFIG = {
    "source": None,
    "camera": 0,
    "hikvision_ip": "",
    "hikvision_user": "",
    "hikvision_password": "",
    "hikvision_channel": "102",
    "camera_width": CAMERA_WIDTH,
    "camera_height": CAMERA_HEIGHT,
    "camera_fps": CAMERA_FPS,
    "model": YOLO_MODEL,
    "device": None,
    "img_size": IMG_SIZE,
    "conf_threshold": CONF_THRESHOLD,
    "motion_check_interval": MOTION_CHECK_INTERVAL,
    "yolo_min_interval": YOLO_MIN_INTERVAL,
    "force_yolo_interval": FORCE_YOLO_INTERVAL,
    "motion_threshold": MOTION_THRESHOLD,
    "motion_area_ratio": MOTION_AREA_RATIO,
    "required_hits": REQUIRED_HITS,
    "cooldown_seconds": COOLDOWN_SECONDS,
    "trigger_action": "focus-vscode",
    "trigger_cmd": "",
    "focus_maximize": True,
    "show": False,
}


@dataclass
class DetectorState:
    prev_gray: object | None = None
    last_motion_check: float = 0.0
    last_yolo_check: float = 0.0
    last_trigger: float = -COOLDOWN_SECONDS
    consecutive_hits: int = 0


def parse_args():
    parser = argparse.ArgumentParser(description="Motion gated YOLO person detector.")
    parser.add_argument("--config", default="motion_yolo_person_config.json", help="JSON config file path.")
    parser.add_argument(
        "--source",
        default=None,
        help='Camera source. Use "0" for local camera or an RTSP URL for an IP camera.',
    )
    parser.add_argument("--camera", type=int, default=None, help="Fallback OpenCV local camera index.")
    parser.add_argument("--hikvision-ip", default=None, help="Build a Hikvision RTSP URL from this IP.")
    parser.add_argument("--hikvision-user", default=os.getenv("HIKVISION_USER"))
    parser.add_argument("--hikvision-password", default=os.getenv("HIKVISION_PASSWORD"))
    parser.add_argument(
        "--hikvision-channel",
        default=None,
        help="Hikvision channel path. 101 is main stream, 102 is lighter sub stream.",
    )
    parser.add_argument("--model", default=None, help="YOLO model path.")
    parser.add_argument("--device", default=None, help='YOLO device, e.g. "0", "cpu".')
    parser.add_argument(
        "--trigger-action",
        choices=("focus-vscode", "command", "print"),
        default=None,
        help="Action after confirmed person detection.",
    )
    parser.add_argument("--trigger-cmd", default=None, help="Command to run when --trigger-action command.")
    parser.add_argument("--show", action="store_true", default=None, help="Show debug camera window.")
    parser.add_argument("--motion-area-ratio", type=float, default=None)
    parser.add_argument("--force-yolo-interval", type=float, default=None)
    parser.add_argument("--required-hits", type=int, default=None)
    parser.add_argument("--cooldown-seconds", type=float, default=None)
    return parser.parse_args()


def load_config(path: str) -> dict:
    config = DEFAULT_CONFIG.copy()
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            raise ValueError(f"Config file must contain a JSON object: {path}")
        config.update(loaded)
    return config


def apply_cli_overrides(config: dict, args):
    option_names = (
        "source",
        "camera",
        "hikvision_ip",
        "hikvision_user",
        "hikvision_password",
        "hikvision_channel",
        "model",
        "device",
        "trigger_action",
        "trigger_cmd",
        "show",
        "motion_area_ratio",
        "force_yolo_interval",
        "required_hits",
        "cooldown_seconds",
    )
    for name in option_names:
        value = getattr(args, name)
        if value is not None:
            config[name] = value


def build_camera_source(config: dict):
    source = config["source"]
    if source is not None:
        return int(source) if isinstance(source, str) and source.isdigit() else source

    if config["hikvision_ip"]:
        if not config["hikvision_password"]:
            raise ValueError(
                "Hikvision password is required. Pass --hikvision-password or set HIKVISION_PASSWORD."
            )
        user = quote(config["hikvision_user"], safe="")
        password = quote(config["hikvision_password"], safe="")
        channel = config["hikvision_channel"]
        return f"rtsp://{user}:{password}@{config['hikvision_ip']}:554/Streaming/Channels/{channel}"

    return config["camera"]


def open_camera(source, config: dict):
    if isinstance(source, int):
        cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(source)
    else:
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            cap = cv2.VideoCapture(source)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, int(config["camera_width"]))
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(config["camera_height"]))
    cap.set(cv2.CAP_PROP_FPS, int(config["camera_fps"]))
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def preprocess_for_motion(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(gray, (21, 21), 0)


def has_motion(frame, state: DetectorState, config: dict) -> tuple[bool, float]:
    gray = preprocess_for_motion(frame)
    if state.prev_gray is None:
        state.prev_gray = gray
        return False, 0.0

    delta = cv2.absdiff(state.prev_gray, gray)
    _, thresh = cv2.threshold(delta, int(config["motion_threshold"]), 255, cv2.THRESH_BINARY)
    thresh = cv2.dilate(thresh, None, iterations=2)

    changed_ratio = cv2.countNonZero(thresh) / float(thresh.shape[0] * thresh.shape[1])
    state.prev_gray = gray
    return changed_ratio >= float(config["motion_area_ratio"]), changed_ratio


def detect_person(model: YOLO, frame, config: dict) -> bool:
    results = model.predict(
        source=frame,
        imgsz=int(config["img_size"]),
        conf=float(config["conf_threshold"]),
        classes=[PERSON_CLASS_ID],
        device=config["device"],
        verbose=False,
    )
    if not results:
        return False

    boxes = getattr(results[0], "boxes", None)
    return boxes is not None and len(boxes) > 0


def _get_process_image_name(pid: int) -> str:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""

    try:
        size = ctypes.wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return buffer.value
        return ""
    finally:
        kernel32.CloseHandle(handle)


def focus_vscode_window(maximize: bool = True) -> bool:
    if os.name != "nt":
        print("[trigger] focus-vscode is only implemented on Windows")
        return False

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    user32.GetForegroundWindow.restype = ctypes.wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(ctypes.wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = ctypes.wintypes.DWORD

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    target_hwnd = 0

    def enum_window(hwnd, _lparam):
        nonlocal target_hwnd
        if not user32.IsWindowVisible(hwnd):
            return True

        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        image_name = _get_process_image_name(pid.value).lower()
        if image_name.endswith("\\code.exe"):
            target_hwnd = int(hwnd)
            return False
        return True

    user32.EnumWindows(EnumWindowsProc(enum_window), 0)
    if not target_hwnd:
        print("[trigger] VS Code window not found")
        return False

    SW_RESTORE = 9
    SW_MAXIMIZE = 3
    user32.ShowWindow(target_hwnd, SW_MAXIMIZE if maximize else SW_RESTORE)

    foreground = user32.GetForegroundWindow()
    current_thread = kernel32.GetCurrentThreadId()
    foreground_thread = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    target_thread = user32.GetWindowThreadProcessId(target_hwnd, None)

    if foreground_thread:
        user32.AttachThreadInput(current_thread, foreground_thread, True)
    if target_thread:
        user32.AttachThreadInput(current_thread, target_thread, True)

    try:
        user32.BringWindowToTop(target_hwnd)
        user32.SetForegroundWindow(target_hwnd)
        user32.SetFocus(target_hwnd)
    finally:
        if target_thread:
            user32.AttachThreadInput(current_thread, target_thread, False)
        if foreground_thread:
            user32.AttachThreadInput(current_thread, foreground_thread, False)

    print("[trigger] focused VS Code")
    return True


def run_trigger_action(action: str, command: str, config: dict):
    if action == "focus-vscode":
        focus_vscode_window(bool(config.get("focus_maximize", True)))
        return

    if action == "print":
        print("[trigger] person confirmed")
        return

    if not command:
        print("[trigger] person confirmed; --trigger-cmd is empty")
        return

    print(f"[trigger] running command: {command}")
    subprocess.Popen(command, shell=True)


def main():
    args = parse_args()
    config = load_config(args.config)
    apply_cli_overrides(config, args)

    model = YOLO(config["model"])
    source = build_camera_source(config)
    cap = open_camera(source, config)

    if not cap.isOpened():
        source_desc = source if isinstance(source, int) else "RTSP camera source"
        raise RuntimeError(f"Failed to open {source_desc}")

    state = DetectorState()
    print(
        "Started: motion gated YOLO person detector "
        f"(source={'local camera ' + str(source) if isinstance(source, int) else 'rtsp'}, "
        f"model={config['model']}, show={config['show']})"
    )

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue

            now = time.monotonic()
            motion = False
            changed_ratio = 0.0

            if now - state.last_motion_check >= float(config["motion_check_interval"]):
                motion, changed_ratio = has_motion(frame, state, config)
                state.last_motion_check = now

            force_check = now - state.last_yolo_check >= float(config["force_yolo_interval"])
            motion_check = motion and now - state.last_yolo_check >= float(config["yolo_min_interval"])

            if force_check or motion_check:
                state.last_yolo_check = now
                person_found = detect_person(model, frame, config)

                if person_found:
                    state.consecutive_hits += 1
                    print(
                        f"[yolo] person hit {state.consecutive_hits}/{config['required_hits']} "
                        f"(motion={motion}, changed={changed_ratio:.3f})"
                    )
                else:
                    state.consecutive_hits = 0
                    print(f"[yolo] no person (motion={motion}, changed={changed_ratio:.3f})")

                cooled_down = now - state.last_trigger >= float(config["cooldown_seconds"])
                if state.consecutive_hits >= int(config["required_hits"]) and cooled_down:
                    state.last_trigger = now
                    state.consecutive_hits = 0
                    run_trigger_action(config["trigger_action"], config["trigger_cmd"], config)

            if config["show"]:
                cv2.imshow("motion_yolo_person", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            else:
                time.sleep(0.005)

    except KeyboardInterrupt:
        print("Stopped by user.")
    finally:
        cap.release()
        if config["show"]:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
