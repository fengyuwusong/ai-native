"""
ReleaseAgent 单元测试
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime


class TestReleaseAgent:
    """ReleaseAgent 类测试"""
    
    @pytest.fixture
    def release_agent(self):
        """创建 ReleaseAgent 实例"""
        from agent_plugin import ReleaseAgent
        return ReleaseAgent()
    
    @pytest.fixture
    def mock_context(self):
        """创建 Mock 上下文"""
        from agent_plugin import AgentContext
        return AgentContext(
            workflow_id="test_workflow",
            input_data={},
            artifacts={
                "code": {
                    "files": [
                        {"path": "main.py", "content": "# test code"}
                    ]
                },
                "test": {
                    "test_suites": {
                        "unit": [{"name": "test1"}]
                    },
                    "results": {"passed": 1, "failed": 0},
                    "coverage_estimate": {"overall": 0.8}
                }
            }
        )
    
    def test_agent_info(self, release_agent):
        """测试 Agent 基本信息"""
        assert release_agent.name == "release"
        assert release_agent.description == "发布代码产物到各种平台"
        assert release_agent.agent_type.value == "executor"
        assert release_agent.version == "1.0.0"
        assert "code" in release_agent.input_artifacts
        assert "test" in release_agent.input_artifacts
        assert release_agent.output_artifact == "release"
    
    def test_supported_platforms(self, release_agent):
        """测试支持的平台列表"""
        platforms = release_agent.SUPPORTED_PLATFORMS
        
        assert "github_pages" in platforms
        assert "github_releases" in platforms
        assert "docker" in platforms
        assert "vercel" in platforms
        assert "pypi" in platforms
        assert "npm" in platforms
        
        # 检查平台信息结构
        for platform_id, platform_info in platforms.items():
            assert "name" in platform_info
            assert "description" in platform_info
            assert "suitable_for" in platform_info
            assert "requires" in platform_info
    
    def test_get_supported_platforms_classmethod(self):
        """测试类方法获取平台列表"""
        from agent_plugin import ReleaseAgent
        
        platforms = ReleaseAgent.get_supported_platforms()
        
        assert isinstance(platforms, dict)
        assert len(platforms) == 6
        assert "github_releases" in platforms
    
    def test_get_platform_requirements(self):
        """测试获取平台要求"""
        from agent_plugin import ReleaseAgent
        
        # 测试已知平台
        github_reqs = ReleaseAgent.get_platform_requirements("github_releases")
        assert "GITHUB_TOKEN" in github_reqs
        
        docker_reqs = ReleaseAgent.get_platform_requirements("docker")
        assert "DOCKER_USERNAME" in docker_reqs
        assert "DOCKER_PASSWORD" in docker_reqs
        
        # 测试未知平台
        unknown_reqs = ReleaseAgent.get_platform_requirements("unknown")
        assert unknown_reqs == []
    
    def test_execute_mock_mode(self, release_agent, mock_context):
        """测试 Mock 模式执行"""
        # 不设置 LLM 客户端，使用 Mock 模式
        result = release_agent.execute(mock_context)
        
        assert result.success is True
        assert result.output is not None
        assert "platform" in result.output
        assert "version" in result.output
        assert "release_time" in result.output
        assert "release_url" in result.output
        assert "release_log" in result.output
        assert "download_links" in result.output
        assert "status" in result.output
    
    def test_execute_with_config(self, mock_context):
        """测试带配置的执行"""
        from agent_plugin import ReleaseAgent
        
        agent = ReleaseAgent(config={
            "platform": "docker",
            "project_type": "api",
            "version": "v1.0.0"
        })
        
        result = agent.execute(mock_context)
        
        assert result.success is True
        assert result.output["platform"] == "docker"
        assert result.output["version"] == "v1.0.0"
    
    def test_execute_unsupported_platform(self, mock_context):
        """测试不支持的发布平台"""
        from agent_plugin import ReleaseAgent
        
        agent = ReleaseAgent(config={"platform": "unsupported_platform"})
        result = agent.execute(mock_context)
        
        assert result.success is False
        assert "不支持的发布平台" in result.error
    
    def test_validate_tests_passed(self, release_agent):
        """测试测试验证 - 通过"""
        # 测试有结果
        test_result = {
            "results": {"failed": 0, "passed": 5}
        }
        assert release_agent._validate_tests(test_result) is True
        
        # 测试有覆盖率
        test_result = {
            "coverage_estimate": {"overall": 0.8}
        }
        assert release_agent._validate_tests(test_result) is True
        
        # 测试有测试用例
        test_result = {
            "test_suites": {"unit": [{"name": "test1"}]}
        }
        assert release_agent._validate_tests(test_result) is True
    
    def test_validate_tests_failed(self, release_agent):
        """测试测试验证 - 失败"""
        # 测试有失败用例
        test_result = {
            "results": {"failed": 1, "passed": 4}
        }
        assert release_agent._validate_tests(test_result) is False
        
        # 测试覆盖率太低
        test_result = {
            "coverage_estimate": {"overall": 0.3}
        }
        assert release_agent._validate_tests(test_result) is False
    
    def test_validate_tests_no_tests(self, release_agent):
        """测试测试验证 - 无测试"""
        # 无测试数据
        assert release_agent._validate_tests(None) is True
        assert release_agent._validate_tests({}) is True
    
    def test_auto_version(self, release_agent):
        """测试自动版本号生成"""
        version = release_agent._auto_version()
        
        assert version.startswith("v")
        # 格式应该是 vYYYY.M.D.H
        parts = version.split(".")
        assert len(parts) >= 4
    
    def test_mock_release_github_releases(self, release_agent):
        """测试 Mock 发布 - GitHub Releases"""
        result = release_agent._mock_release(
            platform="github_releases",
            version="v1.0.0",
            project_type="library"
        )
        
        assert result["status"] == "success"
        assert "github.com" in result["url"]
        assert len(result["download_links"]) == 2
        assert result["download_links"][0]["name"] == "Source Code (zip)"
    
    def test_mock_release_docker(self, release_agent):
        """测试 Mock 发布 - Docker"""
        result = release_agent._mock_release(
            platform="docker",
            version="v1.0.0",
            project_type="api"
        )
        
        assert result["status"] == "success"
        assert "hub.docker.com" in result["url"]
        assert len(result["download_links"]) == 1
        assert "docker pull" in result["download_links"][0]["url"]
    
    def test_mock_release_npm(self, release_agent):
        """测试 Mock 发布 - npm"""
        result = release_agent._mock_release(
            platform="npm",
            version="v1.0.0",
            project_type="javascript_library"
        )
        
        assert result["status"] == "success"
        assert "npmjs.com" in result["url"]
        assert "npm install" in result["download_links"][0]["url"]
    
    def test_mock_release_pypi(self, release_agent):
        """测试 Mock 发布 - PyPI"""
        result = release_agent._mock_release(
            platform="pypi",
            version="v1.0.0",
            project_type="python_library"
        )
        
        assert result["status"] == "success"
        assert "pypi.org" in result["url"]
        assert "pip install" in result["download_links"][0]["url"]
    
    def test_mock_release_vercel(self, release_agent):
        """测试 Mock 发布 - Vercel"""
        result = release_agent._mock_release(
            platform="vercel",
            version="v1.0.0",
            project_type="web_app"
        )
        
        assert result["status"] == "success"
        assert "vercel.app" in result["url"]
    
    def test_mock_release_github_pages(self, release_agent):
        """测试 Mock 发布 - GitHub Pages"""
        result = release_agent._mock_release(
            platform="github_pages",
            version="v1.0.0",
            project_type="static_site"
        )
        
        assert result["status"] == "success"
        assert "github.io" in result["url"]


class TestReleaseAgentWithLLM:
    """ReleaseAgent LLM 集成测试"""
    
    @pytest.fixture
    def mock_llm_client(self):
        """创建 Mock LLM 客户端"""
        def llm_call(prompt, system_prompt=""):
            return '''```json
{
  "url": "https://github.com/example/project/releases/v1.0.0",
  "log": "# Release v1.0.0\\n\\n## 新特性\\n- 初始版本",
  "download_links": [
    {"name": "Source Code", "url": "https://example.com/source.zip"}
  ],
  "status": "success"
}
```'''
        return llm_call
    
    @pytest.fixture
    def mock_context(self):
        """创建 Mock 上下文"""
        from agent_plugin import AgentContext
        return AgentContext(
            workflow_id="test_workflow",
            input_data={},
            artifacts={
                "code": {"files": [{"path": "main.py", "content": "# code"}]},
                "test": {"results": {"failed": 0}}
            }
        )
    
    def test_execute_with_llm(self, mock_llm_client, mock_context):
        """测试使用 LLM 执行"""
        from agent_plugin import ReleaseAgent
        
        agent = ReleaseAgent(
            llm_client=mock_llm_client,
            config={"platform": "github_releases", "version": "v1.0.0"}
        )
        
        result = agent.execute(mock_context)
        
        assert result.success is True
        assert result.output["platform"] == "github_releases"
        assert result.output["version"] == "v1.0.0"
        assert "release_url" in result.output
        assert "release_log" in result.output
    
    def test_execute_llm_fallback(self, mock_context):
        """测试 LLM 失败时的降级"""
        from agent_plugin import ReleaseAgent
        
        # 创建会抛出异常的 Mock LLM 客户端
        def failing_llm(prompt, system_prompt=""):
            raise Exception("LLM 调用失败")
        
        agent = ReleaseAgent(
            llm_client=failing_llm,
            config={"platform": "github_releases"}
        )
        
        # 应该降级到 Mock 模式，而不是失败
        result = agent.execute(mock_context)
        
        assert result.success is True
        # 应该是 Mock 数据
        assert "github.com" in result.output["release_url"]


class TestReleaseAgentIntegration:
    """ReleaseAgent 集成测试"""
    
    def test_full_release_workflow(self):
        """测试完整发布工作流"""
        from agent_plugin import ReleaseAgent, AgentContext
        
        # 创建上下文
        context = AgentContext(
            workflow_id="integration_test",
            input_data={},
            artifacts={
                "code": {
                    "files": [
                        {"path": "app.py", "content": "# Flask app"},
                        {"path": "requirements.txt", "content": "flask"}
                    ]
                },
                "test": {
                    "test_suites": {
                        "unit": [
                            {"name": "test_app", "test_code": "def test_app(): pass"}
                        ]
                    },
                    "coverage_estimate": {"overall": 0.85}
                }
            }
        )
        
        # 执行发布
        agent = ReleaseAgent(config={
            "platform": "github_releases",
            "project_type": "api",
            "version": "v2.0.0"
        })
        
        result = agent.execute(context)
        
        # 验证结果
        assert result.success is True
        assert result.output["version"] == "v2.0.0"
        assert result.output["platform"] == "github_releases"
        assert "release_url" in result.output
        assert "release_log" in result.output
        assert len(result.output["download_links"]) > 0
    
    def test_skip_tests_config(self):
        """测试跳过测试配置"""
        from agent_plugin import ReleaseAgent, AgentContext
        
        # 创建测试失败的上下文
        context = AgentContext(
            workflow_id="test_skip",
            input_data={},
            artifacts={
                "code": {"files": [{"path": "main.py", "content": "# code"}]},
                "test": {
                    "results": {"failed": 1, "passed": 0}
                }
            }
        )
        
        # 不跳过测试，应该失败
        agent1 = ReleaseAgent(config={"platform": "github_releases"})
        result1 = agent1.execute(context)
        assert result1.success is False
        
        # 跳过测试，应该成功
        agent2 = ReleaseAgent(config={
            "platform": "github_releases",
            "skip_tests": True
        })
        result2 = agent2.execute(context)
        assert result2.success is True


class TestWorkflowReleaseIntegration:
    """workflow.py 中发布函数的集成测试"""
    
    def test_run_release_agent_mock(self):
        """测试 run_release_agent Mock 模式"""
        from workflow import run_release_agent
        
        code_result = {
            "files": [{"path": "main.py", "content": "# code"}]
        }
        
        test_result = {
            "test_suites": {"unit": [{"name": "test1"}]},
            "results": {"failed": 0, "passed": 1}
        }
        
        result = run_release_agent(
            code_result=code_result,
            test_result=test_result,
            platform="github_releases",
            project_type="web_app",
            version="v1.0.0"
        )
        
        assert result["success"] is True
        assert result["version"] == "v1.0.0"
        assert result["platform"] == "github_releases"
        assert "release_url" in result
    
    def test_get_supported_release_platforms(self):
        """测试获取支持的平台列表"""
        from workflow import get_supported_release_platforms
        
        platforms = get_supported_release_platforms()
        
        assert isinstance(platforms, list)
        assert len(platforms) == 6
        
        # 检查平台结构
        for platform in platforms:
            assert "id" in platform
            assert "name" in platform
            assert "description" in platform
            assert "requires" in platform
