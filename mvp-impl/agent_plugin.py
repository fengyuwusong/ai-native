#!/usr/bin/env python3
"""
Agent 插件化架构
支持动态加载、注册和编排 Agent
"""

import os
import json
import importlib
import inspect
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AgentType(Enum):
    """Agent 类型"""
    GENERATOR = "generator"    # 生成型 Agent
    VALIDATOR = "validator"    # 校验型 Agent
    EXECUTOR = "executor"      # 执行型 Agent
    ORCHESTRATOR = "orchestrator"  # 编排型 Agent


class AgentStatus(Enum):
    """Agent 状态"""
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentContext:
    """Agent 执行上下文"""
    workflow_id: str
    input_data: Dict[str, Any]
    artifacts: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_artifact(self, name: str) -> Optional[Any]:
        """获取产物"""
        return self.artifacts.get(name)
    
    def set_artifact(self, name: str, value: Any):
        """设置产物"""
        self.artifacts[name] = value


@dataclass
class AgentResult:
    """Agent 执行结果"""
    success: bool
    output: Any = None
    error: str = None
    score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    status: AgentStatus = AgentStatus.SUCCESS


class BaseAgent(ABC):
    """Agent 基类"""
    
    name: str = "base_agent"
    description: str = "基础 Agent"
    agent_type: AgentType = AgentType.GENERATOR
    version: str = "1.0.0"
    
    # 依赖的产物名称
    input_artifacts: List[str] = []
    output_artifact: str = ""
    
    # 配置
    config: Dict[str, Any] = {}
    
    def __init__(self, llm_client=None, config: Dict[str, Any] = None):
        self.llm_client = llm_client
        self.config = {**self.config, **(config or {})}
    
    @abstractmethod
    def execute(self, context: AgentContext) -> AgentResult:
        """执行 Agent 逻辑"""
        pass
    
    def validate_input(self, context: AgentContext) -> bool:
        """验证输入是否完整"""
        for artifact_name in self.input_artifacts:
            if artifact_name not in context.artifacts:
                return False
        return True
    
    def get_info(self) -> Dict[str, Any]:
        """获取 Agent 信息"""
        return {
            "name": self.name,
            "description": self.description,
            "type": self.agent_type.value,
            "version": self.version,
            "input_artifacts": self.input_artifacts,
            "output_artifact": self.output_artifact
        }


class AgentPluginRegistry:
    """Agent 插件注册表"""
    
    def __init__(self):
        self._agents: Dict[str, type] = {}
        self._instances: Dict[str, BaseAgent] = {}
        self._hooks: Dict[str, List[Callable]] = {
            "before_execute": [],
            "after_execute": [],
            "on_error": []
        }
    
    def register(self, agent_class: type) -> type:
        """注册 Agent 类（装饰器模式）"""
        if not issubclass(agent_class, BaseAgent):
            raise ValueError(f"{agent_class} 必须继承 BaseAgent")
        
        name = agent_class.name
        self._agents[name] = agent_class
        print(f"✅ 已注册 Agent: {name} (v{agent_class.version})")
        return agent_class
    
    def register_class(self, agent_class: type):
        """直接注册 Agent 类"""
        return self.register(agent_class)
    
    def get(self, name: str, llm_client=None, config: Dict[str, Any] = None) -> BaseAgent:
        """获取 Agent 实例"""
        if name not in self._agents:
            raise KeyError(f"未找到 Agent: {name}")
        
        # 创建新实例
        agent_class = self._agents[name]
        return agent_class(llm_client=llm_client, config=config)
    
    def list_agents(self) -> List[Dict[str, Any]]:
        """列出所有已注册的 Agent"""
        return [
            {
                "name": agent_class.name,
                "description": agent_class.description,
                "type": agent_class.agent_type.value,
                "version": agent_class.version,
                "input_artifacts": agent_class.input_artifacts,
                "output_artifact": agent_class.output_artifact
            }
            for agent_class in self._agents.values()
        ]
    
    def add_hook(self, hook_type: str, callback: Callable):
        """添加钩子函数"""
        if hook_type in self._hooks:
            self._hooks[hook_type].append(callback)
    
    def execute_hooks(self, hook_type: str, *args, **kwargs):
        """执行钩子函数"""
        for callback in self._hooks.get(hook_type, []):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                print(f"⚠️ 钩子执行失败: {e}")


