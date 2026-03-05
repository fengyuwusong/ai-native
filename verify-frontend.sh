#!/usr/bin/env python3
"""
验证前端弹窗和产物显示功能
"""
import asyncio
import websockets
import json

async def test_websocket():
    """测试 WebSocket 连接和消息处理"""
    print("=" * 60)
    print("测试 WebSocket 连接和弹窗功能")
    print("=" * 60)

    # 测试开发版 (8080)
    uri = "ws://localhost:8080/ws"
    print(f"\n连接到: {uri}")

    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket 连接成功")

            # 发送测试消息
            test_message = {
                "type": "test",
                "message": "测试连接"
            }
            await websocket.send(json.dumps(test_message))
            print("✅ 发送测试消息")

            # 接收消息
            response = await websocket.recv()
            print(f"✅ 收到响应: {response[:100]}")

    except Exception as e:
        print(f"❌ WebSocket 测试失败: {e}")
        return False

    return True

async def test_workflow_api():
    """测试 workflow API"""
    print("\n" + "=" * 60)
    print("测试 Workflow API")
    print("=" * 60)

    import aiohttp

    url = "http://localhost:8080/api/workflow/start"
    headers = {"Content-Type": "application/json"}
    data = {
        "requirement": "创建一个简单的计算器",
        "project_type": "calculator"
    }

    print(f"\n发送请求到: {url}")
    print(f"需求: {data['requirement']}")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Workflow 已启动")
                    print(f"   Workflow ID: {result.get('workflow_id')}")
                    print(f"   LLM Provider: {result.get('llm_provider')}")
                    return True
                else:
                    print(f"❌ API 调用失败: {response.status}")
                    return False
    except Exception as e:
        print(f"❌ API 测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    print("\n🧪 前端功能验证测试\n")

    # 测试 WebSocket
    ws_ok = await test_websocket()

    # 测试 API
    api_ok = await test_workflow_api()

    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"WebSocket 连接: {'✅ 通过' if ws_ok else '❌ 失败'}")
    print(f"Workflow API: {'✅ 通过' if api_ok else '❌ 失败'}")

    if ws_ok and api_ok:
        print("\n✅ 所有测试通过！")
        print("\n📝 下一步：")
        print("1. 在浏览器中打开 http://localhost:8080")
        print("2. 输入需求并点击'开始执行'")
        print("3. 观察弹窗和产物是否正确显示")
    else:
        print("\n❌ 部分测试失败，请检查配置")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
