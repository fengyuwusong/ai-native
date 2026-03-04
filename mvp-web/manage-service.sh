#!/bin/bash
# AI Native Workflow MVP Web Service 管理脚本
# 用法: ./manage-service.sh [start|stop|restart|status|enable|disable|logs]

set -e

SERVICE_NAME="ai-workflow-mvp"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
SOURCE_FILE="$(dirname "$0")/${SERVICE_NAME}.service"
PROJECT_DIR="$(dirname "$0")"

case "$1" in
    install)
        echo "📦 安装 systemd 服务..."
        sudo cp "$SOURCE_FILE" "$SERVICE_FILE"
        sudo systemctl daemon-reload
        echo "✅ 服务安装完成"
        ;;
    
    uninstall)
        echo "🗑️  卸载 systemd 服务..."
        sudo systemctl stop "$SERVICE_NAME" 2>/dev/null || true
        sudo systemctl disable "$SERVICE_NAME" 2>/dev/null || true
        sudo rm -f "$SERVICE_FILE"
        sudo systemctl daemon-reload
        echo "✅ 服务已卸载"
        ;;
    
    start)
        echo "🚀 启动服务..."
        sudo systemctl start "$SERVICE_NAME"
        echo "✅ 服务已启动"
        sudo systemctl status "$SERVICE_NAME" --no-pager
        ;;
    
    stop)
        echo "🛑 停止服务..."
        sudo systemctl stop "$SERVICE_NAME"
        echo "✅ 服务已停止"
        ;;
    
    restart)
        echo "🔄 重启服务..."
        sudo systemctl restart "$SERVICE_NAME"
        echo "✅ 服务已重启"
        sudo systemctl status "$SERVICE_NAME" --no-pager
        ;;
    
    status)
        sudo systemctl status "$SERVICE_NAME" --no-pager
        ;;
    
    enable)
        echo "⚙️  设置开机自启..."
        sudo systemctl enable "$SERVICE_NAME"
        echo "✅ 已设置开机自启"
        ;;
    
    disable)
        echo "⚙️  取消开机自启..."
        sudo systemctl disable "$SERVICE_NAME"
        echo "✅ 已取消开机自启"
        ;;
    
    logs)
        echo "📋 显示日志 (Ctrl+C 退出)..."
        sudo journalctl -u "$SERVICE_NAME" -f --no-pager
        ;;
    
    logs-100)
        echo "📋 显示最近 100 行日志..."
        sudo journalctl -u "$SERVICE_NAME" -n 100 --no-pager
        ;;
    
    dev)
        echo "🔧 开发模式启动（非守护进程）..."
        cd "$PROJECT_DIR"
        python3 app.py
        ;;
    
    *)
        echo "AI Native Workflow MVP Web Service 管理脚本"
        echo ""
        echo "用法: $0 <命令>"
        echo ""
        echo "命令:"
        echo "  install     安装 systemd 服务"
        echo "  uninstall   卸载 systemd 服务"
        echo "  start       启动服务"
        echo "  stop        停止服务"
        echo "  restart     重启服务"
        echo "  status      查看服务状态"
        echo "  enable      设置开机自启"
        echo "  disable     取消开机自启"
        echo "  logs        实时查看日志"
        echo "  logs-100    查看最近 100 行日志"
        echo "  dev         开发模式启动（前台运行）"
        ;;
esac
