#!/usr/bin/env python3
"""
发布 Agent 演示脚本

展示如何使用 ReleaseAgent 发布代码产物
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'mvp-impl'))

from datetime import datetime
from agent_plugin import ReleaseAgent, AgentContext

def demo_release():
    """演示发布 Agent 功能"""
    print("\n" + "="*70)
    print("🚀 发布 Agent 演示")
    print("="*70)
    
    # 1. 显示支持的平台
    print("\n📋 支持的发布平台:")
    print("-" * 70)
    for platform_id, platform_info in ReleaseAgent.SUPPORTED_PLATFORMS.items():
        print(f"  • {platform_id:20s} - {platform_info['name']}")
        print(f"    描述: {platform_info['description']}")
        print(f"    适用: {', '.join(platform_info['suitable_for'])}")
        print(f"    需要: {', '.join(platform_info['requires'])}")
        print()
    
    # 2. 创建示例代码产物
    code_artifact = {
        "files": [
            {
                "path": "app.py",
                "content": '''
from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/')
def hello():
    return jsonify({"message": "Hello, World!"})

@app.route('/api/health')
def health():
    return jsonify({"status": "healthy"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
'''
            },
            {
                "path": "requirements.txt",
                "content": "flask==2.3.0\nrequests==2.31.0"
            },
            {
                "path": "README.md",
                "content": "# 示例 Flask 应用\n\n简单的 REST API 服务"
            }
        ],
        "instructions": "运行: python app.py"
    }
    
    # 3. 创建示例测试产物
    test_artifact = {
        "framework": "pytest",
        "test_suites": {
            "unit": [
                {"name": "test_health", "test_code": "def test_health(): assert True"}
            ]
        },
        "results": {"passed": 1, "failed": 0},
        "coverage_estimate": {"overall": 0.85}
    }
    
    # 4. 测试不同平台的发布
    test_platforms = [
        ("github_releases", "API 服务", "v1.0.0"),
        ("docker", "API 服务", "v1.0.0"),
        ("vercel", "前端应用", "v2.0.0")
    ]
    
    for platform, project_type, version in test_platforms:
        print(f"\n{'='*70}")
        print(f"📤 发布到 {platform.upper()}")
        print(f"{'='*70}")
        
        # 创建 Agent
        agent = ReleaseAgent(config={
            "platform": platform,
            "project_type": project_type,
            "version": version
        })
        
        # 创建上下文
        context = AgentContext(
            workflow_id=f"demo_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            input_data={},
            artifacts={
                "code": code_artifact,
                "test": test_artifact
            }
        )
        
        # 执行发布
        result = agent.execute(context)
        
        # 显示结果
        if result.success:
            output = result.output
            print(f"✅ 发布成功!")
            print(f"   平台: {output['platform_name']}")
            print(f"   版本: {output['version']}")
            print(f"   时间: {output['release_time']}")
            print(f"   URL: {output['release_url']}")
            print(f"\n📝 发布日志:")
            print("-" * 70)
            print(output['release_log'])
            print("-" * 70)
            print(f"\n🔗 下载链接:")
            for link in output['download_links']:
                print(f"   • {link['name']}: {link['url']}")
        else:
            print(f"❌ 发布失败: {result.error}")
    
    # 5. 测试跳过测试的发布
    print(f"\n{'='*70}")
    print("🧪 测试跳过测试验证的发布")
    print(f"{'='*70}")
    
    # 创建测试失败的上下文
    failed_test_artifact = {
        "results": {"passed": 0, "failed": 5}
    }
    
    # 不跳过测试，应该失败
    agent1 = ReleaseAgent(config={"platform": "github_releases"})
    context1 = AgentContext(
        workflow_id="test_fail",
        input_data={},
        artifacts={
            "code": code_artifact,
            "test": failed_test_artifact
        }
    )
    result1 = agent1.execute(context1)
    print(f"❌ 测试失败时发布: {result1.success} - {result1.error}")
    
    # 跳过测试，应该成功
    agent2 = ReleaseAgent(config={"platform": "github_releases", "skip_tests": True})
    result2 = agent2.execute(context1)
    print(f"✅ 跳过测试时发布: {result2.success}")
    
    # 6. 测试不支持的平台
    print(f"\n{'='*70}")
    print("⚠️  测试不支持的平台")
    print(f"{'='*70}")
    
    agent3 = ReleaseAgent(config={"platform": "unsupported_platform"})
    result3 = agent3.execute(context1)
    print(f"❌ 不支持的平台: {result3.success} - {result3.error}")
    
    print(f"\n{'='*70}")
    print("✅ 演示完成!")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    demo_release()
