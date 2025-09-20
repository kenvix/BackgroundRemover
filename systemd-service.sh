#!/bin/bash

# Background Remover SystemD 服务管理脚本

SERVICE_NAME="background-remover.service"
PRODUCTION_SERVICE_NAME="background-remover-production.service"
SERVICE_FILE="$HOME/.config/systemd/user/$SERVICE_NAME"
PRODUCTION_SERVICE_FILE="$HOME/.config/systemd/user/$PRODUCTION_SERVICE_NAME"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🔧 Background Remover SystemD 服务管理"
echo "========================================"

# 创建 systemd 用户目录（如果不存在）
mkdir -p "$HOME/.config/systemd/user"

# 检查服务文件是否存在
check_service_files() {
    local mode="$1"
    if [[ "$mode" == "production" ]]; then
        if [[ ! -f "$SCRIPT_DIR/background-remover-production.service" ]]; then
            echo "❌ 生产环境服务模板未找到: $SCRIPT_DIR/background-remover-production.service"
            return 1
        fi
    else
        if [[ ! -f "$SERVICE_FILE" ]]; then
            echo "❌ 开发环境服务文件未找到: $SERVICE_FILE"
            return 1
        fi
    fi
    return 0
}

determine_mode() {
    local mode=""
    for arg in "$@"; do
        case "$arg" in
            --production)
                mode="production"
                ;;
            --dev)
                mode="dev"
                ;;
        esac
    done
    
    if [[ -z "$mode" ]]; then
        # 检查当前运行的是哪个服务
        if systemctl --user is-active --quiet "$PRODUCTION_SERVICE_NAME"; then
            mode="production"
        elif systemctl --user is-active --quiet "$SERVICE_NAME"; then
            mode="dev"
        else
            # 默认使用生产环境
            mode="production"
        fi
    fi
    
    echo "$mode"
}

show_usage() {
    echo "用法: $0 [命令] [选项]"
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
    echo "  switch     - 切换服务模式"
    echo ""
    echo "选项:"
    echo "  --production  - 使用生产环境模式 (Gunicorn)"
    echo "  --dev         - 使用开发环境模式 (Flask dev server)"
    echo ""
    echo "示例:"
    echo "  $0 install --production    # 安装生产环境服务"
    echo "  $0 install --dev           # 安装开发环境服务"
    echo "  $0 switch --production     # 切换到生产环境"
    echo ""
}

install_service() {
    local mode=$(determine_mode "$@")
    echo "📦 安装 Background Remover 服务 ($mode 模式)..."
    
    if ! check_service_files "$mode"; then
        exit 1
    fi
    
    local current_service=""
    local target_file=""
    
    if [[ "$mode" == "production" ]]; then
        current_service="$PRODUCTION_SERVICE_NAME"
        target_file="$PRODUCTION_SERVICE_FILE"
        # 复制生产环境服务文件
        cp "$SCRIPT_DIR/background-remover-production.service" "$target_file"
        echo "✅ 已安装生产环境服务配置"
    else
        current_service="$SERVICE_NAME"
        target_file="$SERVICE_FILE"
        echo "✅ 使用现有开发环境服务配置"
    fi
    
    # 停止并禁用其他模式的服务
    if [[ "$mode" == "production" ]]; then
        systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
        systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
    else
        systemctl --user stop "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
        systemctl --user disable "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    fi
    
    # 重新加载 systemd 配置
    systemctl --user daemon-reload
    
    # 启用服务（开机自启）
    systemctl --user enable "$current_service"
    
    # 启动服务
    systemctl --user start "$current_service"
    
    # 启用 lingering（允许用户服务在用户未登录时运行）
    sudo loginctl enable-linger "$USER"
    
    echo "✅ 服务安装完成！"
    echo ""
    echo "服务状态:"
    systemctl --user status "$current_service" --no-pager
    echo ""
    echo "🌐 服务地址: http://localhost:30006"
    echo "❤️ 健康检查: http://localhost:30006/health"
}

