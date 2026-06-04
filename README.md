# 📚 有声书 MP3 转文字工具

基于阿里开源的 **FunASR** 框架，实现高效、准确的有声书转文字。比 Whisper 快 170 倍，支持说话人分离、情感识别、标点恢复。

## ✨ 核心特性

- 🚀 **超快速度**: GPU 上比 Whisper 快 170 倍，CPU 上也能 17 倍实时
- 🎯 **一次调用全搞定**: VAD 分段 + 语音识别 + 标点恢复 + 说话人标注
- 👥 **说话人分离**: 自动识别不同说话人并标注
- 📝 **智能标点**: 自动添加标点符号，输出可读性强的文本
- 🎭 **情感识别**: 可选支持情感分析（开心/悲伤/愤怒）
- 🔒 **本地运行**: 数据不出服务器，保护隐私
- 🆓 **完全免费**: MIT 开源协议

## 📦 环境准备

### 1. 安装 uv（Python 包管理器）

**Windows:**
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Linux/macOS:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 安装项目依赖

```bash
# 使用 uv 创建虚拟环境并安装依赖
uv venv
uv pip install -e .

# 如果使用 GPU，安装 CUDA 版本
uv pip install -e ".[gpu]" --extra-index-url https://download.pytorch.org/whl/cu118
```

### 3. 安装 ffmpeg（音频处理）

**Windows:**
```powershell
choco install ffmpeg
# 或
scoop install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

## 🚀 快速开始

### 基础用法

```bash
# 转写单个 MP3 文件
python audiobook_transcriber.py audiobook.mp3

# 指定输出文件
python audiobook_transcriber.py audiobook.mp3 -o output.txt

# 使用 CPU 运行
python audiobook_transcriber.py audiobook.mp3 --device cpu
```

### 批量处理

```bash
# 批量转写目录下所有 MP3 文件
python audiobook_transcriber.py --batch ./audiobooks/
```

### 使用配置文件

```bash
# 编辑 config.yaml 自定义参数
python audiobook_transcriber.py audiobook.mp3 -c config.yaml
```

## ⚙️ 配置说明

编辑 `config.yaml` 文件：

```yaml
model:
  # 选择模型（根据需求选择）
  name: "paraformer-zh"        # 中文生产级
  # name: "SenseVoiceSmall"    # 识别+情感+事件
  # name: "Fun-ASR-Nano"       # LLM-based，高精度
  
  device: "cuda"               # cuda (GPU) 或 cpu
  
audio:
  chunk_duration_ms: 600000    # 10分钟一个片段
  
output:
  format: "txt"                # txt, srt, json
  include_timestamps: true     # 包含时间戳
  include_speaker: true        # 包含说话人标签
```

## 📊 输出格式

### TXT 格式（默认）
```
有声书转写结果
生成时间: 2026-06-04 10:30:00
================================================================================

[00:00] [说话人0] 我们今天讨论一下 Q3 的计划。

[10:00] [说话人1] 好的，我有三个要点。

[20:00] [说话人0] 请讲，我们还有 30 分钟。
```

### SRT 字幕格式
```srt
1
00:00:00,000 --> 00:00:03,800
说话人0: 我们今天讨论一下 Q3 的计划。

2
00:00:04,200 --> 00:00:07,100
说话人1: 好的，我有三个要点。
```

### JSON 格式
```json
{
  "metadata": {
    "generated_at": "2026-06-04 10:30:00",
    "model": "paraformer-zh",
    "total_chunks": 10
  },
  "transcripts": [
    {
      "chunk_index": 0,
      "text": "我们今天讨论一下 Q3 的计划。",
      "speaker": "说话人0",
      "start_time_ms": 0,
      "end_time_ms": 3800
    }
  ]
}
```

## 🎯 模型选择指南

| 模型 | 特点 | 语言 | 速度 | 适用场景 |
|------|------|------|------|----------|
| **Paraformer-zh** | 中文生产级 | 中/英 | GPU 120x | 中文有声书（推荐） |
| **SenseVoice-Small** | 识别+情感+事件 | 中/英/日/韩/粤 | GPU 170x | 多语言+情感分析 |
| **Fun-ASR-Nano** | LLM-based 高精度 | 31种语言 | GPU 17x | 高精度要求 |

## 💡 使用示例

### 示例 1：中文有声书转写
```bash
python audiobook_transcriber.py novel.mp3 -o novel.txt
```

### 示例 2：带情感分析
修改 `config.yaml`:
```yaml
model:
  name: "SenseVoiceSmall"
```

### 示例 3：生成视频字幕
```yaml
output:
  format: "srt"
```
```bash
python audiobook_transcriber.py lecture.mp3 -o lecture.srt
```

### 示例 4：结构化数据导出
```yaml
output:
  format: "json"
```
```bash
python audiobook_transcriber.py meeting.mp3 -o meeting.json
```

## 🔧 故障排除

### 问题 1：内存不足
**解决方案**: 减小音频片段大小
```yaml
audio:
  chunk_duration_ms: 300000  # 改为 5 分钟
```

### 问题 2：CPU 运行太慢
**解决方案**: 使用更小的模型
```yaml
model:
  name: "SenseVoiceSmall"  # 速度最快
```

### 问题 3：识别准确率不高
**解决方案**: 添加热词
```yaml
advanced:
  hotword: "专业术语 人名 地名"
```

### 问题 4：GPU 内存不足
**解决方案**: 使用 CPU 或减小模型
```yaml
model:
  device: "cpu"
  name: "SenseVoiceSmall"
```

## 📈 性能参考

| 硬件 | 模型 | 音频长度 | 处理时间 | 实时倍率 |
|------|------|----------|----------|----------|
| RTX 4090 | SenseVoice | 10 分钟 | ~3.5 秒 | 170x |
| RTX 3060 | Paraformer | 10 分钟 | ~5 秒 | 120x |
| CPU (i7) | SenseVoice | 10 分钟 | ~35 秒 | 17x |

## 📁 项目结构

```
FunAsr/
├── audiobook_transcriber.py   # 主程序
├── config.yaml                # 配置文件
├── pyproject.toml             # uv 依赖配置
├── README.md                  # 说明文档
├── run_example.bat            # Windows 运行脚本
├── requirements.txt           # pip 依赖（备选）
└── examples/                  # 示例文件
    └── sample.mp3
```

## 🔗 相关链接

- [FunASR GitHub](https://github.com/modelscope/FunASR)
- [FunASR 文档](https://github.com/modelscope/FunASR#readme)
- [uv 文档](https://docs.astral.sh/uv/)

## 📝 许可证

本项目基于 MIT 协议开源，可自由使用和修改。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**享受高效的有声书转文字体验！** 🎉
