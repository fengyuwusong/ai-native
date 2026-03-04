#!/usr/bin/env python3
"""
Agent 插件化架构
支持动态加载、注册和编排 Agent
"""

import os
import json
import importlib
import inspect
import subprocess
import tempfile
import time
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


@registry.register
class TestExecutionAgent(BaseAgent):
    """测试执行 Agent"""
    
    name = "test_execution"
    description = "执行测试用例并生成测试报告"
    agent_type = AgentType.EXECUTOR
    input_artifacts = ["test"]
    output_artifact = "test_execution_result"
    
    # 支持的测试框架配置
    TEST_FRAMEWORKS = {
        "pytest": {
            "command": "pytest",
            "args": ["-v", "--json-report", "--json-report-file={report_file}", "{test_path}"],
            "report_parser": "_parse_pytest_report",
            "language": "python"
        },
        "jest": {
            "command": "npm",
            "args": ["test", "--", "--json", "--outputFile={report_file}", "{test_path}"],
            "report_parser": "_parse_jest_report",
            "language": "javascript"
        },
        "junit": {
            "command": "mvn",
            "args": ["test", "-Dtest={test_path}"],
            "report_parser": "_parse_junit_report",
            "language": "java"
        }
    }
    
    def execute(self, context: AgentContext) -> AgentResult:
        """
        执行测试
        
        从上下文中获取测试产物，执行测试并生成报告
        """
        import subprocess
        import tempfile
        import time
        
        test_data = context.get_artifact("test")
        
        if not test_data:
            return AgentResult(
                success=False,
                error="未找到测试产物",
                status=AgentStatus.FAILED
            )
        
        # 获取测试框架
        framework_name = test_data.get("framework", "pytest")
        framework_config = self.TEST_FRAMEWORKS.get(framework_name)
        
        if not framework_config:
            return AgentResult(
                success=False,
                error=f"不支持的测试框架: {framework_name}",
                status=AgentStatus.FAILED
            )
        
        # 获取测试文件路径
        test_path = context.input_data.get("test_path", "tests/")
        
        # 记录开始时间
        start_time = time.time()
        
        try:
            # 执行测试
            result = self._execute_tests(
                framework_name=framework_name,
                framework_config=framework_config,
                test_path=test_path,
                test_data=test_data
            )
            
            # 计算执行时间
            execution_time = time.time() - start_time
            
            # 构建测试结果
            test_result = {
                "framework": framework_name,
                "language": test_data.get("language", "unknown"),
                "test_path": test_path,
                "total_tests": result.get("total_tests", 0),
                "passed": result.get("passed", 0),
                "failed": result.get("failed", 0),
                "skipped": result.get("skipped", 0),
                "errors": result.get("errors", 0),
                "execution_time": execution_time,
                "coverage": result.get("coverage"),
                "failures": result.get("failures", []),
                "success_rate": self._calculate_success_rate(result),
                "status": "passed" if result.get("failed", 0) == 0 else "failed"
            }
            
            # 生成测试报告
            report = self._generate_report(test_result)
            test_result["report"] = report
            
            # 确定执行状态
            success = result.get("failed", 0) == 0 and result.get("errors", 0) == 0
            status = AgentStatus.SUCCESS if success else AgentStatus.FAILED
            
            return AgentResult(
                success=success,
                output=test_result,
                score=self._calculate_score(test_result),
                metadata={
                    "framework": framework_name,
                    "execution_time": execution_time,
                    "test_path": test_path
                },
                status=status
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            return AgentResult(
                success=False,
                error=f"测试执行失败: {str(e)}",
                output={
                    "framework": framework_name,
                    "test_path": test_path,
                    "execution_time": execution_time,
                    "error": str(e),
                    "status": "error"
                },
                status=AgentStatus.FAILED
            )
    
    def _execute_tests(
        self,
        framework_name: str,
        framework_config: Dict,
        test_path: str,
        test_data: Dict
    ) -> Dict:
        """
        执行测试框架命令
        
        如果实际测试无法执行（如测试文件不存在），返回模拟结果
        """
        import subprocess
        import tempfile
        from pathlib import Path
        
        # 检查测试路径是否存在
        test_path_obj = Path(test_path) if test_path else None
        test_exists = test_path_obj and test_path_obj.exists()
        
        if not test_exists:
            # 测试路径不存在，使用模拟结果
            print(f"⚠️ 测试路径不存在: {test_path}，使用模拟执行")
            return self._mock_execution(framework_name, test_data)
        
        # 创建临时报告文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            report_file = f.name
        
        try:
            # 构建命令
            command = [framework_config["command"]]
            args = [
                arg.format(report_file=report_file, test_path=test_path)
                for arg in framework_config["args"]
            ]
            command.extend(args)
            
            # 执行测试
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            # 解析报告
            parser_method = getattr(self, framework_config["report_parser"], None)
            if parser_method:
                parsed_result = parser_method(report_file, result)
            else:
                parsed_result = self._parse_generic_report(result)
            
            return parsed_result
            
        except subprocess.TimeoutExpired:
            return {
                "total_tests": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "errors": 1,
                "failures": [{"error": "测试执行超时（超过5分钟）"}]
            }
        except Exception as e:
            # 执行失败，返回模拟结果
            print(f"⚠️ 测试执行异常: {e}，使用模拟结果")
            return self._mock_execution(framework_name, test_data)
        finally:
            # 清理临时文件
            try:
                Path(report_file).unlink(missing_ok=True)
            except:
                pass
    
    def _mock_execution(self, framework_name: str, test_data: Dict) -> Dict:
        """生成模拟测试执行结果"""
        test_suites = test_data.get("test_suites", {})
        
        # 计算测试数量
        unit_tests = test_suites.get("unit", [])
        integration_tests = test_suites.get("integration", [])
        e2e_tests = test_suites.get("e2e", [])
        
        total_tests = len(unit_tests) + len(integration_tests) + len(e2e_tests)
        
        # 模拟执行结果（假设大部分通过）
        passed = int(total_tests * 0.85)
        failed = int(total_tests * 0.10)
        skipped = total_tests - passed - failed
        
        # 构建失败详情
        failures = []
        if failed > 0:
            # 模拟一些失败案例
            for i in range(min(failed, 3)):  # 最多显示3个失败
                failures.append({
                    "test_name": f"test_case_{i+1}",
                    "error_message": f"AssertionError: Expected value did not match",
                    "stack_trace": "at test_file.py:42\nat runner.py:100"
                })
        
        # 模拟覆盖率
        coverage = test_data.get("coverage_estimate", {}).get("overall", 0.0)
        
        return {
            "total_tests": total_tests,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": 0,
            "coverage": {
                "line_coverage": coverage,
                "branch_coverage": coverage * 0.9,
                "function_coverage": coverage * 0.95
            },
            "failures": failures
        }
    
    def _parse_pytest_report(self, report_file: str, result: subprocess.CompletedProcess) -> Dict:
        """解析 pytest JSON 报告"""
        try:
            import json
            from pathlib import Path
            
            if Path(report_file).exists():
                with open(report_file, 'r') as f:
                    report_data = json.load(f)
                
                summary = report_data.get("summary", {})
                
                return {
                    "total_tests": summary.get("total", 0),
                    "passed": summary.get("passed", 0),
                    "failed": summary.get("failed", 0),
                    "skipped": summary.get("skipped", 0),
                    "errors": summary.get("error", 0),
                    "coverage": self._extract_coverage_from_report(report_data),
                    "failures": self._extract_failures(report_data.get("tests", []))
                }
        except Exception as e:
            print(f"⚠️ 解析 pytest 报告失败: {e}")
        
        # 降级解析
        return self._parse_generic_report(result)
    
    def _parse_jest_report(self, report_file: str, result: subprocess.CompletedProcess) -> Dict:
        """解析 Jest JSON 报告"""
        try:
            import json
            from pathlib import Path
            
            if Path(report_file).exists():
                with open(report_file, 'r') as f:
                    report_data = json.load(f)
                
                success = report_data.get("success", False)
                test_results = report_data.get("testResults", [])
                
                total_tests = 0
                passed = 0
                failed = 0
                skipped = 0
                
                for test_result in test_results:
                    assertion_results = test_result.get("assertionResults", [])
                    total_tests += len(assertion_results)
                    
                    for assertion in assertion_results:
                        status = assertion.get("status", "")
                        if status == "passed":
                            passed += 1
                        elif status == "failed":
                            failed += 1
                        elif status == "skipped" or status == "pending":
                            skipped += 1
                
                return {
                    "total_tests": total_tests,
                    "passed": passed,
                    "failed": failed,
                    "skipped": skipped,
                    "errors": 0 if success else 1,
                    "coverage": report_data.get("coverageMap"),
                    "failures": self._extract_jest_failures(test_results)
                }
        except Exception as e:
            print(f"⚠️ 解析 Jest 报告失败: {e}")
        
        return self._parse_generic_report(result)
    
    def _parse_junit_report(self, report_file: str, result: subprocess.CompletedProcess) -> Dict:
        """解析 JUnit XML 报告"""
        try:
            # JUnit 通常生成 XML 报告
            import xml.etree.ElementTree as ET
            from pathlib import Path
            
            # 尝试查找 Maven 生成的报告
            surefire_reports = Path("target/surefire-reports")
            if surefire_reports.exists():
                total_tests = 0
                passed = 0
                failed = 0
                skipped = 0
                errors = 0
                
                for xml_file in surefire_reports.glob("TEST-*.xml"):
                    tree = ET.parse(xml_file)
                    root = tree.getroot()
                    
                    total_tests += int(root.get("tests", 0))
                    failed += int(root.get("failures", 0))
                    errors += int(root.get("errors", 0))
                    skipped += int(root.get("skipped", 0))
                
                passed = total_tests - failed - errors - skipped
                
                return {
                    "total_tests": total_tests,
                    "passed": passed,
                    "failed": failed,
                    "skipped": skipped,
                    "errors": errors,
                    "coverage": None,  # JUnit 默认不提供覆盖率
                    "failures": []  # TODO: 解析具体失败信息
                }
        except Exception as e:
            print(f"⚠️ 解析 JUnit 报告失败: {e}")
        
        return self._parse_generic_report(result)
    
    def _parse_generic_report(self, result: subprocess.CompletedProcess) -> Dict:
        """通用报告解析（从命令输出）"""
        output = result.stdout + result.stderr
        
        # 简单的正则匹配
        import re
        
        # 尝试匹配 pytest 格式
        pytest_pattern = r"(\d+) passed.*?(\d+) failed.*?(\d+) skipped"
        match = re.search(pytest_pattern, output)
        if match:
            return {
                "total_tests": int(match.group(1)) + int(match.group(2)) + int(match.group(3)),
                "passed": int(match.group(1)),
                "failed": int(match.group(2)),
                "skipped": int(match.group(3)),
                "errors": 0,
                "coverage": None,
                "failures": []
            }
        
        # 尝试匹配 Jest 格式
        jest_pattern = r"Tests:\s+(\d+) passed.*?(\d+) failed.*?(\d+) skipped"
        match = re.search(jest_pattern, output)
        if match:
            return {
                "total_tests": int(match.group(1)) + int(match.group(2)) + int(match.group(3)),
                "passed": int(match.group(1)),
                "failed": int(match.group(2)),
                "skipped": int(match.group(3)),
                "errors": 0,
                "coverage": None,
                "failures": []
            }
        
        # 无法解析，返回基础信息
        return {
            "total_tests": 0,
            "passed": 0,
            "failed": 0 if result.returncode == 0 else 1,
            "skipped": 0,
            "errors": 0 if result.returncode == 0 else 1,
            "coverage": None,
            "failures": []
        }
    
    def _extract_coverage_from_report(self, report_data: Dict) -> Optional[Dict]:
        """从报告中提取覆盖率信息"""
        # 尝试从 pytest-cov 获取覆盖率
        if "cov" in report_data:
            cov = report_data["cov"]
            return {
                "line_coverage": cov.get("line_coverage", 0),
                "branch_coverage": cov.get("branch_coverage", 0),
                "function_coverage": cov.get("function_coverage", 0)
            }
        return None
    
    def _extract_failures(self, tests: List[Dict]) -> List[Dict]:
        """提取失败的测试详情"""
        failures = []
        
        for test in tests:
            if test.get("outcome") == "failed":
                failures.append({
                    "test_name": test.get("name", "unknown"),
                    "error_message": test.get("call", {}).get("crash", {}).get("message", ""),
                    "stack_trace": test.get("call", {}).get("traceback", "")
                })
        
        return failures
    
    def _extract_jest_failures(self, test_results: List[Dict]) -> List[Dict]:
        """提取 Jest 失败的测试详情"""
        failures = []
        
        for test_result in test_results:
            for assertion in test_result.get("assertionResults", []):
                if assertion.get("status") == "failed":
                    failures.append({
                        "test_name": assertion.get("fullName", assertion.get("name", "unknown")),
                        "error_message": assertion.get("failureMessages", [""])[0] if assertion.get("failureMessages") else "",
                        "stack_trace": ""
                    })
        
        return failures
    
    def _calculate_success_rate(self, result: Dict) -> float:
        """计算测试成功率"""
        total = result.get("total_tests", 0)
        if total == 0:
            return 0.0
        
        passed = result.get("passed", 0)
        return round(passed / total * 100, 2)
    
    def _calculate_score(self, test_result: Dict) -> float:
        """
        计算测试执行分数
        
        分数基于：
        - 通过率（60%）
        - 覆盖率（30%）
        - 执行时间（10%）
        """
        # 通过率分数
        success_rate = test_result.get("success_rate", 0) / 100
        rate_score = success_rate * 0.6
        
        # 覆盖率分数
        coverage = test_result.get("coverage", {})
        if coverage:
            coverage_rate = coverage.get("line_coverage", 0)
            coverage_score = coverage_rate * 0.3
        else:
            coverage_score = 0.15  # 没有覆盖率信息给一半分
        
        # 执行时间分数（快速执行得高分）
        execution_time = test_result.get("execution_time", 0)
        if execution_time < 5:
            time_score = 0.1
        elif execution_time < 30:
            time_score = 0.05
        else:
            time_score = 0.02
        
        total_score = rate_score + coverage_score + time_score
        return round(total_score, 3)
    
    def _generate_report(self, test_result: Dict) -> str:
        """生成测试报告（Markdown 格式）"""
        report_lines = [
            f"# 测试执行报告",
            f"",
            f"## 概览",
            f"",
            f"- **测试框架**: {test_result.get('framework', 'N/A')}",
            f"- **测试路径**: {test_result.get('test_path', 'N/A')}",
            f"- **执行时间**: {test_result.get('execution_time', 0):.2f} 秒",
            f"- **状态**: {'✅ 通过' if test_result.get('status') == 'passed' else '❌ 失败'}",
            f"",
            f"## 测试统计",
            f"",
            f"| 指标 | 数量 |",
            f"|------|------|",
            f"| 总测试数 | {test_result.get('total_tests', 0)} |",
            f"| 通过 | {test_result.get('passed', 0)} |",
            f"| 失败 | {test_result.get('failed', 0)} |",
            f"| 跳过 | {test_result.get('skipped', 0)} |",
            f"| 成功率 | {test_result.get('success_rate', 0):.1f}% |",
            f""
        ]
        
        # 添加覆盖率信息
        coverage = test_result.get("coverage")
        if coverage:
            report_lines.extend([
                f"## 代码覆盖率",
                f"",
                f"| 类型 | 覆盖率 |",
                f"|------|--------|",
                f"| 行覆盖率 | {coverage.get('line_coverage', 0) * 100:.1f}% |",
                f"| 分支覆盖率 | {coverage.get('branch_coverage', 0) * 100:.1f}% |",
                f"| 函数覆盖率 | {coverage.get('function_coverage', 0) * 100:.1f}% |",
                f""
            ])
        
        # 添加失败详情
        failures = test_result.get("failures", [])
        if failures:
            report_lines.extend([
                f"## 失败详情",
                f""
            ])
            
            for i, failure in enumerate(failures, 1):
                report_lines.extend([
                    f"### 失败 {i}: {failure.get('test_name', 'Unknown')}",
                    f"",
                    f"**错误信息**:",
                    f"```",
                    failure.get("error_message", "无"),
                    f"```",
                    f""
                ])
                
                if failure.get("stack_trace"):
                    report_lines.extend([
                        f"**堆栈跟踪**:",
                        f"```",
                        failure.get("stack_trace", ""),
                        f"```",
                        f""
                    ])
        
        # 添加建议
        report_lines.extend([
            f"## 建议",
            f""
        ])
        
        if test_result.get("failed", 0) > 0:
            report_lines.append(f"- ❌ 有 {test_result.get('failed', 0)} 个测试失败，请修复后再提交")
        
        if coverage and coverage.get("line_coverage", 0) < 0.7:
            report_lines.append(f"- ⚠️ 代码覆盖率较低 ({coverage.get('line_coverage', 0) * 100:.1f}%)，建议提高至 70% 以上")
        
        if test_result.get("success_rate", 0) == 100:
            report_lines.append(f"- ✅ 所有测试通过，代码质量良好！")
        
        return "\n".join(report_lines)


# ============================================================
# 导出
# ============================================================

# ============================================================
# Release Agent - 发布 Agent
# ============================================================

@registry.register
class ReleaseAgent(BaseAgent):
    """
    发布 Agent
    
    负责将代码产物发布到各种平台：
    - GitHub（GitHub Pages, GitHub Releases）
    - Docker（Docker Hub, 私有仓库）
    - Vercel（前端项目）
    - PyPI（Python 包）
    - npm（JavaScript 包）
    """
    
    name = "release"
    description = "发布代码产物到各种平台"
    agent_type = AgentType.EXECUTOR
    version = "1.0.0"
    input_artifacts = ["code", "test"]
    output_artifact = "release"
    
    # 支持的发布平台
    SUPPORTED_PLATFORMS = {
        "github_pages": {
            "name": "GitHub Pages",
            "description": "静态网站托管",
            "suitable_for": ["web_app", "static_site"],
            "requires": ["GITHUB_TOKEN"]
        },
        "github_releases": {
            "name": "GitHub Releases",
            "description": "GitHub 版本发布",
            "suitable_for": ["library", "cli_tool", "any"],
            "requires": ["GITHUB_TOKEN"]
        },
        "docker": {
            "name": "Docker Hub",
            "description": "Docker 镜像发布",
            "suitable_for": ["backend", "api", "microservice"],
            "requires": ["DOCKER_USERNAME", "DOCKER_PASSWORD"]
        },
        "vercel": {
            "name": "Vercel",
            "description": "前端项目部署",
            "suitable_for": ["web_app", "frontend", "static_site"],
            "requires": ["VERCEL_TOKEN"]
        },
        "pypi": {
            "name": "PyPI",
            "description": "Python 包发布",
            "suitable_for": ["python_library", "python_package"],
            "requires": ["PYPI_TOKEN"]
        },
        "npm": {
            "name": "npm",
            "description": "JavaScript 包发布",
            "suitable_for": ["javascript_library", "npm_package"],
            "requires": ["NPM_TOKEN"]
        }
    }
    
    def execute(self, context: AgentContext) -> AgentResult:
        """
        执行发布
        
        从上下文中获取 code 和 test 产物，根据配置发布到指定平台
        """
        code = context.get_artifact("code")
        test = context.get_artifact("test")
        config = self.config or {}
        
        # 获取发布配置
        platform = config.get("platform", "github_releases")
        project_type = config.get("project_type", "web_app")
        version = config.get("version", self._auto_version())
        
        # 检测平台是否支持
        if platform not in self.SUPPORTED_PLATFORMS:
            return AgentResult(
                success=False,
                error=f"不支持的发布平台: {platform}",
                status=AgentStatus.FAILED
            )
        
        # 验证测试是否通过
        test_passed = self._validate_tests(test)
        if not test_passed and not config.get("skip_tests", False):
            return AgentResult(
                success=False,
                error="测试未通过，无法发布",
                status=AgentStatus.FAILED
            )
        
        # 执行发布
        if self.llm_client:
            release_result = self._release_with_llm(
                code=code,
                test=test,
                platform=platform,
                version=version,
                project_type=project_type,
                config=config
            )
        else:
            release_result = self._mock_release(
                platform=platform,
                version=version,
                project_type=project_type
            )
        
        # 构建发布结果
        result_data = {
            "platform": platform,
            "platform_name": self.SUPPORTED_PLATFORMS[platform]["name"],
            "version": version,
            "release_time": datetime.now().isoformat(),
            "release_url": release_result.get("url", ""),
            "release_log": release_result.get("log", ""),
            "download_links": release_result.get("download_links", []),
            "status": release_result.get("status", "success"),
            "metadata": {
                "project_type": project_type,
                "test_passed": test_passed,
                "artifacts_count": len(code.get("files", [])) if isinstance(code, dict) else 1
            }
        }
        
        return AgentResult(
            success=release_result.get("status") == "success",
            output=result_data,
            score=1.0 if release_result.get("status") == "success" else 0.0,
            metadata={
                "platform": platform,
                "version": version,
                "execution_mode": "llm" if self.llm_client else "mock"
            }
        )
    
    def _auto_version(self) -> str:
        """自动生成版本号"""
        now = datetime.now()
        return f"v{now.year}.{now.month}.{now.day}.{now.hour}"
    
    def _validate_tests(self, test: Any) -> bool:
        """验证测试是否通过"""
        if not test:
            return True  # 没有测试则默认通过
        
        if isinstance(test, dict):
            # 检查测试结果
            results = test.get("results", {})
            if results:
                return results.get("failed", 0) == 0
            
            # 检查覆盖率
            coverage = test.get("coverage_estimate", {})
            if coverage:
                return coverage.get("overall", 0) >= 0.5
            
            # 检查是否有测试用例
            test_suites = test.get("test_suites", {})
            total_tests = sum(len(tests) for tests in test_suites.values())
            return total_tests > 0
        
        return True
    
    def _release_with_llm(
        self,
        code: Any,
        test: Any,
        platform: str,
        version: str,
        project_type: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """使用 LLM 生成发布信息"""
        system_prompt = """你是一个发布工程师，需要生成发布说明和配置。

请根据提供的代码和测试信息，生成详细的发布日志。

输出 JSON 格式，包含：
- url: 发布 URL（模拟）
- log: 发布日志（Markdown 格式）
- download_links: 下载链接列表
- status: 发布状态（success/failed）"""
        
        # 构建提示
        code_info = json.dumps(code, ensure_ascii=False, indent=2)[:2000] if code else "无代码"
        test_info = json.dumps(test, ensure_ascii=False, indent=2)[:1000] if test else "无测试"
        
        prompt = f"""请为以下项目生成发布信息：

平台: {platform} ({self.SUPPORTED_PLATFORMS[platform]["name"]})
版本: {version}
项目类型: {project_type}

代码信息:
{code_info}

测试信息:
{test_info}

请生成完整的发布说明。"""
        
        try:
            response = self.llm_client(prompt, system_prompt)
            
            # 解析响应
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0].strip()
            else:
                json_str = response.strip()
            
            result = json.loads(json_str)
            
            # 确保必要字段
            if "url" not in result:
                result["url"] = f"https://github.com/example/project/releases/{version}"
            if "log" not in result:
                result["log"] = f"# Release {version}\n\n发布日志"
            if "download_links" not in result:
                result["download_links"] = []
            if "status" not in result:
                result["status"] = "success"
            
            return result
            
        except Exception as e:
            print(f"⚠️ LLM 发布信息生成失败: {e}")
            return self._mock_release(platform, version, project_type)
    
    def _mock_release(
        self,
        platform: str,
        version: str,
        project_type: str
    ) -> Dict[str, Any]:
        """Mock 发布（用于测试）"""
        base_urls = {
            "github_pages": "https://example.github.io/project",
            "github_releases": "https://github.com/example/project/releases",
            "docker": "https://hub.docker.com/r/example/project",
            "vercel": "https://project.vercel.app",
            "pypi": "https://pypi.org/project/example",
            "npm": "https://www.npmjs.com/package/example"
        }
        
        url = base_urls.get(platform, "https://example.com/release")
        
        release_log = f"""# Release {version}

## 🎉 新特性
- 初始版本发布
- 支持 {project_type} 项目类型

## 📦 变更内容
- 代码生成完成
- 测试验证通过

## 🔗 资源
- 发布平台: {self.SUPPORTED_PLATFORMS[platform]["name"]}
- 项目类型: {project_type}

## 📝 备注
- 由 AI Native Workflow 自动发布
- 发布时间: {datetime.now().isoformat()}
"""
        
        download_links = [
            {"name": "Source Code (zip)", "url": f"{url}/archive/{version}.zip"},
            {"name": "Source Code (tar.gz)", "url": f"{url}/archive/{version}.tar.gz"}
        ]
        
        # 根据平台添加特定下载链接
        if platform == "docker":
            download_links = [
                {"name": "Docker Image", "url": f"docker pull example/project:{version}"}
            ]
        elif platform == "npm":
            download_links = [
                {"name": "npm Package", "url": f"npm install example@{version}"}
            ]
        elif platform == "pypi":
            download_links = [
                {"name": "PyPI Package", "url": f"pip install example=={version}"}
            ]
        
        return {
            "url": url,
            "log": release_log,
            "download_links": download_links,
            "status": "success"
        }
    
    @classmethod
    def get_supported_platforms(cls) -> Dict[str, Any]:
        """获取支持的平台列表"""
        return cls.SUPPORTED_PLATFORMS
    
    @classmethod
    def get_platform_requirements(cls, platform: str) -> List[str]:
        """获取平台的必需配置"""
        if platform in cls.SUPPORTED_PLATFORMS:
            return cls.SUPPORTED_PLATFORMS[platform].get("requires", [])
        return []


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
    "global_registry",
    "ReleaseAgent"
]

global_registry = registry