# 全局注册表
registry = AgentPluginRegistry()


class AgentOrchestrator:
    """Agent 编排器"""
    
    def __init__(self, registry: AgentPluginRegistry = None):
        self.registry = registry or global_registry
        self.execution_history: List[Dict[str, Any]] = []
    
    def run_workflow(
        self,
        workflow_id: str,
        agents: List[str],
        initial_input: Dict[str, Any],
        llm_client=None
    ) -> Dict[str, Any]:
        """
        运行 Agent 工作流
        
        Args:
            workflow_id: 工作流 ID
            agents: Agent 名称列表（按执行顺序）
            initial_input: 初始输入数据
            llm_client: LLM 客户端
        
        Returns:
            工作流执行结果
        """
        context = AgentContext(
            workflow_id=workflow_id,
            input_data=initial_input,
            artifacts={}
        )
        
        results = {}
        
        for agent_name in agents:
            print(f"\n{'='*60}")
            print(f"🤖 执行 Agent: {agent_name}")
            print('='*60)
            
            start_time = datetime.now()
            
            try:
                # 获取 Agent 实例
                agent = self.registry.get(agent_name, llm_client=llm_client)
                
                # 验证输入
                if not agent.validate_input(context):
                    print(f"⚠️ 输入验证失败，跳过 {agent_name}")
                    results[agent_name] = AgentResult(
                        success=False,
                        error="输入验证失败",
                        status=AgentStatus.SKIPPED
                    )
                    continue
                
                # 执行钩子
                self.registry.execute_hooks("before_execute", agent, context)
                
                # 执行 Agent
                result = agent.execute(context)
                
                # 保存产物
                if result.success and agent.output_artifact:
                    context.set_artifact(agent.output_artifact, result.output)
                
                # 执行钩子
                self.registry.execute_hooks("after_execute", agent, context, result)
                
                # 记录执行历史
                execution_time = (datetime.now() - start_time).total_seconds()
                result.execution_time = execution_time
                
                results[agent_name] = result
                
                # 记录历史
                self.execution_history.append({
                    "workflow_id": workflow_id,
                    "agent": agent_name,
                    "success": result.success,
                    "execution_time": execution_time,
                    "timestamp": start_time.isoformat()
                })
                
                # 如果是校验型 Agent 且校验失败，询问是否继续
                if not result.success and agent.agent_type == AgentType.VALIDATOR:
                    print(f"❌ Agent {agent_name} 执行失败: {result.error}")
                    # 可以添加人工干预逻辑
                
            except Exception as e:
                error_result = AgentResult(
                    success=False,
                    error=str(e),
                    status=AgentStatus.FAILED
                )
                results[agent_name] = error_result
                self.registry.execute_hooks("on_error", agent_name, e, context)
                
                print(f"❌ Agent {agent_name} 执行异常: {e}")
        
        # 返回最终结果
        return {
            "workflow_id": workflow_id,
            "artifacts": context.artifacts,
            "results": {name: {
                "success": r.success,
                "score": r.score,
                "error": r.error,
                "execution_time": r.execution_time
            } for name, r in results.items()},
            "execution_history": self.execution_history
        }


