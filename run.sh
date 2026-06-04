#!/bin/bash
# ========================================
# 有声书 MP3 转文字 - Linux/macOS 运行脚本
# ========================================

echo ""
echo "========================================"
echo "  有声书 MP3 转文字工具"
echo "  基于 FunASR"
echo "========================================"
echo ""

# 检查 uv 是否安装
if ! command -v uv &> /dev/null; then
    echo "[错误] 未检测到 uv，请先安装 uv:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "[信息] 正在创建虚拟环境..."
    uv venv
    echo ""
fi

# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
echo "[信息] 检查并安装依赖..."
uv pip install -e . -q
echo ""

# 检查输入文件
if [ -z "$1" ]; then
    echo "[用法] ./run.sh <input.mp3> [output.txt]"
    echo ""
    echo "示例:"
    echo "  ./run.sh audiobook.mp3"
    echo "  ./run.sh audiobook.mp3 output.txt"
    echo ""
    exit 0
fi

INPUT_FILE="$1"
OUTPUT_FILE="$2"

# 检查输入文件是否存在
if [ ! -f "$INPUT_FILE" ]; then
    echo "[错误] 文件不存在: $INPUT_FILE"
    exit 1
fi

echo "[信息] 输入文件: $INPUT_FILE"
if [ -n "$OUTPUT_FILE" ]; then
    echo "[信息] 输出文件: $OUTPUT_FILE"
fi
echo ""

# 运行转写
echo "[信息] 开始转写..."
echo ""

if [ -z "$OUTPUT_FILE" ]; then
    python audiobook_transcriber.py "$INPUT_FILE"
else
    python audiobook_transcriber.py "$INPUT_FILE" -o "$OUTPUT_FILE"
fi

echo ""
echo "========================================"
echo "  转写完成！"
echo "========================================"
echo ""
