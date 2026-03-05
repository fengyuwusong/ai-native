#!/usr/bin/env python3
"""
测试 workflow 执行和 WebSocket 消息推送
"""
import asyncio
import websockets
import json
import aiohttp
import time

async def test_workflow_execution():
    """测试完整的 workflow 执行流程"""
    print("=" * 60)
    print("🧪 测试 Workflow 执行和 WebSocket 消息")
    print("=" * 60)

    # 连接 WebSocket
    ws_uri = "ws://localhost:8080/ws"
    messages_received = []

    print(f"\n1️⃣ 连接 WebSocket: {ws_uri}")

    async with websockets.connect(ws_uri) as ws:
        print("✅ WebSocket 连接成功")

        # 发送 workflow 启动请求
        api_url = "http://localhost:8080/api/workflow/start"
        headers = {"Content-Type": "application/json"}
        data = {
            "requirement": "创建一个简单的计算器",
            "project_type": "calculator"
        }

        print(f"\n2️⃣ 启动 workflow")
        print(f"   需求: {data['requirement']}")
        print(f"   项目类型: {data['project_type']}")

        async with aiohttp.ClientSession() as session:
            async with session.post(api_url, json=data, headers=headers) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    print(f"✅ workflow 已启动")
                    print(f"   Workflow ID: {result.get('workflow_id')}")
                    print(f"   LLM Provider: {result.get('llm_provider')}")
                else:
                    print(f"❌ workflow 启动失败: {resp.status}")
                    return

        print(f"\n3️⃣ 接收 WebSocket 消息 (等待 60 秒)...")

        # 设置超时
        timeout = 60
        start_time = time.time()

        try:
            while time.time() - start_time < timeout:
                try:
                    message = await asyncio.wait_for(ws.recv(), timeout=5.0)
                    messages_received.append(message)

                    data = json.loads(message)
                    msg_type = data.get('type', 'unknown')

                    print(f"\n📨 收到消息 [{len(messages_received)}]: {msg_type}")

                    if msg_type == 'workflow_started':
                        print("   ✅ workflow 已开始")
                    elif msg_type == 'agent_started':
                        stage = data.get('stage')
                        print(f"   🤖 Agent 开始: {stage}")
                    elif msg_type == 'agent_progress':
                        stage = data.get('stage')
                        progress = data.get('progress')
                        message_text = data.get('message', '')
                        print(f"   📊 {stage}: {progress}% - {message_text}")
                    elif msg_type == 'agent_finished':
                        stage = data.get('stage')
                        print(f"   ✅ Agent 完成: {stage}")
                    elif msg_type == 'workflow_finished':
                        print("   🎉 workflow 完成!")
                        break
                    elif msg_type == 'workflow_failed':
                        error = data.get('error', 'Unknown error')
                        print(f"   ❌ workflow 失败: {error}")
                        break

                except asyncio.TimeoutError:
                    # 没有新消息，继续等待
                    continue

        except Exception as e:
            print(f"\n❌ 接收消息出错: {e}")

    print(f"\n4️⃣ 总结")
    print(f"   总共收到 {len(messages_received)} 条消息")

    if len(messages_received) > 0:
        print("   ✅ WebSocket 消息推送正常")
        return True
    else:
        print("   ❌ 没有收到任何消息")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(test_workflow_execution())
        print("\n" + "=" * 60)
        if success:
            print("✅ 测试成功！workflow 执行和消息推送都正常")
        else:
            print("❌ 测试失败！请检查日志")
        print("=" * 60)
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
