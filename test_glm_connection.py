#!/usr/bin/env python3
"""
测试 GLM API 连接
"""
import sys
import os
from pathlib import Path

# 加载环境变量
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / ".env"
    load_dotenv(env_path)
except ImportError:
    pass

# 设置路径
sys.path.insert(0, str(Path(__file__).parent / "mvp-impl"))

from workflow import call_llm

def test_glm_connection():
    """测试 GLM API 连接"""
    print("=" * 60)
    print("测试 GLM API 连接")
    print("=" * 60)

    print(f"\n配置信息:")
    print(f"  LLM_PROVIDER: {os.getenv('LLM_PROVIDER')}")
    print(f"  GLM_MODEL: {os.getenv('GLM_MODEL')}")
    print(f"  GLM_BASE_URL: {os.getenv('GLM_BASE_URL')}")
    print(f"  GLM_API_KEY: {'已设置' if os.getenv('GLM_API_KEY') else '未设置'}")

    print(f"\n发送测试请求...")
    try:
        prompt = "请用一句话介绍你自己"
        system_prompt = "你是一个AI助手"

        response = call_llm(prompt, system_prompt)

        print(f"\n✅ API 调用成功！")
        print(f"\n响应内容:")
        print("-" * 60)
        print(response[:500])  # 只显示前500个字符
        if len(response) > 500:
            print("...")
        print("-" * 60)

        return True

    except Exception as e:
        print(f"\n❌ API 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_glm_connection()
    sys.exit(0 if success else 1)
