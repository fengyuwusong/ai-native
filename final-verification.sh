#!/usr/bin/env python3
"""
最终验证：确认所有功能正常
"""
import subprocess
import sys

def run_command(cmd):
    """运行命令并返回结果"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "命令超时"

print("=" * 60)
print("🔍 AI Native Workflow MVP - 最终验证")
print("=" * 60)

tests_passed = 0
tests_total = 0

# 1. 检查服务运行状态
print("\n1️⃣ 检查服务运行状态...")
tests_total += 1
success, stdout, _ = run_command("lsof -i :40399 -i :8080 | grep LISTEN")
if success and "40399" in stdout and "8080" in stdout:
    print("   ✅ 两个服务都在运行")
    tests_passed += 1
else:
    print("   ❌ 服务未运行")

# 2. 检查稳定版健康状态
print("\n2️⃣ 检查稳定版 (40399) 健康状态...")
tests_total += 1
success, stdout, _ = run_command("curl -s http://localhost:40399/api/health")
if success and "healthy" in stdout:
    print("   ✅ 稳定版健康")
    tests_passed += 1
else:
    print("   ❌ 稳定版异常")

# 3. 检查开发版健康状态
print("\n3️⃣ 检查开发版 (8080) 健康状态...")
tests_total += 1
success, stdout, _ = run_command("curl -s http://localhost:8080/api/health")
if success and "healthy" in stdout:
    print("   ✅ 开发版健康")
    tests_passed += 1
else:
    print("   ❌ 开发版异常")

# 4. 检查 WebSocket 连接
print("\n4️⃣ 检查 WebSocket 连接...")
tests_total += 1
try:
    import asyncio
    import websockets

    async def test_ws():
        async with websockets.connect("ws://localhost:8080/ws") as ws:
            return True

    if asyncio.run(test_ws()):
        print("   ✅ WebSocket 连接正常")
        tests_passed += 1
    else:
        print("   ❌ WebSocket 连接失败")
except Exception as e:
    print(f"   ❌ WebSocket 连接失败: {e}")

# 5. 检查 GLM 配置
print("\n5️⃣ 检查 GLM API 配置...")
tests_total += 1
success, stdout, _ = run_command("grep -q GLM_API_KEY /root/.openclaw/workspace/projects/ai-native-workflow-mvp/.env")
if success:
    print("   ✅ GLM API Key 已配置")
    tests_passed += 1
else:
    print("   ❌ GLM API Key 未配置")

# 6. 检查 SQLite 修复
print("\n6️⃣ 检查 SQLite 线程安全修复...")
tests_total += 1
success, stdout, _ = run_command("grep -q 'check_same_thread=False' /root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-impl/database.py")
if success:
    print("   ✅ SQLite 线程安全已修复")
    tests_passed += 1
else:
    print("   ❌ SQLite 线程安全未修复")

# 总结
print("\n" + "=" * 60)
print(f"📊 测试结果: {tests_passed}/{tests_total} 通过")
print("=" * 60)

if tests_passed == tests_total:
    print("\n✅ 所有测试通过！系统运行正常")
    print("\n🚀 立即开始使用:")
    print("   稳定版 (Mock): http://localhost:40399")
    print("   开发版 (GLM):  http://localhost:8080")
    print("\n📝 查看日志:")
    print("   tail -f mvp-web/logs/stable.log")
    print("   tail -f mvp-web/logs/dev.log")
    sys.exit(0)
else:
    print("\n⚠️ 部分测试失败，请检查配置")
    print("\n📋 查看日志:")
    print("   cat mvp-web/logs/stable.log")
    print("   cat mvp-web/logs/dev.log")
    sys.exit(1)