class PluginLoader:
    """插件加载器"""
    
    @staticmethod
    def load_from_directory(plugin_dir: str):
        """从目录加载插件"""
        plugin_path = Path(plugin_dir)
        if not plugin_path.exists():
            print(f"⚠️ 插件目录不存在: {plugin_dir}")
            return
        
        for file_path in plugin_path.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            
            try:
                # 动态导入模块
                module_name = file_path.stem
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 查找并注册 Agent 类
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and 
                        issubclass(obj, BaseAgent) and 
                        obj != BaseAgent):
                        registry.register_class(obj)
                        
            except Exception as e:
                print(f"⚠️ 加载插件失败 {file_path.name}: {e}")
    
    @staticmethod
    def load_from_config(config_path: str):
        """从配置文件加载插件"""
        config_file = Path(config_path)
        if not config_file.exists():
            return
        
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        for plugin_config in config.get("plugins", []):
            module_path = plugin_config.get("module")
            if module_path:
                try:
                    module = importlib.import_module(module_path)
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            issubclass(obj, BaseAgent) and 
                            obj != BaseAgent):
                            registry.register_class(obj)
                except Exception as e:
                    print(f"⚠️ 加载插件模块失败 {module_path}: {e}")


# ============================================================
# 内置 Agent 实现
# ============================================================

@registry.register
class RequirementAgent(BaseAgent):
    """需求整理 Agent"""
    
    name = "requirement"
    description = "将用户需求整理为结构化格式"
    agent_type = AgentType.GENERATOR
    input_artifacts = []
    output_artifact = "requirement"
    
    def execute(self, context: AgentContext) -> AgentResult:
        user_input = context.input_data.get("user_input", "")
        
        if self.llm_client:
            # 调用 LLM
            system_prompt = "你是一个产品经理助手，整理用户需求为结构化格式。"
            prompt = f"整理以下需求为 JSON 格式：\n{user_input}"
            try:
                response = self.llm_client(prompt, system_prompt)
                # 解析 JSON
                if "```json" in response:
                    json_str = response.split("```json")[1].split("```")[0].strip()
                else:
                    json_str = response.strip()
                requirement = json.loads(json_str)
            except Exception as e:
                requirement = {"title": "需求", "description": user_input, "error": str(e)}
        else:
            # Mock 响应
            requirement = {
                "title": "网页计算器",
                "description": user_input,
                "user_story": "As a user, I want to use a calculator",
                "acceptance_criteria": ["支持加减乘除", "显示结果"],
                "priority": "P1"
            }
        
        return AgentResult(
            success=True,
            output=requirement,
            score=0.85,
            metadata={"source": "llm" if self.llm_client else "mock"}
        )


@registry.register
class PRDGenerationAgent(BaseAgent):
    """PRD 生成 Agent"""
    
    name = "prd_generation"
    description = "根据需求生成 PRD 文档"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["requirement"]
    output_artifact = "prd"
    
    def execute(self, context: AgentContext) -> AgentResult:
        requirement = context.get_artifact("requirement")
        
        if self.llm_client:
            system_prompt = "你是一个资深产品经理，生成标准 PRD 文档。"
            prompt = f"根据以下需求生成 PRD：\n{json.dumps(requirement, ensure_ascii=False)}"
            prd_content = self.llm_client(prompt, system_prompt)
        else:
            prd_content = f"# PRD: {requirement.get('title', '未命名')}\n\n## 描述\n{requirement.get('description', '')}"
        
        return AgentResult(
            success=True,
            output=prd_content,
            score=0.80,
            metadata={"char_count": len(prd_content)}
        )


@registry.register
class PRDValidationAgent(BaseAgent):
    """PRD 校验 Agent"""
    
    name = "prd_validation"
    description = "校验 PRD 文档质量"
    agent_type = AgentType.VALIDATOR
    input_artifacts = ["requirement", "prd"]
    output_artifact = "prd_validation"
    
    def execute(self, context: AgentContext) -> AgentResult:
        requirement = context.get_artifact("requirement")
        prd = context.get_artifact("prd")
        
        # 基础校验规则
        checks = {
            "completeness": len(prd) > 100,
            "has_sections": "##" in prd or "#" in prd,
            "has_requirements": "需求" in prd or "功能" in prd
        }
        
        score = sum(checks.values()) / len(checks) * 100
        passed = score >= 60
        
        return AgentResult(
            success=passed,
            output={
                "passed": passed,
                "score": score,
                "checks": checks,
                "suggestions": [] if passed else ["建议补充更多内容"]
            },
            score=score / 100,
            status=AgentStatus.SUCCESS if passed else AgentStatus.FAILED
        )


