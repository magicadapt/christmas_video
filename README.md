# Python 圣诞快乐动画生成器

用 Python 从零生成一支带配乐的圣诞动画：雪夜村庄、圣诞树、礼物、小孩、小狗、小兔，以及乘着雪橇从天空中飞过的圣诞老人和驯鹿。

项目不依赖第三方图片、视频或音频素材。所有画面由 Pillow 逐帧绘制，配乐由 NumPy 合成，最后通过管道交给 ffmpeg 编码为 MP4。

![圣诞快乐动画海报](./merry_christmas_poster.png)

## 成片信息

| 项目 | 参数 |
| --- | --- |
| 分辨率 | 1280 × 720 |
| 帧率 | 30 fps |
| 时长 | 14.6 秒 |
| 视频编码 | H.264 / yuv420p |
| 音频编码 | AAC，44.1 kHz，双声道 |
| 节拍速度 | 132 BPM |
| 文件大小 | 约 5.1 MB |

- [查看或下载成片 `merry_christmas.mp4`](./merry_christmas.mp4)
- [查看或下载独立音轨 `merry_christmas.wav`](./merry_christmas.wav)
- [查看海报帧 `merry_christmas_poster.png`](./merry_christmas_poster.png)
- [查看关键帧联系表 `merry_christmas_contact_sheet.png`](./merry_christmas_contact_sheet.png)
[](./wechat_article.md)

![关键帧联系表](./merry_christmas_contact_sheet.png)

## 功能特点

- 程序化绘制完整圣诞场景，不需要剪辑软件
- 使用透明前景层实现雪橇从圣诞树后方飞过
- 圣诞老人、雪橇、两只驯鹿、小孩、小狗和小兔均有独立动画
- 树顶星星、彩灯、星星和远近两层雪花持续运动
- 角色动作跟随 132 BPM 音乐节拍
- NumPy 合成钟琴旋律、雪橇铃、和弦与低音
- 使用 2 倍超采样和 LANCZOS 缩放实现抗锯齿
- 每帧 RGB 数据直接送入 ffmpeg，不生成大量临时图片
- 自动导出视频、海报帧和独立 WAV 音轨

## 环境要求

- Python 3.10 或更新版本
- Pillow 10.0 或更新版本
- NumPy 1.26 或更新版本
- ffmpeg，需要能够直接通过命令行运行

本项目已在以下环境中测试：

```text
Python 3.13
Pillow 12.2.0
NumPy 2.2.6
ffmpeg 9.1
macOS
```

Python 依赖记录在 [`requirements.txt`](./requirements.txt) 中。ffmpeg 是系统工具，不能通过 `pip install` 安装。

## 快速开始

### 1. 进入项目目录

下载或克隆仓库后，进入包含 `make_christmas_video.py` 的目录：

```bash
cd christmas_video
```

如果已经将该目录作为仓库根目录，可以跳过这一步。

### 2. 创建虚拟环境

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell：

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. 安装 Python 依赖

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. 安装 ffmpeg

macOS，使用 Homebrew：

```bash
brew install ffmpeg
```

Ubuntu / Debian：

```bash
sudo apt update
sudo apt install -y ffmpeg
```

Windows，可以使用 winget：

```powershell
winget install Gyan.FFmpeg
```

安装完成后重新打开终端，并确认 ffmpeg 可用：

```bash
ffmpeg -version
```

### 5. 生成视频

```bash
python make_christmas_video.py
```

终端会依次显示配乐生成、场景构建和视频渲染进度：

```text
Building Christmas soundtrack...
Building layered winter scene...
Rendering video...
Saved video: merry_christmas.mp4
Saved poster: merry_christmas_poster.png
Saved soundtrack: merry_christmas.wav
```

渲染时间取决于 CPU 性能、分辨率、超采样倍数和视频时长。当前 1280 × 720 版本在普通 Mac 上通常几十秒可以完成。

## 输出文件

运行脚本后会在当前目录生成：

| 文件 | 内容 |
| --- | --- |
| `merry_christmas.mp4` | 完整视频，包含 H.264 画面和 AAC 音轨 |
| `merry_christmas.wav` | 独立双声道配乐 |
| `merry_christmas_poster.png` | 第 8.2 秒的高清海报帧 |

## 参数调整

主要参数位于 `make_christmas_video.py` 顶部：

```python
WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION = 14.6
BPM = 132.0
SUPERSAMPLE = 2
```

常用修改方式：

| 需求 | 修改位置 |
| --- | --- |
| 改成竖屏 1080 × 1920 | 修改 `WIDTH`、`HEIGHT`，并调整各元素坐标 |
| 提高清晰度 | 将画布改为 1920 × 1080 |
| 让边缘更平滑 | 保持或提高 `SUPERSAMPLE`，建议使用 2 |
| 调整动画长度 | 修改 `DURATION`，同时检查画面运动与音乐长度 |
| 调整音乐速度 | 修改 `BPM`，角色动作会自动跟随节拍 |
| 修改输出文件名 | 修改 `VIDEO_PATH`、`AUDIO_PATH`、`POSTER_PATH` |
| 修改祝福语 | 搜索 `圣诞快乐`，替换前景层中的文字 |

