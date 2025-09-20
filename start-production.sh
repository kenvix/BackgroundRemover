#!/bin/bash

# Background Remover FastAPI Server 生产环境启动脚本

echo "🚀 启动背景移除 FastAPI 服务器 (生产模式)"
echo "========================================="

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未找到，请先安装 Python3"
    exit 1
fi

# 检查依赖
echo "📦 检查依赖..."
if ! python3 -c "import fastapi, uvicorn, torch, transformers, PIL" 2>/dev/null; then
    echo "⚠️ 缺少依赖，正在安装..."
    pip3 install -r requirements.txt
fi

# 设置默认环境变量
export HOST=${HOST:-"0.0.0.0"}
export PORT=${PORT:-30006}
export WORKERS=${WORKERS:-4}
export LOG_LEVEL=${LOG_LEVEL:-"info"}
export MODEL_TYPE=${MODEL_TYPE:-"rmbg"}
export MODEL_NAME=${MODEL_NAME:-"briaai/RMBG-2.0"}

echo "🔧 配置信息:"
echo "  服务地址: $HOST:$PORT"
echo "  工作进程: $WORKERS"
echo "  日志级别: $LOG_LEVEL"
echo "  模型类型: $MODEL_TYPE"
echo "  模型名称: $MODEL_NAME"
echo "  离线模式: ${TRANSFORMERS_OFFLINE:-0}"

# 检查 CUDA 支持
if python3 -c "import torch; print('✅ CUDA可用:', torch.cuda.is_available())" 2>/dev/null; then
    :
else
    echo "⚠️ CUDA 不可用，将使用 CPU 模式"
fi

echo "========================================="
echo "🌐 Web 界面: http://$HOST:$PORT"
echo "📚 API 文档: http://$HOST:$PORT/docs"
echo "📖 ReDoc 文档: http://$HOST:$PORT/redoc"
echo "❤️ 健康检查: http://$HOST:$PORT/health"
echo "📋 服务信息: http://$HOST:$PORT/info"
echo "🔧 OpenAPI: http://$HOST:$PORT/openapi.json"
echo "========================================="

# 使用 Uvicorn 启动生产服务器
echo "🎬 启动生产服务器 (Uvicorn)..."
exec uvicorn server:app \
    --host $HOST \
    --port $PORT \
    --workers $WORKERS \
    --log-level $LOG_LEVEL \
    --access-log \
    --no-use-colors \
    --loop uvloop \
    --http httptools