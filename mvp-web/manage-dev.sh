#!/bin/bash
# AI Native Workflow MVP - 开发版和稳定版管理脚本

set -e

PROJECT_DIR="$(dirname "$0")"
cd "$PROJECT_DIR"

case "$1" in
    start-stable)
        echo "🚀 启动稳定版服务 (端口 40399, Mock 模式)..."
        export LLM_PROVIDER=mock
        export APP_PORT=40399
        nohup python3 app.py > logs/stable.log 2>&1 &
        echo $! > logs/stable.pid
        echo "✅ 稳定版服务已启动，PID: $(cat logs/stable.pid)"
        echo "📋 日志文件: logs/stable.log"
        echo "🌐 访问地址: http://localhost:40399"
        ;;

    stop-stable)
        echo "🛑 停止稳定版服务..."
        if [ -f logs/stable.pid ]; then
            pid=$(cat logs/stable.pid)
            kill $pid 2>/dev/null || true
            rm logs/stable.pid
            echo "✅ 稳定版服务已停止"
        else
            echo "⚠️ 稳定版服务未运行"
        fi
        ;;

    start-dev)
        echo "🔧 启动开发版服务 (端口 8080, 真实 LLM)..."
        mkdir -p logs
        nohup python3 app.py > logs/dev.log 2>&1 &
        echo $! > logs/dev.pid
        echo "✅ 开发版服务已启动，PID: $(cat logs/dev.pid)"
        echo "📋 日志文件: logs/dev.log"
        echo "🌐 访问地址: http://localhost:8080"
        echo "🤖 LLM Provider: ${LLM_PROVIDER:-glm}"
        ;;

    stop-dev)
        echo "🛑 停止开发版服务..."
        if [ -f logs/dev.pid ]; then
            pid=$(cat logs/dev.pid)
            kill $pid 2>/dev/null || true
            rm logs/dev.pid
            echo "✅ 开发版服务已停止"
        else
            echo "⚠️ 开发版服务未运行"
        fi
        ;;

    start-both)
        echo "🚀 启动所有服务..."
        $0 start-stable
        sleep 2
        $0 start-dev
        echo ""
        echo "✅ 所有服务已启动"
        echo "📋 稳定版: http://localhost:40399 (Mock 模式)"
        echo "🔧 开发版: http://localhost:8080 (真实 LLM)"
        ;;

    stop-both)
        echo "🛑 停止所有服务..."
        $0 stop-stable
        $0 stop-dev
        echo "✅ 所有服务已停止"
        ;;

    restart-stable)
        $0 stop-stable
        sleep 1
        $0 start-stable
        ;;

    restart-dev)
        $0 stop-dev
        sleep 1
        $0 start-dev
        ;;

    status)
        echo "📊 服务状态"
        echo "=========="
        if [ -f logs/stable.pid ]; then
            pid=$(cat logs/stable.pid)
            if ps -p $pid > /dev/null 2>&1; then
                echo "✅ 稳定版 (40399): 运行中 (PID: $pid)"
            else
                echo "❌ 稳定版 (40399): 已停止 (PID 文件存在)"
            fi
        else
            echo "⚪ 稳定版 (40399): 未运行"
        fi

        if [ -f logs/dev.pid ]; then
            pid=$(cat logs/dev.pid)
            if ps -p $pid > /dev/null 2>&1; then
                echo "✅ 开发版 (8080): 运行中 (PID: $pid)"
            else
                echo "❌ 开发版 (8080): 已停止 (PID 文件存在)"
            fi
        else
            echo "⚪ 开发版 (8080): 未运行"
        fi
        ;;

    logs-stable)
        echo "📋 稳定版日志 (Ctrl+C 退出)..."
        tail -f logs/stable.log 2>/dev/null || echo "日志文件不存在"
        ;;

    logs-dev)
        echo "📋 开发版日志 (Ctrl+C 退出)..."
        tail -f logs/dev.log 2>/dev/null || echo "日志文件不存在"
        ;;

    *)
        echo "AI Native Workflow MVP - 服务管理脚本"
        echo ""
        echo "用法: $0 <命令>"
        echo ""
        echo "稳定版服务 (端口 40399, Mock 模式):"
        echo "  start-stable    启动稳定版服务"
        echo "  stop-stable     停止稳定版服务"
        echo "  restart-stable  重启稳定版服务"
        echo "  logs-stable     查看稳定版日志"
        echo ""
        echo "开发版服务 (端口 8080, 真实 LLM):"
        echo "  start-dev       启动开发版服务"
        echo "  stop-dev        停止开发版服务"
        echo "  restart-dev     重启开发版服务"
        echo "  logs-dev        查看开发版日志"
        echo ""
        echo "同时管理:"
        echo "  start-both      启动所有服务"
        echo "  stop-both       停止所有服务"
        echo ""
        echo "其他:"
        echo "  status          查看服务状态"
        ;;
esac
