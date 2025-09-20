#!/bin/bash

# Background Remover 快速安装脚本

echo "🚀 Background Remover 快速安装"
echo "================================"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="$HOME/.config/systemd/user/background-remover.service"

# 检查是否已安装
if systemctl --user is-active --quiet background-remover.service; then
    echo "⚠️ 服务已在运行中"
    echo ""
    echo "当前状态:"
    systemctl --user status background-remover.service --no-pager
    echo ""
    echo "可用操作:"
    echo "  ./systemd-service.sh status    - 查看详细状态"
    echo "  ./systemd-service.sh restart   - 重启服务"
    echo "  ./systemd-service.sh logs      - 查看日志"
    echo "  ./systemd-service.sh stop      - 停止服务"
    exit 0
fi

echo "📋 检查环境..."

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未找到，请先安装 Python3"
    exit 1
fi
echo "✅ Python3 已安装"

# 检查依赖文件
if [[ ! -f "$SCRIPT_DIR/requirements.txt" ]]; then
    echo "❌ requirements.txt 未找到"
    exit 1
fi
echo "✅ 依赖文件存在"

# 检查启动脚本
if [[ ! -f "$SCRIPT_DIR/start.sh" ]]; then
    echo "❌ start.sh 未找到"
    exit 1
fi
echo "✅ 启动脚本存在"

# 检查服务管理脚本
if [[ ! -f "$SCRIPT_DIR/systemd-service.sh" ]]; then
    echo "❌ systemd-service.sh 未找到"
    exit 1
fi
echo "✅ 服务管理脚本存在"

# 安装 Python 依赖
echo ""
echo "📦 安装 Python 依赖..."
if ! python3 -c "import flask, torch, transformers, PIL" 2>/dev/null; then
    echo "正在安装依赖包..."
    pip3 install -r "$SCRIPT_DIR/requirements.txt"
    if [[ $? -ne 0 ]]; then
        echo "❌ 依赖安装失败"
        exit 1
    fi
    echo "✅ 依赖安装完成"
else
    echo "✅ 依赖已满足"
fi

# 检查 CUDA 支持
echo ""
echo "🔍 检查 CUDA 支持..."
if python3 -c "import torch; print('CUDA可用:', torch.cuda.is_available())" 2>/dev/null; then
    CUDA_STATUS=$(python3 -c "import torch; print(torch.cuda.is_available())" 2>/dev/null)
    if [[ "$CUDA_STATUS" == "True" ]]; then
        echo "✅ CUDA 加速可用"
    else
        echo "⚠️ CUDA 不可用，将使用 CPU 模式"
    fi
else
    echo "⚠️ 无法检查 CUDA 状态"
fi

# 安装 systemd 服务
echo ""
echo "🔧 安装 SystemD 服务..."

# 确保目录存在
mkdir -p "$HOME/.config/systemd/user"

# 检查服务文件是否存在
if [[ ! -f "$SERVICE_FILE" ]]; then
    echo "❌ SystemD 服务文件未找到: $SERVICE_FILE"
    echo "请确保服务文件已正确创建。"
    exit 1
fi

# 安装服务
"$SCRIPT_DIR/systemd-service.sh" install

if [[ $? -eq 0 ]]; then
    echo ""
    echo "🎉 安装完成！"
    echo "================================"
    echo "🌐 Web 界面: http://localhost:30006"
    echo "❤️ 健康检查: http://localhost:30006/health"
    echo "📚 API 信息: http://localhost:30006/info"
    echo ""
    echo "📋 常用管理命令:"
    echo "  ./systemd-service.sh status    - 查看服务状态"
    echo "  ./systemd-service.sh logs      - 查看服务日志"
    echo "  ./systemd-service.sh restart   - 重启服务"
    echo "  ./systemd-service.sh stop      - 停止服务"
    echo ""
    echo "🔄 服务已配置为开机自启动"
    echo "如需禁用开机自启: ./systemd-service.sh disable"
    echo ""
    
    # 等待服务启动
    echo "⏳ 等待服务启动..."
    sleep 5
    
    # 检查服务状态
    if systemctl --user is-active --quiet background-remover.service; then
        echo "✅ 服务启动成功！"
        echo ""
        echo "快速测试："
        echo "curl http://localhost:30006/health"
    else
        echo "⚠️ 服务可能仍在启动中，请稍后检查状态："
        echo "./systemd-service.sh status"
    fi
else
    echo "❌ 服务安装失败"
    exit 1
fi