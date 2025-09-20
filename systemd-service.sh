#!/bin/bash

# Background Remover SystemD 服务管理脚本

SERVICE_NAME="background-remover.service"
SERVICE_FILE="$HOME/.config/systemd/user/$SERVICE_NAME"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🔧 Background Remover SystemD 服务管理"
echo "========================================"

# 创建 systemd 用户目录（如果不存在）
mkdir -p "$HOME/.config/systemd/user"

# 检查服务文件是否存在
if [[ ! -f "$SERVICE_FILE" ]]; then
    echo "❌ 服务文件不存在: $SERVICE_FILE"
    echo "请确保已正确创建 systemd 服务文件。"
    exit 1
fi

show_usage() {
    echo "用法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  install    - 安装并启用服务"
    echo "  start      - 启动服务"
    echo "  stop       - 停止服务"
    echo "  restart    - 重启服务"
    echo "  status     - 查看服务状态"
    echo "  logs       - 查看服务日志"
    echo "  enable     - 启用开机自启"
    echo "  disable    - 禁用开机自启"
    echo "  uninstall  - 卸载服务"
    echo "  reload     - 重新加载服务配置"
    echo ""
}

install_service() {
    echo "📦 安装 Background Remover 服务..."
    
    # 重新加载 systemd 配置
    systemctl --user daemon-reload
    
    # 启用服务（开机自启）
    systemctl --user enable "$SERVICE_NAME"
    
    # 启动服务
    systemctl --user start "$SERVICE_NAME"
    
    # 启用 lingering（允许用户服务在用户未登录时运行）
    sudo loginctl enable-linger "$USER"
    
    echo "✅ 服务安装完成！"
    echo ""
    echo "服务状态:"
    systemctl --user status "$SERVICE_NAME" --no-pager
    echo ""
    echo "🌐 服务地址: http://localhost:30006"
    echo "❤️ 健康检查: http://localhost:30006/health"
}

start_service() {
    echo "🚀 启动服务..."
    systemctl --user start "$SERVICE_NAME"
    echo "✅ 服务已启动"
}

stop_service() {
    echo "⏹️ 停止服务..."
    systemctl --user stop "$SERVICE_NAME"
    echo "✅ 服务已停止"
}

restart_service() {
    echo "🔄 重启服务..."
    systemctl --user restart "$SERVICE_NAME"
    echo "✅ 服务已重启"
}

show_status() {
    echo "📊 服务状态:"
    systemctl --user status "$SERVICE_NAME" --no-pager
}

show_logs() {
    echo "📜 服务日志:"
    echo "按 Ctrl+C 退出日志查看"
    journalctl --user -u "$SERVICE_NAME" -f
}

enable_service() {
    echo "⚡ 启用开机自启..."
    systemctl --user enable "$SERVICE_NAME"
    sudo loginctl enable-linger "$USER"
    echo "✅ 开机自启已启用"
}

disable_service() {
    echo "⏸️ 禁用开机自启..."
    systemctl --user disable "$SERVICE_NAME"
    echo "✅ 开机自启已禁用"
}

uninstall_service() {
    echo "🗑️ 卸载服务..."
    
    # 停止服务
    systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
    
    # 禁用服务
    systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
    
    # 重新加载配置
    systemctl --user daemon-reload
    
    echo "✅ 服务已卸载"
    echo "注意: 服务文件仍然存在于 $SERVICE_FILE"
    echo "如需完全删除，请手动删除该文件。"
}

reload_service() {
    echo "🔄 重新加载服务配置..."
    systemctl --user daemon-reload
    systemctl --user restart "$SERVICE_NAME"
    echo "✅ 配置已重新加载"
}

# 主逻辑
case "${1:-}" in
    install)
        install_service
        ;;
    start)
        start_service
        ;;
    stop)
        stop_service
        ;;
    restart)
        restart_service
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    enable)
        enable_service
        ;;
    disable)
        disable_service
        ;;
    uninstall)
        uninstall_service
        ;;
    reload)
        reload_service
        ;;
    *)
        show_usage
        exit 1
        ;;
esac