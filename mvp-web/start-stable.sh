#!/bin/bash
# 启动稳定版服务 (端口 40399, Mock 模式)
cd "$(dirname "$0")"
export LLM_PROVIDER=mock
export APP_PORT=40399
mkdir -p logs
nohup python3 app.py > logs/stable.log 2>&1 &
echo $! > logs/stable.pid
echo "✅ 稳定版服务已启动 (PID: $(cat logs/stable.pid))"
echo "🌐 访问地址: http://localhost:40399"
