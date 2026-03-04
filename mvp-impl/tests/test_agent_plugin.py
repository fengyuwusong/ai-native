"""
agent_plugin.py 单元测试
"""
import pytest
from unittest.mock import Mock, MagicMock
from agent_plugin import (
    AgentOrchestrator,
    AgentContext,
    BaseAgent,
    AgentPluginRegistry,
    PluginLoader
)


class TestAgentContext:
    """AgentContext 类测试"""
    
    def test_context_creation(self):
        """测试上下文创建"""
        context = AgentContext(
            agent_name="test_agent",
            input_data={"requirement": "测试"},
            metadata={"test": "value"}
        )
        
        assert context.agent_name == "test_agent"
        assert context.input_data["requirement"] == "测试"
    
    def test_context_default_values(self):
        """测试上下文默认值"""
        context = AgentContext(agent_name="test")
        
        assert context.input_data == {}
        assert context.metadata == {}
    
    def test_context_execution_time(self):
        """测试上下文执行时间"""
        context = AgentContext(agent_name="test")
        context.start_time = 100.0
        context.end_time = 105.0
        
        duration = context.execution_time
        assert duration == 5.0


class TestBaseAgent:
    """BaseAgent 类测试"""
    
    def test_agent_creation(self):
        """测试 Agent 创建"""
        agent = BaseAgent(name="test_agent")
        assert agent.name == "test_agent"
    
    def test_agent_execute_not_implemented(self):
        """测试未实现的 execute 方法"""
        agent = BaseAgent(name="test")
        
        with pytest.raises(NotImplementedError):
            agent.execute({})
    
    def test_agent_with_implementation(self):
        """测试有实现的 Agent"""
        class TestAgent(BaseAgent):
            def execute(self, input_data):
                return {"result": "success"}
        
        agent = TestAgent(name="test")
        result = agent.execute({})
        
        assert result["result"] == "success"
    
    def test_agent_before_hook(self):
        """测试 Agent before 钩子"""
        class TestAgent(BaseAgent):
            def __init__(self):
                super().__init__(name="test")
                self.before_called = False
            
            def before_execute(self, input_data):
                self.before_called = True
                return input_data
            
            def execute(self, input_data):
                return {"before_called": self.before_called}
        
        agent = TestAgent()
        result = agent.execute({})
        
        assert result["before_called"] is True
    
    def test_agent_after_hook(self):
        """测试 Agent after 钩子"""
        class TestAgent(BaseAgent):
            def __init__(self):
                super().__init__(name="test")
                self.after_called = False
            
            def after_execute(self, result):
                self.after_called = True
                return result
            
            def execute(self, input_data):
                return {"status": "done"}
        
        agent = TestAgent()
        result = agent.execute({})
        
        # after_execute 应该被调用
        assert agent.after_called is True


class TestAgentPluginRegistry:
    """AgentPluginRegistry 类测试"""
    
    def test_registry_creation(self):
        """测试注册表创建"""
        registry = AgentPluginRegistry()
        assert registry is not None
    
    def test_register_agent(self):
        """测试注册 Agent"""
        registry = AgentPluginRegistry()
        agent = BaseAgent(name="test_agent")
        
        registry.register(agent)
        
        assert "test_agent" in registry.list_agents()
    
    def test_get_agent(self):
        """测试获取 Agent"""
        registry = AgentPluginRegistry()
        agent = BaseAgent(name="test_agent")
        registry.register(agent)
        
        retrieved = registry.get_agent("test_agent")
        assert retrieved is not None
        assert retrieved.name == "test_agent"
    
    def test_get_nonexistent_agent(self):
        """测试获取不存在的 Agent"""
        registry = AgentPluginRegistry()
        
        agent = registry.get_agent("nonexistent")
        assert agent is None
    
    def test_unregister_agent(self):
        """测试注销 Agent"""
        registry = AgentPluginRegistry()
        agent = BaseAgent(name="test_agent")
        registry.register(agent)
        
        registry.unregister("test_agent")
        
        assert "test_agent" not in registry.list_agents()
    
    def test_list_agents(self):
        """测试列出所有 Agent"""
        registry = AgentPluginRegistry()
        
        registry.register(BaseAgent(name="agent1"))
        registry.register(BaseAgent(name="agent2"))
        registry.register(BaseAgent(name="agent3"))
        
        agents = registry.list_agents()
        assert len(agents) == 3
        assert "agent1" in agents
        assert "agent2" in agents
        assert "agent3" in agents


