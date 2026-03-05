"""
AI Native 工作流 - 开发版后端服务
端口：8080
特点：使用真实 LLM（非 mock）
"""

import os
import sys
from pathlib import Path

# 设置为开发模式
os.environ["DEV_MODE"] = "true"
os.environ["APP_PORT"] = "8080"

# 导入主应用
from app import app

if __name__ == "__main__":
    import uvicorn
    print("🚀 启动开发版服务 (端口 8080) - 使用真实 LLM")
    print(f"LLM_PROVIDER: {os.getenv('LLM_PROVIDER', 'mock')}")
    uvicorn.run(app, host="0.0.0.0", port=8080)