@registry.register
class DesignGenerationAgent(BaseAgent):
    """技术设计生成 Agent"""
    
    name = "design_generation"
    description = "根据 PRD 生成技术设计方案"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["prd"]
    output_artifact = "design"
    
    def execute(self, context: AgentContext) -> AgentResult:
        prd = context.get_artifact("prd")
        
        if self.llm_client:
            system_prompt = "你是一个技术架构师，生成技术设计方案。"
            prompt = f"根据以下 PRD 生成技术设计：\n{prd[:2000]}"
            design_content = self.llm_client(prompt, system_prompt)
        else:
            design_content = f"# 技术设计\n\n基于 PRD 的设计方案..."
        
        return AgentResult(
            success=True,
            output=design_content,
            score=0.75,
            metadata={"char_count": len(design_content)}
        )


@registry.register
class CodeGenerationAgent(BaseAgent):
    """代码生成 Agent"""
    
    name = "code_generation"
    description = "根据设计生成代码"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["design", "prd"]
    output_artifact = "code"
    
    def execute(self, context: AgentContext) -> AgentResult:
        design = context.get_artifact("design")
        
        if self.llm_client:
            system_prompt = "你是一个全栈工程师，生成代码实现。"
            prompt = f"根据以下设计生成代码：\n{design}"
            code_response = self.llm_client(prompt, system_prompt)
        else:
            code_response = {
                "files": [{"path": "main.py", "content": "# 代码"}],
                "instructions": "运行 main.py"
            }
        
        return AgentResult(
            success=True,
            output=code_response,
            score=0.70,
            metadata={"files_count": 1}
        )