switch_service() {
    local mode=$(determine_mode "$@")
    echo "🔄 切换到 $mode 模式..."
    
    if ! check_service_files "$mode"; then
        exit 1
    fi
    
    # 停止当前所有服务
    systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user stop "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    
    # 禁用当前所有服务
    systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user disable "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    
    # 安装新模式
    install_service "$@"
}

get_active_service() {
    if systemctl --user is-active --quiet "$PRODUCTION_SERVICE_NAME"; then
        echo "$PRODUCTION_SERVICE_NAME"
    elif systemctl --user is-active --quiet "$SERVICE_NAME"; then
        echo "$SERVICE_NAME"
    else
        echo ""
    fi
}

start_service() {
    local active_service=$(get_active_service)
    if [[ -n "$active_service" ]]; then
        echo "🚀 启动服务 ($active_service)..."
        systemctl --user start "$active_service"
    else
        # 尝试启动生产环境服务
        if [[ -f "$PRODUCTION_SERVICE_FILE" ]]; then
            echo "🚀 启动生产环境服务..."
            systemctl --user start "$PRODUCTION_SERVICE_NAME"
        else
            echo "🚀 启动开发环境服务..."
            systemctl --user start "$SERVICE_NAME"
        fi
    fi
    echo "✅ 服务已启动"
}

stop_service() {
    echo "⏹️ 停止服务..."
    systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user stop "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    echo "✅ 服务已停止"
}

restart_service() {
    local active_service=$(get_active_service)
    if [[ -n "$active_service" ]]; then
        echo "🔄 重启服务 ($active_service)..."
        systemctl --user restart "$active_service"
    else
        echo "⚠️ 没有活动的服务，尝试启动..."
        start_service
        return
    fi
    echo "✅ 服务已重启"
}

show_status() {
    echo "📊 服务状态:"
    echo ""
    echo "=== 开发环境服务 ==="
    systemctl --user status "$SERVICE_NAME" --no-pager 2>/dev/null || echo "未安装或未运行"
    echo ""
    echo "=== 生产环境服务 ==="
    systemctl --user status "$PRODUCTION_SERVICE_NAME" --no-pager 2>/dev/null || echo "未安装或未运行"
}

show_logs() {
    local active_service=$(get_active_service)
    if [[ -n "$active_service" ]]; then
        echo "📜 服务日志 ($active_service):"
        echo "按 Ctrl+C 退出日志查看"
        journalctl --user -u "$active_service" -f
    else
        echo "❌ 没有活动的服务"
    fi
}

enable_service() {
    echo "⚡ 启用开机自启..."
    local active_service=$(get_active_service)
    if [[ -n "$active_service" ]]; then
        systemctl --user enable "$active_service"
        sudo loginctl enable-linger "$USER"
        echo "✅ 开机自启已启用 ($active_service)"
    else
        echo "❌ 没有活动的服务"
    fi
}

disable_service() {
    echo "⏸️ 禁用开机自启..."
    systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user disable "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    echo "✅ 开机自启已禁用"
}

uninstall_service() {
    echo "🗑️ 卸载服务..."
    
    # 停止服务
    systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user stop "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    
    # 禁用服务
    systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
    systemctl --user disable "$PRODUCTION_SERVICE_NAME" 2>/dev/null || true
    
    # 重新加载配置
    systemctl --user daemon-reload
    
    echo "✅ 服务已卸载"
    echo "注意: 服务文件仍然存在，如需完全删除请手动删除。"
}

reload_service() {
    echo "🔄 重新加载服务配置..."
    systemctl --user daemon-reload
    local active_service=$(get_active_service)
    if [[ -n "$active_service" ]]; then
        systemctl --user restart "$active_service"
        echo "✅ 配置已重新加载 ($active_service)"
    else
        echo "✅ 配置已重新加载"
    fi
}

# 主逻辑
case "${1:-}" in
    install)
        install_service "$@"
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
    switch)
        switch_service "$@"
        ;;
    *)
        show_usage
        exit 1
        ;;
esac