### 调整输出时长

音轨长度由 `DURATION` 决定，淡出时间写在 `render_video()` 的 ffmpeg 参数中。如果大幅修改视频时长，建议同步调整：

```python
"fade=t=in:st=0:d=0.35,fade=t=out:st=13.72:d=0.88"
```

其中 `st=13.72` 是开始淡出的时间，`d=0.88` 是淡出持续时间。

## 字体说明

脚本默认使用 macOS 系统字体：

```python
FONT_CN = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_CN_FALLBACK = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_LATIN = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
```

macOS 通常可以直接运行。

如果在 Windows 或 Linux 上使用，请把这三个路径改成系统中文字体和英文字体的实际路径。也可以将字体文件放到项目目录，并改成相对路径，例如：

```python
FONT_CN = "./fonts/NotoSansCJKsc-Bold.otf"
FONT_CN_FALLBACK = "./fonts/NotoSansCJKsc-Regular.otf"
FONT_LATIN = "./fonts/ArialRounded.ttf"
```

字体文件需要读者自行准备，项目不随代码分发系统字体。

## 项目结构

```text
christmas_video/
├── README.md
├── requirements.txt
├── make_christmas_video.py
├── merry_christmas.mp4
├── merry_christmas.wav
├── merry_christmas_poster.png
└── merry_christmas_contact_sheet.png
```

`make_christmas_video.py` 的主要模块：

```text
基础绘图函数
├── 雪夜背景与村庄
├── 圣诞树、礼物和中文标题
├── 星星、远近雪花
├── 驯鹿、雪橇和圣诞老人
├── 树灯、小孩、小狗和小兔
├── 逐帧渲染与 ffmpeg 管道
├── 钟琴、雪橇铃、和弦和低音合成
├── 混音、淡入淡出与 WAV 导出
└── 主流程
```

## 工作原理

每一帧都按照当前时间 `t` 独立计算，不依赖上一帧状态：

```text
当前时间 t
→ 计算雪花、星星、角色和雪橇位置
→ 绘制雪夜背景
→ 绘制远处雪花和圣诞老人雪橇
→ 合成透明前景层
→ 绘制动态树灯、小孩、小狗、小兔和近景雪花
→ 缩小到目标分辨率
→ 将 RGB 字节写入 ffmpeg 标准输入
```

视频部分主要由 Pillow 完成，渐变和音频部分使用 NumPy。ffmpeg 负责 H.264 视频编码、AAC 音频编码、淡入淡出和 MP4 封装。

## 配乐说明

配乐完全由 NumPy 合成，没有使用音频采样文件。旋律以公有领域的传统作品《Jingle Bells》为基础，叠加以下声部：

- 钟琴旋律
- 雪橇铃
- C、F、G 和弦铺底
- 低音
- 简单延迟回声

脚本在混音结束后会移除直流偏移、进行软限幅和归一化，避免削波。

## 常见问题

### `ffmpeg: command not found`

ffmpeg 尚未安装或没有加入 `PATH`。按照上文安装 ffmpeg，然后重新打开终端。

### `Broken pipe` 或 ffmpeg 异常退出

确认 Python 写入的帧尺寸、像素格式和 ffmpeg 参数一致。当前配置为：

```text
1280 × 720
rgb24
30 fps
```

如果修改了 `WIDTH` 或 `HEIGHT`，不需要额外修改 ffmpeg 参数，因为脚本会自动拼接新的尺寸。

### 中文标题显示成方框

当前字体不存在或不支持中文。将 `FONT_CN` 和 `FONT_CN_FALLBACK` 改为本机可用的简体中文字体路径。

### 渲染速度较慢

可以尝试以下方法：

1. 将 `SUPERSAMPLE` 从 `2` 改成 `1`
2. 保持 720p，不要先升到 1080p
3. 减少 `DURATION`
4. 关闭其他占用 CPU 的程序

### 想改成生日主题

保留背景层、透明前景层、节拍动画、音频合成和 ffmpeg 管道，替换树、人物、文字和旋律即可。框架本身不限于圣诞节。

## 素材与版权

- 画面全部由 Python 程序生成，不依赖第三方图片或视频素材。
- 配乐由 NumPy 合成，旋律基础《Jingle Bells》属于公有领域传统作品。
- 中文和英文字体来自操作系统，项目不附带字体文件。

如果这个项目对你有帮助，欢迎在 GitHub 上 Star 或分享给更多喜欢用代码做创意项目的朋友。

