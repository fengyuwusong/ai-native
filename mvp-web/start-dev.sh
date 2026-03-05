#!/bin/bash
# 启动开发版服务 (端口 8080, 真实 LLM)
cd "$(dirname "$0")"
# 加载环境变量
if [ -f ../.env ]; then
    export $(cat ../.env | grep -v '^#' | xargs)
fi
export APP_PORT=8080
mkdir -p logs
nohup python3 app.py > logs/dev.log 2>&1 &
echo $! > logs/dev.pid
echo "✅ 开发版服务已启动 (PID: $(cat logs/dev.pid))"
echo "🌐 访问地址: http://localhost:8080"
echo "🤖 LLM Provider: ${LLM_PROVIDER:-glm}"
