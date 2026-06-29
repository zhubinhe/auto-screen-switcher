# 来人自动切屏助手

一个基于摄像头和 YOLO 的轻量级“来人检测 + 自动操作”工具。

它可以在后台盯着本地摄像头或 RTSP 摄像头，检测到有人进入画面后，自动执行预设动作，例如聚焦 VS Code、打开办公页面、运行脚本或打印提示。核心思路是先用 OpenCV 做低成本运动检测，只有画面有明显变化时才调用 YOLO 识别人，所以后台常驻时不会一直吃 CPU/GPU。

这个项目适合用来做桌面自动化、来人提醒、无人值守检测，也可以作为一个轻量级摄像头 AI 触发器。

## 项目亮点

- 检测到有人靠近后，自动触发电脑操作。
- 默认支持 Windows 下自动聚焦 VS Code 窗口。
- 可以改成打开网页、切换办公页面、执行任意命令或脚本。
- 支持本地 USB 摄像头和 RTSP 网络摄像头。
- 支持海康摄像头 IP、账号、密码、通道号配置。
- 使用 YOLO11 nano 模型 `yolo11n.pt` 做人体检测。
- 使用 OpenCV 运动检测做门控，空闲时不会持续满负载跑 YOLO。
- 支持无窗口后台运行，也支持打开调试画面。

## 它能做什么

典型用法：

- 有人进入摄像头画面时，自动切回工作窗口。
- 有人经过时，自动执行一个命令。
- 作为摄像头 AI 触发器，检测到人后调用其他程序。
- 后台低占用运行，不需要一直开着检测窗口。

默认脚本里已经实现了 `focus-vscode`，检测到人后会尝试把 VS Code 窗口置顶并最大化。你也可以把触发方式改成 `command`，让它执行任意命令，例如打开浏览器、打开办公系统、运行 bat 脚本等。

## 文件说明

```text
motion_yolo_person.py            主程序
motion_yolo_person_config.json   示例配置文件
run_motion_yolo_person.bat       Windows 启动脚本
yolo11n.pt                       YOLO11 nano 模型文件
requirements.txt                 测试过的 Python 依赖版本
```

## 测试环境

```text
Python          3.10.16
ultralytics     8.3.146
opencv-python   4.11.0.86
torch           2.0.0
numpy           1.26.4
```

推荐在 Windows 上运行，因为默认的 `focus-vscode` 触发动作使用了 Windows API。人体检测本身不强依赖 Windows，如果把触发动作改成 `print` 或 `command`，其他系统也可以尝试运行。

## 安装依赖

建议新建虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

如果要用 GPU，需要安装和自己 CUDA 驱动匹配的 PyTorch 版本。只用 CPU 也能跑，但 YOLO 推理会慢一些。

## 配置摄像头

编辑 `motion_yolo_person_config.json`。

使用本地摄像头：

```json
{
  "source": null,
  "camera": 0,
  "trigger_action": "print"
}
```

使用海康 RTSP 摄像头：

```json
{
  "source": null,
  "hikvision_ip": "192.168.1.100",
  "hikvision_user": "your_user",
  "hikvision_password": "your_password",
  "hikvision_channel": "102"
}
```

一般情况下：

- `101` 是主码流，清晰但更吃性能。
- `102` 是子码流，分辨率更低，更适合后台低占用运行。

不要把真实摄像头密码提交到 GitHub。可以复制一份本地私有配置，例如 `motion_yolo_person_config.local.json`，然后运行时通过 `--config` 指定它。

## 配置触发动作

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

检测到人后执行命令：

```json
{
  "trigger_action": "command",
  "trigger_cmd": "start https://www.office.com"
}
```

也可以执行本地 bat 脚本：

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

也可以直接用命令行覆盖配置：

```powershell
python motion_yolo_person.py --source 0 --trigger-action print
python motion_yolo_person.py --hikvision-ip 192.168.1.100 --hikvision-user admin --hikvision-password YOUR_PASSWORD
python motion_yolo_person.py --trigger-action command --trigger-cmd "start https://www.office.com"
```

## 性能说明

主要性能参数：

- `camera_width`、`camera_height`：摄像头输入分辨率，越低越省性能。
- `hikvision_channel`：海康摄像头建议用 `102` 子码流。
- `img_size`：YOLO 推理图片尺寸，越低越快。
- `motion_area_ratio`：画面变化比例阈值，越高越不容易触发 YOLO。
- `force_yolo_interval`：定时兜底检测间隔，越大越省性能。
- `cooldown_seconds`：触发冷却时间，避免一直重复触发。

默认配置偏向后台轻量运行：输入分辨率 320x240，YOLO 图片尺寸 320，每 0.1 秒做一次运动检测，每 5 秒做一次兜底 YOLO 检测。

## GitHub 仓库简介

推荐仓库描述：

```text
摄像头检测到有人靠近后自动切换办公窗口的桌面小工具，基于 OpenCV 运动门控和 YOLO 人体检测，后台运行低占用。
```
