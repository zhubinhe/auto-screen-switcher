# 运动门控 YOLO 人体检测

这是一个轻量级后台人体检测脚本，支持本地摄像头和海康 RTSP 摄像头。

它不是每一帧都跑 YOLO，而是先用 OpenCV 做很便宜的画面运动检测。只有画面有明显变化，或者到了定时兜底检测时间，才会调用 YOLO 做人体识别。这样后台常驻时 CPU/GPU 占用会低很多，同时反应速度也还可以。

## 功能

- 支持本地 USB 摄像头。
- 支持 RTSP 摄像头。
- 支持根据海康摄像头 IP、用户名、密码、通道号自动拼 RTSP 地址。
- 使用 YOLO11 nano 模型 `yolo11n.pt` 检测人体。
- 使用“运动检测门控”降低空闲时的 CPU/GPU 占用。
- 检测到人后可以触发动作：
  - Windows 下聚焦 VS Code 窗口
  - 执行自定义命令
  - 只打印提示
- 可以无窗口后台运行，也可以打开调试画面。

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

## 配置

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
python motion_yolo_person.py --hikvision-ip 192.168.1.100 --hikvision-user admin --hikvision-password YOUR_PASSWORD
python motion_yolo_person.py --source 0 --trigger-action print
python motion_yolo_person.py --trigger-action command --trigger-cmd "echo person_detected"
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
基于 OpenCV 运动检测门控的轻量级 YOLO 人体检测脚本，支持本地摄像头和 RTSP 摄像头，适合低占用后台运行。
```