@registry.register
class TestGenerationAgent(BaseAgent):
    """测试用例生成 Agent"""
    
    name = "test_generation"
    description = "根据代码产物生成测试用例"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["design", "code"]
    output_artifact = "test"
    
    # 支持的测试类型
    TEST_TYPES = {
        "unit": "单元测试 - 测试单个函数或类方法",
        "integration": "集成测试 - 测试多个模块之间的交互",
        "e2e": "端到端测试 - 测试完整的用户场景"
    }
    
    # 支持的测试框架
    TEST_FRAMEWORKS = {
        "python": {
            "name": "pytest",
            "description": "Python 测试框架",
            "file_extension": ".py",
            "import_statement": "import pytest",
            "test_function_prefix": "test_"
        },
        "javascript": {
            "name": "jest",
            "description": "JavaScript 测试框架",
            "file_extension": ".test.js",
            "import_statement": "const { test, expect } = require('@jest/globals');",
            "test_function_prefix": "test('"
        },
        "java": {
            "name": "junit",
            "description": "Java 测试框架 (JUnit 5)",
            "file_extension": "Test.java",
            "import_statement": "import org.junit.jupiter.api.Test;",
            "test_function_prefix": "@Test"
        }
    }
    
    def execute(self, context: AgentContext) -> AgentResult:
        """
        执行测试生成
        
        从上下文中获取 design 和 code 产物，生成测试用例
        """
        design = context.get_artifact("design")
        code = context.get_artifact("code")
        
        # 检测代码语言（简单启发式）
        language = self._detect_language(code)
        framework = self.TEST_FRAMEWORKS.get(language, self.TEST_FRAMEWORKS["python"])
        
        if self.llm_client:
            # 使用 LLM 生成测试
            system_prompt = self._build_system_prompt(framework)
            prompt = self._build_prompt(design, code, framework)
            
            try:
                response = self.llm_client(prompt, system_prompt)
                test_cases = self._parse_response(response, framework)
            except Exception as e:
                test_cases = self._generate_mock_tests(code, framework)
                test_cases["error"] = str(e)
        else:
            # Mock 测试用例
            test_cases = self._generate_mock_tests(code, framework)
        
        # 生成测试质量报告
        quality_report = self._generate_quality_report(test_cases)
        
        return AgentResult(
            success=True,
            output=test_cases,
            score=quality_report["score"],
            metadata={
                "framework": framework["name"],
                "test_types": list(self.TEST_TYPES.keys()),
                "language": language,
                "quality_report": quality_report
            }
        )
    
    def _detect_language(self, code: Any) -> str:
        """检测代码语言"""
        if isinstance(code, dict):
            files = code.get("files", [])
            if not files:
                return "python"
            
            # 检查文件扩展名
            for file in files:
                path = file.get("path", "")
                if path.endswith(".py"):
                    return "python"
                elif path.endswith(".js") or path.endswith(".ts"):
                    return "javascript"
                elif path.endswith(".java"):
                    return "java"
            
            # 检查代码内容
            content = files[0].get("content", "")
            if "def " in content or "import " in content:
                return "python"
            elif "function " in content or "const " in content:
                return "javascript"
            elif "public class " in content or "public void " in content:
                return "java"
        
        # 默认返回 Python
        return "python"
    
    def _build_system_prompt(self, framework: Dict) -> str:
        """构建系统提示"""
        return f"""你是一个资深的测试工程师，需要为代码生成全面的测试用例。

测试框架：{framework['name']} - {framework['description']}

请生成以下三种类型的测试：
1. 单元测试 (unit) - 测试单个函数或类方法
2. 集成测试 (integration) - 测试多个模块之间的交互
3. 端到端测试 (e2e) - 测试完整的用户场景

输出 JSON 格式，包含以下字段：
{{
  "framework": "{framework['name']}",
  "language": "{self._detect_language(None)}",
  "test_suites": {{
    "unit": [
      {{
        "name": "测试名称",
        "description": "测试描述",
        "test_type": "unit",
        "input_data": {{}},
        "expected_output": {{}},
        "test_code": "测试代码",
        "file_path": "test_xxx{framework['file_extension']}"
      }}
    ],
    "integration": [...],
    "e2e": [...]
  }},
  "coverage_estimate": {{
    "unit": 0.0,
    "integration": 0.0,
    "e2e": 0.0,
    "overall": 0.0
  }},
  "setup_instructions": "如何运行测试"
}}"""
    
    def _build_prompt(self, design: Any, code: Any, framework: Dict) -> str:
        """构建用户提示"""
        # 处理 code
        if isinstance(code, dict):
            code_info = json.dumps(code, ensure_ascii=False, indent=2)[:2000]
        else:
            code_info = str(code)[:2000]
        
        # 处理 design
        if isinstance(design, dict):
            design_info = json.dumps(design, ensure_ascii=False, indent=2)[:1000]
        else:
            design_info = str(design)[:1000]
        
        return f"""请根据以下代码和设计生成测试用例：

## 技术设计
{design_info}

## 代码实现
{code_info}

请生成完整的测试用例，包括：
1. 单元测试 - 覆盖所有主要函数/方法
2. 集成测试 - 测试模块间交互
3. 端到端测试 - 测试用户场景

使用 {framework['name']} 框架语法。"""
    
    def _parse_response(self, response: str, framework: Dict) -> Dict:
        """解析 LLM 响应"""
        try:
            # 尝试提取 JSON
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0].strip()
            else:
                json_str = response.strip()
            
            test_cases = json.loads(json_str)
            
            # 确保必要字段存在
            if "framework" not in test_cases:
                test_cases["framework"] = framework["name"]
            if "test_suites" not in test_cases:
                test_cases["test_suites"] = {
                    "unit": [],
                    "integration": [],
                    "e2e": []
                }
            if "coverage_estimate" not in test_cases:
                test_cases["coverage_estimate"] = {
                    "unit": 0.5,
                    "integration": 0.3,
                    "e2e": 0.2,
                    "overall": 0.35
                }
            if "setup_instructions" not in test_cases:
                test_cases["setup_instructions"] = f"运行: pytest tests/"
            
            return test_cases
            
        except Exception as e:
            print(f"⚠️ 解析测试响应失败: {e}")
            return self._generate_mock_tests(None, framework)
    
    def _generate_mock_tests(self, code: Any, framework: Dict) -> Dict:
        """生成 Mock 测试用例"""
        framework_name = framework["name"]
        
        if framework_name == "pytest":
            return self._mock_pytest_tests()
        elif framework_name == "jest":
            return self._mock_jest_tests()
        elif framework_name == "junit":
            return self._mock_junit_tests()
        else:
            return self._mock_pytest_tests()
    
    def _mock_pytest_tests(self) -> Dict:
        """Mock pytest 测试用例"""
        return {
            "framework": "pytest",
            "language": "python",
            "test_suites": {
                "unit": [
                    {
                        "name": "test_addition",
                        "description": "测试加法运算",
                        "test_type": "unit",
                        "input_data": {"a": 5, "b": 3},
                        "expected_output": 8,
                        "test_code": """def test_addition():
    '''测试加法运算'''
    calculator = Calculator()
    result = calculator.add(5, 3)
    assert result == 8""",
                        "file_path": "test_calculator_unit.py"
                    },
                    {
                        "name": "test_subtraction",
                        "description": "测试减法运算",
                        "test_type": "unit",
                        "input_data": {"a": 10, "b": 4},
                        "expected_output": 6,
                        "test_code": """def test_subtraction():
    '''测试减法运算'''
    calculator = Calculator()
    result = calculator.subtract(10, 4)
    assert result == 6""",
                        "file_path": "test_calculator_unit.py"
                    },
                    {
                        "name": "test_multiplication",
                        "description": "测试乘法运算",
                        "test_type": "unit",
                        "input_data": {"a": 7, "b": 6},
                        "expected_output": 42,
                        "test_code": """def test_multiplication():
    '''测试乘法运算'''
    calculator = Calculator()
    result = calculator.multiply(7, 6)
    assert result == 42""",
                        "file_path": "test_calculator_unit.py"
                    },
                    {
                        "name": "test_division",
                        "description": "测试除法运算",
                        "test_type": "unit",
                        "input_data": {"a": 20, "b": 5},
                        "expected_output": 4,
                        "test_code": """def test_division():
    '''测试除法运算'''
    calculator = Calculator()
    result = calculator.divide(20, 5)
    assert result == 4""",
                        "file_path": "test_calculator_unit.py"
                    },
                    {
                        "name": "test_division_by_zero",
                        "description": "测试除零异常",
                        "test_type": "unit",
                        "input_data": {"a": 10, "b": 0},
                        "expected_output": "ZeroDivisionError",
                        "test_code": """import pytest

def test_division_by_zero():
    '''测试除零异常'''
    calculator = Calculator()
    with pytest.raises(ZeroDivisionError):
        calculator.divide(10, 0)""",
                        "file_path": "test_calculator_unit.py"
                    }
                ],
                "integration": [
                    {
                        "name": "test_calculator_sequence",
                        "description": "测试连续运算",
                        "test_type": "integration",
                        "input_data": {"operations": ["add", "multiply", "subtract"]},
                        "expected_output": "正确处理连续运算",
                        "test_code": """def test_calculator_sequence():
    '''测试连续运算'''
    calculator = Calculator()
    calculator.set_value(10)
    calculator.add(5)  # 15
    calculator.multiply(2)  # 30
    calculator.subtract(10)  # 20
    assert calculator.get_result() == 20""",
                        "file_path": "test_calculator_integration.py"
                    }
                ],
                "e2e": [
                    {
                        "name": "test_user_scenario_basic",
                        "description": "测试用户基本使用场景",
                        "test_type": "e2e",
                        "input_data": {"scenario": "用户输入 5 + 3 = 8"},
                        "expected_output": "正确显示结果",
                        "test_code": """def test_user_scenario_basic():
    '''测试用户基本使用场景'''
    # 模拟用户操作
    # 1. 打开计算器
    # 2. 输入数字
    # 3. 执行运算
    # 4. 验证结果
    pass""",
                        "file_path": "test_calculator_e2e.py"
                    }
                ]
            },
            "coverage_estimate": {
                "unit": 0.85,
                "integration": 0.60,
                "e2e": 0.40,
                "overall": 0.62
            },
            "setup_instructions": "安装: pip install pytest\\n运行: pytest tests/ -v"
        }
    
    def _mock_jest_tests(self) -> Dict:
        """Mock Jest 测试用例"""
        return {
            "framework": "jest",
            "language": "javascript",
            "test_suites": {
                "unit": [
                    {
                        "name": "test addition",
                        "description": "测试加法运算",
                        "test_type": "unit",
                        "input_data": {"a": 5, "b": 3},
                        "expected_output": 8,
                        "test_code": """test('test addition', () => {
  const calculator = new Calculator();
  expect(calculator.add(5, 3)).toBe(8);
});""",
                        "file_path": "calculator.test.js"
                    },
                    {
                        "name": "test subtraction",
                        "description": "测试减法运算",
                        "test_type": "unit",
                        "input_data": {"a": 10, "b": 4},
                        "expected_output": 6,
                        "test_code": """test('test subtraction', () => {
  const calculator = new Calculator();
  expect(calculator.subtract(10, 4)).toBe(6);
});""",
                        "file_path": "calculator.test.js"
                    }
                ],
                "integration": [
                    {
                        "name": "test calculator sequence",
                        "description": "测试连续运算",
                        "test_type": "integration",
                        "input_data": {"operations": ["add", "multiply"]},
                        "expected_output": "正确处理连续运算",
                        "test_code": """test('test calculator sequence', () => {
  const calculator = new Calculator();
  calculator.setValue(10);
  calculator.add(5);
  calculator.multiply(2);
  expect(calculator.getResult()).toBe(30);
});""",
                        "file_path": "calculator.test.js"
                    }
                ],
                "e2e": [
                    {
                        "name": "test user scenario",
                        "description": "测试用户场景",
                        "test_type": "e2e",
                        "input_data": {"scenario": "用户完整操作流程"},
                        "expected_output": "端到端流程正常",
                        "test_code": """describe('E2E Tests', () => {
  test('user can perform calculation', async () => {
    // E2E test implementation
  });
});""",
                        "file_path": "calculator.e2e.test.js"
                    }
                ]
            },
            "coverage_estimate": {
                "unit": 0.80,
                "integration": 0.50,
                "e2e": 0.30,
                "overall": 0.53
            },
            "setup_instructions": "安装: npm install --save-dev jest\\n运行: npm test"
        }
    
    def _mock_junit_tests(self) -> Dict:
        """Mock JUnit 测试用例"""
        return {
            "framework": "junit",
            "language": "java",
            "test_suites": {
                "unit": [
                    {
                        "name": "testAddition",
                        "description": "测试加法运算",
                        "test_type": "unit",
                        "input_data": {"a": 5, "b": 3},
                        "expected_output": 8,
                        "test_code": """@Test
public void testAddition() {
    Calculator calculator = new Calculator();
    assertEquals(8, calculator.add(5, 3));
}""",
                        "file_path": "CalculatorTest.java"
                    },
                    {
                        "name": "testSubtraction",
                        "description": "测试减法运算",
                        "test_type": "unit",
                        "input_data": {"a": 10, "b": 4},
                        "expected_output": 6,
                        "test_code": """@Test
public void testSubtraction() {
    Calculator calculator = new Calculator();
    assertEquals(6, calculator.subtract(10, 4));
}""",
                        "file_path": "CalculatorTest.java"
                    }
                ],
                "integration": [
                    {
                        "name": "testCalculatorSequence",
                        "description": "测试连续运算",
                        "test_type": "integration",
                        "input_data": {"operations": ["add", "multiply"]},
                        "expected_output": "正确处理连续运算",
                        "test_code": """@Test
public void testCalculatorSequence() {
    Calculator calculator = new Calculator();
    calculator.setValue(10);
    calculator.add(5);
    calculator.multiply(2);
    assertEquals(30, calculator.getResult());
}""",
                        "file_path": "CalculatorIntegrationTest.java"
                    }
                ],
                "e2e": [
                    {
                        "name": "testUserScenario",
                        "description": "测试用户场景",
                        "test_type": "e2e",
                        "input_data": {"scenario": "用户完整操作流程"},
                        "expected_output": "端到端流程正常",
                        "test_code": """@Test
public void testUserScenario() {
    // E2E test implementation using Selenium or similar
}""",
                        "file_path": "CalculatorE2ETest.java"
                    }
                ]
            },
            "coverage_estimate": {
                "unit": 0.75,
                "integration": 0.45,
                "e2e": 0.25,
                "overall": 0.48
            },
            "setup_instructions": "运行: mvn test"
        }
    
    def _generate_quality_report(self, test_cases: Dict) -> Dict:
        """生成测试质量报告"""
        test_suites = test_cases.get("test_suites", {})
        coverage = test_cases.get("coverage_estimate", {})
        
        # 计算测试数量
        unit_count = len(test_suites.get("unit", []))
        integration_count = len(test_suites.get("integration", []))
        e2e_count = len(test_suites.get("e2e", []))
        total_count = unit_count + integration_count + e2e_count
        
        # 计算覆盖率分数
        unit_coverage = coverage.get("unit", 0.0)
        integration_coverage = coverage.get("integration", 0.0)
        e2e_coverage = coverage.get("e2e", 0.0)
        overall_coverage = coverage.get("overall", 0.0)
        
        # 综合评分（考虑测试数量和覆盖率）
        score = (
            overall_coverage * 0.6 +  # 覆盖率权重 60%
            min(total_count / 10, 1.0) * 0.3 +  # 测试数量权重 30%
            (1.0 if unit_count > 0 and integration_count > 0 and e2e_count > 0 else 0.5) * 0.1  # 类型完整性权重 10%
        )
        
        return {
            "score": score,
            "total_tests": total_count,
            "test_distribution": {
                "unit": unit_count,
                "integration": integration_count,
                "e2e": e2e_count
            },
            "coverage": {
                "unit": unit_coverage,
                "integration": integration_coverage,
                "e2e": e2e_coverage,
                "overall": overall_coverage
            },
            "recommendations": self._generate_recommendations(test_cases)
        }
    
    def _generate_recommendations(self, test_cases: Dict) -> List[str]:
        """生成测试改进建议"""
        recommendations = []
        
        test_suites = test_cases.get("test_suites", {})
        coverage = test_cases.get("coverage_estimate", {})
        
        # 检查单元测试
        if len(test_suites.get("unit", [])) < 3:
            recommendations.append("建议增加更多单元测试，至少覆盖所有核心函数")
        
        # 检查集成测试
        if len(test_suites.get("integration", [])) < 1:
            recommendations.append("建议添加集成测试，验证模块间交互")
        
        # 检查端到端测试
        if len(test_suites.get("e2e", [])) < 1:
            recommendations.append("建议添加端到端测试，验证用户场景")
        
        # 检查覆盖率
        if coverage.get("overall", 0) < 0.5:
            recommendations.append("测试覆盖率较低，建议提高至 50% 以上")
        
        if coverage.get("unit", 0) < 0.7:
            recommendations.append("单元测试覆盖率建议达到 70% 以上")
        
        return recommendations


# ============================================================
# 导出
# ============================================================

__all__ = [
    "BaseAgent",
    "AgentContext",
    "AgentResult",
    "AgentType",
    "AgentStatus",
    "AgentPluginRegistry",
    "AgentOrchestrator",
    "PluginLoader",
    "registry",
    "global_registry"
]

global_registry = registry