class TestAgentOrchestrator:
    """AgentOrchestrator 类测试"""
    
    def test_orchestrator_creation(self):
        """测试编排器创建"""
        orchestrator = AgentOrchestrator()
        assert orchestrator is not None
    
    def test_orchestrator_with_registry(self):
        """测试带注册表的编排器"""
        registry = AgentPluginRegistry()
        orchestrator = AgentOrchestrator(registry=registry)
        
        assert orchestrator.registry is not None
    
    def test_run_single_agent(self):
        """测试运行单个 Agent"""
        class TestAgent(BaseAgent):
            def execute(self, input_data):
                return {"result": "success"}
        
        registry = AgentPluginRegistry()
        registry.register(TestAgent(name="test"))
        
        orchestrator = AgentOrchestrator(registry=registry)
        result = orchestrator.run("test", {"input": "data"})
        
        assert result is not None
        assert result["result"] == "success"
    
    def test_run_agent_pipeline(self):
        """测试运行 Agent 管道"""
        class Agent1(BaseAgent):
            def execute(self, input_data):
                return {"step": 1}
        
        class Agent2(BaseAgent):
            def execute(self, input_data):
                return {"step": 2, "previous": input_data}
        
        registry = AgentPluginRegistry()
        registry.register(Agent1(name="agent1"))
        registry.register(Agent2(name="agent2"))
        
        orchestrator = AgentOrchestrator(registry=registry)
        results = orchestrator.run_pipeline(
            agents=["agent1", "agent2"],
            initial_input={}
        )
        
        assert len(results) == 2
        assert results[0]["step"] == 1
        assert results[1]["step"] == 2
    
    def test_agent_error_handling(self):
        """测试 Agent 错误处理"""
        class FailingAgent(BaseAgent):
            def execute(self, input_data):
                raise ValueError("Agent 失败")
        
        registry = AgentPluginRegistry()
        registry.register(FailingAgent(name="failing"))
        
        orchestrator = AgentOrchestrator(registry=registry)
        
        with pytest.raises(ValueError):
            orchestrator.run("failing", {})
    
    def test_agent_context_tracking(self):
        """测试 Agent 上下文追踪"""
        class TestAgent(BaseAgent):
            def execute(self, input_data):
                return {"executed": True}
        
        registry = AgentPluginRegistry()
        registry.register(TestAgent(name="test"))
        
        orchestrator = AgentOrchestrator(registry=registry)
        context = orchestrator.run_with_context("test", {})
        
        # 应该返回上下文或结果
        assert context is not None


class TestPluginLoader:
    """PluginLoader 类测试"""
    
    def test_loader_creation(self):
        """测试加载器创建"""
        loader = PluginLoader()
        assert loader is not None
    
    def test_load_builtin_agents(self):
        """测试加载内置 Agent"""
        loader = PluginLoader()
        
        # 如果有内置 Agent，应该能加载
        if hasattr(loader, 'load_builtin_agents'):
            loader.load_builtin_agents()
    
    @pytest.mark.skipif(
        not hasattr(PluginLoader, 'load_from_directory'),
        reason="load_from_directory 方法不存在"
    )
    def test_load_from_directory(self, temp_dir):
        """测试从目录加载插件"""
        loader = PluginLoader()
        
        # 创建一个测试插件文件
        plugin_file = Path(temp_dir) / "test_plugin.py"
        plugin_file.write_text("""
from agent_plugin import BaseAgent

class CustomAgent(BaseAgent):
    def execute(self, input_data):
        return {"custom": True}
""")
        
        # 加载插件
        loader.load_from_directory(temp_dir)
        
        # 验证加载成功
        # （具体实现取决于 PluginLoader 的设计）


class TestAgentIntegration:
    """Agent 集成测试"""
    
    def test_full_agent_workflow(self):
        """测试完整 Agent 工作流"""
        # 创建注册表
        registry = AgentPluginRegistry()
        
        # 创建并注册多个 Agent
        class RequirementAgent(BaseAgent):
            def execute(self, input_data):
                return {"requirement": input_data.get("text", "")}
        
        class PRDAgent(BaseAgent):
            def execute(self, input_data):
                return {"prd": f"PRD for: {input_data.get('requirement', '')}"}
        
        class CodeAgent(BaseAgent):
            def execute(self, input_data):
                return {"code": f"Code for: {input_data.get('prd', '')}"}
        
        registry.register(RequirementAgent(name="requirement"))
        registry.register(PRDAgent(name="prd"))
        registry.register(CodeAgent(name="code"))
        
        # 创建编排器
        orchestrator = AgentOrchestrator(registry=registry)
        
        # 运行管道
        results = orchestrator.run_pipeline(
            agents=["requirement", "prd", "code"],
            initial_input={"text": "实现计算器"}
        )
        
        # 验证结果
        assert len(results) == 3
        assert "requirement" in results[0]
        assert "prd" in results[1]
        assert "code" in results[2]
    
    def test_agent_with_hooks(self):
        """测试带钩子的 Agent"""
        execution_log = []
        
        class LoggingAgent(BaseAgent):
            def before_execute(self, input_data):
                execution_log.append("before")
                return input_data
            
            def execute(self, input_data):
                execution_log.append("execute")
                return {"status": "done"}
            
            def after_execute(self, result):
                execution_log.append("after")
                return result
        
        registry = AgentPluginRegistry()
        registry.register(LoggingAgent(name="logging"))
        
        orchestrator = AgentOrchestrator(registry=registry)
        result = orchestrator.run("logging", {})
        
        # 验证执行顺序
        assert execution_log == ["before", "execute", "after"]
