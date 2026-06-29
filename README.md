# 来人自动切屏助手

基于摄像头和 YOLO 的轻量级「来人检测 + 自动操作」工具。

程序可以在后台监听本地摄像头或 RTSP 摄像头。当检测到有人进入画面后，自动执行预设动作，例如聚焦 VS Code、打开办公页面、运行脚本或执行任意命令。

它不会每一帧都跑 YOLO，而是先用 OpenCV 做低成本运动检测。只有画面出现明显变化，或者到达定时兜底检测时间，才会调用 YOLO 做人体识别。这样后台常驻时不会持续占用大量 CPU/GPU，同时还能保持比较快的响应。

## 适合场景

- 有人靠近电脑时，自动切回办公页面。
- 有人进入摄像头画面时，自动聚焦指定工作窗口。
- 检测到人后自动执行脚本、打开网页或调用其他程序。
- 作为一个轻量级摄像头 AI 触发器，接入自己的自动化流程。
- 后台低占用运行，不需要一直开着检测窗口。

## 功能特点

- 支持本地 USB 摄像头。
- 支持 RTSP 网络摄像头。
- 支持海康摄像头 IP、账号、密码、通道号配置。
- 使用 YOLO11 nano 模型 `yolo11n.pt` 做人体检测。
- 使用 OpenCV 运动检测做门控，减少无效 YOLO 推理。
- 默认支持 Windows 下自动聚焦 VS Code 窗口。
- 支持执行自定义命令，例如打开办公网页或运行 bat 脚本。
- 支持无窗口后台运行，也支持打开调试画面。

## 文件说明

```text
motion_yolo_person.py            主程序
motion_yolo_person_config.json   配置文件
run_motion_yolo_person.bat       Windows 启动脚本
yolo11n.pt                       YOLO11 nano 模型文件
requirements.txt                 Python 依赖版本
```

## 环境版本

```text
Python          3.10.16
ultralytics     8.3.146
opencv-python   4.11.0.86
torch           2.0.0
numpy           1.26.4
```

推荐在 Windows 上运行，因为默认的 `focus-vscode` 触发动作使用了 Windows API。人体检测本身不强依赖 Windows，如果把触发动作改成 `print` 或 `command`，其他系统也可以尝试运行。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

如果需要 GPU 加速，请根据自己的 CUDA 版本安装匹配的 PyTorch。CPU 也可以运行，但 YOLO 推理速度会慢一些。

## 摄像头配置

编辑 `motion_yolo_person_config.json`。

本地摄像头示例：

```json
{
  "source": null,
  "camera": 0,
  "trigger_action": "print"
}
```

海康 RTSP 摄像头示例：

```json
{
  "source": null,
  "hikvision_ip": "192.168.1.100",
  "hikvision_user": "your_user",
  "hikvision_password": "your_password",
  "hikvision_channel": "102"
}
```

一般情况下，`101` 是主码流，画面更清晰但更吃性能；`102` 是子码流，分辨率更低，更适合后台低占用运行。

## 触发动作配置

只打印提示：

```json
{
  "trigger_action": "print"
}
```

检测到人后聚焦 VS Code：

```json
{
  "trigger_action": "focus-vscode",
  "focus_maximize": true
}
```

检测到人后打开办公网页：

```json
{
  "trigger_action": "command",
  "trigger_cmd": "start https://www.office.com"
}
```

检测到人后执行本地脚本：

```json
{
  "trigger_action": "command",
  "trigger_cmd": "D:\\tools\\open_work_page.bat"
}
```

## 运行

命令行运行：

```powershell
python motion_yolo_person.py --config motion_yolo_person_config.json
```

或者双击：

```text
run_motion_yolo_person.bat
```

命令行覆盖配置：

```powershell
python motion_yolo_person.py --source 0 --trigger-action print
python motion_yolo_person.py --hikvision-ip 192.168.1.100 --hikvision-user admin --hikvision-password YOUR_PASSWORD
python motion_yolo_person.py --trigger-action command --trigger-cmd "start https://www.office.com"
```

## 性能参数

- `camera_width`、`camera_height`：摄像头输入分辨率，越低越省性能。
- `hikvision_channel`：海康摄像头建议用 `102` 子码流。
- `img_size`：YOLO 推理图片尺寸，越低越快。
- `motion_area_ratio`：画面变化比例阈值，越高越不容易触发 YOLO。
- `force_yolo_interval`：定时兜底检测间隔，越大越省性能。
- `cooldown_seconds`：触发冷却时间，避免一直重复触发。

默认配置偏向后台轻量运行：输入分辨率 320x240，YOLO 图片尺寸 320，每 0.1 秒做一次运动检测，每 5 秒做一次兜底 YOLO 检测。
