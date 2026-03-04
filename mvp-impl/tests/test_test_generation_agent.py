#!/usr/bin/env python3
"""
测试用例生成 Agent 单元测试
"""

import pytest
import json
import sys
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent_plugin import (
    TestGenerationAgent,
    AgentContext,
    AgentResult,
    AgentType,
    AgentStatus,
    registry
)


class TestTestGenerationAgent:
    """TestGenerationAgent 测试类"""
    
    @pytest.fixture
    def agent(self):
        """创建 Agent 实例"""
        return TestGenerationAgent()
    
    @pytest.fixture
    def context_with_code(self):
        """创建包含代码产物的上下文"""
        return AgentContext(
            workflow_id="test-workflow",
            input_data={},
            artifacts={
                "design": {
                    "title": "网页计算器",
                    "architecture": "单页面应用",
                    "modules": ["Calculator", "UI"]
                },
                "code": {
                    "files": [
                        {
                            "path": "calculator.py",
                            "content": """
class Calculator:
    def add(self, a, b):
        return a + b
    
    def subtract(self, a, b):
        return a - b
    
    def multiply(self, a, b):
        return a * b
    
    def divide(self, a, b):
        if b == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return a / b
"""
                        }
                    ]
                }
            }
        )
    
    @pytest.fixture
    def context_with_js_code(self):
        """创建包含 JavaScript 代码产物的上下文"""
        return AgentContext(
            workflow_id="test-workflow-js",
            input_data={},
            artifacts={
                "design": {
                    "title": "Calculator App",
                    "architecture": "Single Page Application"
                },
                "code": {
                    "files": [
                        {
                            "path": "calculator.js",
                            "content": """
class Calculator {
    add(a, b) {
        return a + b;
    }
    
    subtract(a, b) {
        return a - b;
    }
    
    multiply(a, b) {
        return a * b;
    }
    
    divide(a, b) {
        if (b === 0) {
            throw new Error('Cannot divide by zero');
        }
        return a / b;
    }
}

module.exports = Calculator;
"""
                        }
                    ]
                }
            }
        )
    
    @pytest.fixture
    def context_with_java_code(self):
        """创建包含 Java 代码产物的上下文"""
        return AgentContext(
            workflow_id="test-workflow-java",
            input_data={},
            artifacts={
                "design": {
                    "title": "Calculator App",
                    "architecture": "Java Application"
                },
                "code": {
                    "files": [
                        {
                            "path": "Calculator.java",
                            "content": """
public class Calculator {
    public int add(int a, int b) {
        return a + b;
    }
    
    public int subtract(int a, int b) {
        return a - b;
    }
    
    public int multiply(int a, int b) {
        return a * b;
    }
    
    public int divide(int a, int b) {
        if (b == 0) {
            throw new ArithmeticException("Cannot divide by zero");
        }
        return a / b;
    }
}
"""
                        }
                    ]
                }
            }
        )
    
    def test_agent_registration(self):
        """测试 Agent 注册"""
        # 检查 TestGenerationAgent 是否已注册
        agent_classes = {cls.name: cls for cls in registry._agents.values()}
        assert "test_generation" in agent_classes
        assert agent_classes["test_generation"] == TestGenerationAgent
    
    def test_agent_properties(self, agent):
        """测试 Agent 属性"""
        assert agent.name == "test_generation"
        assert agent.description == "根据代码产物生成测试用例"
        assert agent.agent_type == AgentType.GENERATOR
        assert "design" in agent.input_artifacts
        assert "code" in agent.input_artifacts
        assert agent.output_artifact == "test"
    
    def test_agent_info(self, agent):
        """测试 Agent 信息"""
        info = agent.get_info()
        
        assert info["name"] == "test_generation"
        assert info["type"] == "generator"
        assert "design" in info["input_artifacts"]
        assert "code" in info["input_artifacts"]
        assert info["output_artifact"] == "test"
    
    def test_validate_input_success(self, agent, context_with_code):
        """测试输入验证成功"""
        assert agent.validate_input(context_with_code) is True
    
    def test_validate_input_failure(self, agent):
        """测试输入验证失败"""
        # 缺少 code 产物
        context = AgentContext(
            workflow_id="test",
            input_data={},
            artifacts={"design": {}}
        )
        assert agent.validate_input(context) is False
    
    def test_execute_with_python_code(self, agent, context_with_code):
        """测试使用 Python 代码执行测试生成"""
        result = agent.execute(context_with_code)
        
        # 验证基本结果
        assert isinstance(result, AgentResult)
        assert result.success is True
        assert result.output is not None
        assert result.status == AgentStatus.SUCCESS
        
        # 验证输出结构
        output = result.output
        assert "framework" in output
        assert output["framework"] == "pytest"
        assert "language" in output
        assert output["language"] == "python"
        assert "test_suites" in output
        assert "coverage_estimate" in output
        assert "setup_instructions" in output
        
        # 验证测试套件
        test_suites = output["test_suites"]
        assert "unit" in test_suites
        assert "integration" in test_suites
        assert "e2e" in test_suites
        
        # 验证至少有一些单元测试
        assert len(test_suites["unit"]) > 0
        
        # 验证测试用例结构
        for test_case in test_suites["unit"]:
            assert "name" in test_case
            assert "description" in test_case
            assert "test_type" in test_case
            assert "test_code" in test_case
            assert "file_path" in test_case
    
    def test_execute_with_javascript_code(self, agent, context_with_js_code):
        """测试使用 JavaScript 代码执行测试生成"""
        result = agent.execute(context_with_js_code)
        
        assert result.success is True
        assert result.output["framework"] == "jest"
        assert result.output["language"] == "javascript"
    
    def test_execute_with_java_code(self, agent, context_with_java_code):
        """测试使用 Java 代码执行测试生成"""
        result = agent.execute(context_with_java_code)
        
        assert result.success is True
        assert result.output["framework"] == "junit"
        assert result.output["language"] == "java"
    
    def test_detect_language_python(self, agent):
        """测试检测 Python 语言"""
        code = {"files": [{"path": "main.py", "content": "def hello(): pass"}]}
        assert agent._detect_language(code) == "python"
    
    def test_detect_language_javascript(self, agent):
        """测试检测 JavaScript 语言"""
        code = {"files": [{"path": "main.js", "content": "function hello() {}"}]}
        assert agent._detect_language(code) == "javascript"
    
    def test_detect_language_java(self, agent):
        """测试检测 Java 语言"""
        code = {"files": [{"path": "Main.java", "content": "public class Main {}"}]}
        assert agent._detect_language(code) == "java"
    
    def test_detect_language_default(self, agent):
        """测试默认语言检测"""
        code = {"files": []}
        assert agent._detect_language(code) == "python"
    
    def test_generate_quality_report(self, agent):
        """测试生成质量报告"""
        test_cases = {
            "test_suites": {
                "unit": [{"name": "test1"}, {"name": "test2"}, {"name": "test3"}],
                "integration": [{"name": "test1"}],
                "e2e": [{"name": "test1"}]
            },
            "coverage_estimate": {
                "unit": 0.85,
                "integration": 0.60,
                "e2e": 0.40,
                "overall": 0.62
            }
        }
        
        report = agent._generate_quality_report(test_cases)
        
        assert "score" in report
        assert 0 <= report["score"] <= 1
        assert "total_tests" in report
        assert report["total_tests"] == 5
        assert "test_distribution" in report
        assert "coverage" in report
        assert "recommendations" in report
        assert isinstance(report["recommendations"], list)
    
    def test_mock_pytest_tests(self, agent):
        """测试 Mock pytest 测试生成"""
        mock_tests = agent._mock_pytest_tests()
        
        assert mock_tests["framework"] == "pytest"
        assert mock_tests["language"] == "python"
        assert len(mock_tests["test_suites"]["unit"]) > 0
        assert "coverage_estimate" in mock_tests
        assert "setup_instructions" in mock_tests
    
    def test_mock_jest_tests(self, agent):
        """测试 Mock Jest 测试生成"""
        mock_tests = agent._mock_jest_tests()
        
        assert mock_tests["framework"] == "jest"
        assert mock_tests["language"] == "javascript"
        assert "test_suites" in mock_tests
    
    def test_mock_junit_tests(self, agent):
        """测试 Mock JUnit 测试生成"""
        mock_tests = agent._mock_junit_tests()
        
        assert mock_tests["framework"] == "junit"
        assert mock_tests["language"] == "java"
        assert "test_suites" in mock_tests
    
    def test_build_system_prompt(self, agent):
        """测试构建系统提示"""
        framework = agent.TEST_FRAMEWORKS["python"]
        prompt = agent._build_system_prompt(framework)
        
        assert "pytest" in prompt
        assert "单元测试" in prompt
        assert "集成测试" in prompt
        assert "端到端测试" in prompt
    
    def test_build_user_prompt(self, agent):
        """测试构建用户提示"""
        framework = agent.TEST_FRAMEWORKS["python"]
        design = {"title": "测试项目"}
        code = {"files": [{"path": "main.py", "content": "print('hello')"}]}
        
        prompt = agent._build_prompt(design, code, framework)
        
        assert "技术设计" in prompt
        assert "代码实现" in prompt
        assert "pytest" in prompt
    
    def test_parse_response_with_json_block(self, agent):
        """测试解析包含 JSON 块的响应"""
        response = """
这是一个测试响应。

```json
{
  "framework": "pytest",
  "language": "python",
  "test_suites": {
    "unit": []
  }
}
```
"""
        framework = agent.TEST_FRAMEWORKS["python"]
        result = agent._parse_response(response, framework)
        
        assert result["framework"] == "pytest"
        assert result["language"] == "python"
    
    def test_parse_response_plain_json(self, agent):
        """测试解析纯 JSON 响应"""
        response = '{"framework": "pytest", "language": "python", "test_suites": {"unit": []}}'
        
        framework = agent.TEST_FRAMEWORKS["python"]
        result = agent._parse_response(response, framework)
        
        assert result["framework"] == "pytest"
    
    def test_parse_response_fallback(self, agent):
        """测试解析失败时的降级处理"""
        response = "Invalid JSON response"
        
        framework = agent.TEST_FRAMEWORKS["python"]
        result = agent._parse_response(response, framework)
        
        # 应该返回 Mock 测试
        assert "framework" in result
        assert "test_suites" in result
    
    def test_generate_recommendations(self, agent):
        """测试生成改进建议"""
        test_cases = {
            "test_suites": {
                "unit": [],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "overall": 0.3,
                "unit": 0.4
            }
        }
        
        recommendations = agent._generate_recommendations(test_cases)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        # 应该包含添加测试的建议
        assert any("单元测试" in r or "集成测试" in r or "端到端测试" in r for r in recommendations)


class TestTestGenerationAgentIntegration:
    """测试生成 Agent 集成测试"""
    
    @pytest.fixture
    def agent(self):
        """创建 Agent 实例"""
        return TestGenerationAgent()
    
    def test_full_workflow_python(self, agent):
        """测试完整的 Python 测试生成工作流"""
        context = AgentContext(
            workflow_id="integration-test",
            input_data={},
            artifacts={
                "design": {
                    "title": "Calculator",
                    "modules": ["Calculator"]
                },
                "code": {
                    "files": [
                        {
                            "path": "calculator.py",
                            "content": """
class Calculator:
    def add(self, a, b):
        return a + b
"""
                        }
                    ]
                }
            }
        )
        
        # 验证输入
        assert agent.validate_input(context)
        
        # 执行测试生成
        result = agent.execute(context)
        
        # 验证结果
        assert result.success is True
        assert result.output is not None
        assert result.score > 0
        assert "quality_report" in result.metadata
        
        # 验证质量报告
        quality_report = result.metadata["quality_report"]
        assert "score" in quality_report
        assert "total_tests" in quality_report
        assert "recommendations" in quality_report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
