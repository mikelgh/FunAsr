# 快速入门指南

## 5 分钟快速上手

### 步骤 1: 安装 uv

打开终端（PowerShell 或 CMD）：

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

安装完成后，重启终端。

### 步骤 2: 安装项目

```bash
# 进入项目目录
cd c:\DevOps\FunAsr

# 创建虚拟环境
uv venv

# 安装依赖
uv pip install -e .
```

### 步骤 3: 准备音频文件

将你的 MP3 文件放在项目目录下，例如：
```
c:\DevOps\FunAsr\my_audiobook.mp3
```

### 步骤 4: 开始转写

**方法 1: 使用运行脚本（推荐）**
```powershell
.\run.bat my_audiobook.mp3
```

**方法 2: 直接运行**
```powershell
python audiobook_transcriber.py my_audiobook.mp3
```

### 步骤 5: 查看结果

转写完成后，会生成 `my_audiobook.txt` 文件：

```
有声书转写结果
生成时间: 2026-06-04 10:30:00
================================================================================

[00:00] [说话人0] 第一章：开始的故事。

[05:00] [说话人0] 从前有座山，山里有座庙。

[10:00] [说话人1] 庙里有个老和尚在讲故事。
```

## 常见问题

### Q: 没有 GPU 能用吗？

**A:** 可以！编辑 `config.yaml`，修改：
```yaml
model:
  device: "cpu"
  name: "SenseVoiceSmall"  # 这个模型 CPU 上也能跑
```

### Q: 处理速度怎么样？

**A:** 
- GPU (RTX 3060+): 10 分钟音频约 5-10 秒
- CPU (i7): 10 分钟音频约 35 秒

### Q: 支持哪些格式？

**A:** 支持 MP3、WAV、FLAC、M4A 等常见音频格式。

### Q: 如何批量处理？

**A:** 
```powershell
python audiobook_transcriber.py --batch .\audiobooks\
```

### Q: 如何生成 SRT 字幕？

**A:** 编辑 `config.yaml`：
```yaml
output:
  format: "srt"
```

## 下一步

- 📖 查看完整的 [README.md](README.md)
- ⚙️ 编辑 [config.yaml](config.yaml) 自定义配置
- 🎯 尝试不同的模型（SenseVoice、Fun-ASR-Nano）

## 获取帮助

遇到问题？查看：
- [FunASR 官方文档](https://github.com/modelscope/FunASR)
- 日志文件: `transcription.log`

---

**开始你的有声书转文字之旅吧！** 🚀
