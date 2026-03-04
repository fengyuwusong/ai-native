#!/usr/bin/env python3
"""
测试执行 Agent 单元测试
"""

import pytest
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent_plugin import (
    TestExecutionAgent,
    AgentContext,
    AgentResult,
    AgentStatus,
    registry
)


class TestTestExecutionAgent:
    """测试执行 Agent 测试"""
    
    @pytest.fixture
    def agent(self):
        """创建测试执行 Agent 实例"""
        return TestExecutionAgent()
    
    @pytest.fixture
    def mock_test_cases_pytest(self):
        """Mock pytest 测试用例"""
        return {
            "framework": "pytest",
            "language": "python",
            "test_suites": {
                "unit": [
                    {
                        "name": "test_addition",
                        "test_code": "def test_addition(): assert 1+1 == 2",
                        "file_path": "test_calculator.py"
                    },
                    {
                        "name": "test_subtraction",
                        "test_code": "def test_subtraction(): assert 5-3 == 2",
                        "file_path": "test_calculator.py"
                    }
                ],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "unit": 0.85,
                "integration": 0.0,
                "e2e": 0.0,
                "overall": 0.85
            }
        }
    
    @pytest.fixture
    def mock_test_cases_jest(self):
        """Mock Jest 测试用例"""
        return {
            "framework": "jest",
            "language": "javascript",
            "test_suites": {
                "unit": [
                    {
                        "name": "test addition",
                        "test_code": "test('addition', () => { expect(1+1).toBe(2); });",
                        "file_path": "calculator.test.js"
                    }
                ],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "unit": 0.80,
                "integration": 0.0,
                "e2e": 0.0,
                "overall": 0.80
            }
        }
    
    @pytest.fixture
    def mock_test_cases_junit(self):
        """Mock JUnit 测试用例"""
        return {
            "framework": "junit",
            "language": "java",
            "test_suites": {
                "unit": [
                    {
                        "name": "testAddition",
                        "test_code": "@Test public void testAddition() { assertEquals(2, 1+1); }",
                        "file_path": "CalculatorTest.java"
                    }
                ],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "unit": 0.75,
                "integration": 0.0,
                "e2e": 0.0,
                "overall": 0.75
            }
        }
    
    def test_agent_registration(self):
        """测试 Agent 注册"""
        # 验证 Agent 已注册
        agent_info = registry.get("test_execution")
        assert agent_info is not None
        assert agent_info.name == "test_execution"
        assert agent_info.description == "执行测试用例并生成测试报告"
        assert agent_info.agent_type.value == "executor"
    
    def test_agent_info(self, agent):
        """测试 Agent 信息"""
        info = agent.get_info()
        
        assert info["name"] == "test_execution"
        assert info["description"] == "执行测试用例并生成测试报告"
        assert info["type"] == "executor"
        assert "test" in info["input_artifacts"]
        assert info["output_artifact"] == "test_execution_result"
    
    def test_execute_with_pytest(self, agent, mock_test_cases_pytest):
        """测试使用 pytest 执行"""
        context = AgentContext(
            workflow_id="test_wf_001",
            input_data={"test_path": "tests/"},
            artifacts={"test": mock_test_cases_pytest}
        )
        
        result = agent.execute(context)
        
        assert isinstance(result, AgentResult)
        assert result.success is not None
        assert result.output is not None
        assert result.output["framework"] == "pytest"
        assert "total_tests" in result.output
        assert "passed" in result.output
        assert "failed" in result.output
        assert "execution_time" in result.output
        assert "report" in result.output
    
    def test_execute_with_jest(self, agent, mock_test_cases_jest):
        """测试使用 Jest 执行"""
        context = AgentContext(
            workflow_id="test_wf_002",
            input_data={"test_path": "tests/"},
            artifacts={"test": mock_test_cases_jest}
        )
        
        result = agent.execute(context)
        
        assert result.output["framework"] == "jest"
        assert result.output["language"] == "javascript"
    
    def test_execute_with_junit(self, agent, mock_test_cases_junit):
        """测试使用 JUnit 执行"""
        context = AgentContext(
            workflow_id="test_wf_003",
            input_data={"test_path": "src/test/java/"},
            artifacts={"test": mock_test_cases_junit}
        )
        
        result = agent.execute(context)
        
        assert result.output["framework"] == "junit"
        assert result.output["language"] == "java"
    
    def test_execute_without_test_artifact(self, agent):
        """测试缺少测试产物时的处理"""
        context = AgentContext(
            workflow_id="test_wf_004",
            input_data={"test_path": "tests/"},
            artifacts={}  # 没有测试产物
        )
        
        result = agent.execute(context)
        
        assert result.success is False
        assert result.error == "未找到测试产物"
        assert result.status == AgentStatus.FAILED
    
    def test_execute_with_unsupported_framework(self, agent):
        """测试不支持的测试框架"""
        test_cases = {
            "framework": "unknown_framework",
            "test_suites": {}
        }
        
        context = AgentContext(
            workflow_id="test_wf_005",
            input_data={"test_path": "tests/"},
            artifacts={"test": test_cases}
        )
        
        result = agent.execute(context)
        
        assert result.success is False
        assert "不支持的测试框架" in result.error
    
    def test_mock_execution(self, agent, mock_test_cases_pytest):
        """测试模拟执行功能"""
        result = agent._mock_execution("pytest", mock_test_cases_pytest)
        
        assert "total_tests" in result
        assert "passed" in result
        assert "failed" in result
        assert "skipped" in result
        assert "coverage" in result
        
        # 验证总数正确
        total = result["total_tests"]
        assert total == result["passed"] + result["failed"] + result["skipped"]
    
    def test_calculate_success_rate(self, agent):
        """测试成功率计算"""
        # 正常情况
        result = {"total_tests": 10, "passed": 8}
        rate = agent._calculate_success_rate(result)
        assert rate == 80.0
        
        # 零测试
        result = {"total_tests": 0, "passed": 0}
        rate = agent._calculate_success_rate(result)
        assert rate == 0.0
        
        # 全部通过
        result = {"total_tests": 10, "passed": 10}
        rate = agent._calculate_success_rate(result)
        assert rate == 100.0
    
    def test_calculate_score(self, agent):
        """测试分数计算"""
        # 完美情况
        test_result = {
            "success_rate": 100.0,
            "coverage": {"line_coverage": 1.0},
            "execution_time": 1.0
        }
        score = agent._calculate_score(test_result)
        assert 0 <= score <= 1
        
        # 部分通过
        test_result = {
            "success_rate": 80.0,
            "coverage": {"line_coverage": 0.7},
            "execution_time": 10.0
        }
        score = agent._calculate_score(test_result)
        assert 0 <= score <= 1
        
        # 无覆盖率信息
        test_result = {
            "success_rate": 50.0,
            "coverage": None,
            "execution_time": 60.0
        }
        score = agent._calculate_score(test_result)
        assert 0 <= score <= 1
    
    def test_generate_report(self, agent):
        """测试报告生成"""
        test_result = {
            "framework": "pytest",
            "language": "python",
            "test_path": "tests/",
            "total_tests": 10,
            "passed": 8,
            "failed": 2,
            "skipped": 0,
            "execution_time": 5.5,
            "success_rate": 80.0,
            "status": "failed",
            "coverage": {
                "line_coverage": 0.85,
                "branch_coverage": 0.75,
                "function_coverage": 0.90
            },
            "failures": [
                {
                    "test_name": "test_case_1",
                    "error_message": "AssertionError: Expected 5 but got 3",
                    "stack_trace": "at test_file.py:42"
                }
            ]
        }
        
        report = agent._generate_report(test_result)
        
        assert "# 测试执行报告" in report
        assert "pytest" in report
        assert "10" in report  # total_tests
        assert "8" in report  # passed
        assert "2" in report  # failed
        assert "85.0%" in report  # coverage
        assert "失败详情" in report
        assert "test_case_1" in report
    
    def test_generate_report_all_passed(self, agent):
        """测试全部通过的报告"""
        test_result = {
            "framework": "jest",
            "language": "javascript",
            "test_path": "tests/",
            "total_tests": 5,
            "passed": 5,
            "failed": 0,
            "skipped": 0,
            "execution_time": 2.0,
            "success_rate": 100.0,
            "status": "passed",
            "coverage": None,
            "failures": []
        }
        
        report = agent._generate_report(test_result)
        
        assert "✅ 通过" in report
        assert "所有测试通过" in report
    
    def test_parse_pytest_output(self, agent):
        """测试解析 pytest 输出"""
        output = """
============================= test session starts ==============================
collected 5 items

test_calculator.py ....F                                                 [100%]

=================================== FAILURES ===================================
______________________________ test_division ______________________________

    def test_division():
>       assert 10 / 0 == 5
E       ZeroDivisionError: division by zero

test_calculator.py:42: ZeroDivisionError
=========================== short test summary info ===========================
FAILED test_calculator.py::test_division - ZeroDivisionError: division by zero
========================= 4 passed, 1 failed in 0.50s =========================
        """
        
        result = agent._parse_generic_report(
            MagicMock(stdout="", stderr=output, returncode=1)
        )
        
        # 注意：通用解析可能无法精确解析，所以只验证基本结构
        assert "total_tests" in result
        assert "passed" in result
        assert "failed" in result
    
    def test_input_validation(self, agent, mock_test_cases_pytest):
        """测试输入验证"""
        context = AgentContext(
            workflow_id="test_wf_006",
            input_data={"test_path": "tests/"},
            artifacts={"test": mock_test_cases_pytest}
        )
        
        # 验证输入完整性
        assert agent.validate_input(context) is True
        
        # 缺少测试产物
        context_no_test = AgentContext(
            workflow_id="test_wf_007",
            input_data={"test_path": "tests/"},
            artifacts={}
        )
        assert agent.validate_input(context_no_test) is False


class TestTestExecutionIntegration:
    """测试执行集成测试"""
    
    def test_workflow_with_test_execution(self):
        """测试工作流集成"""
        from agent_plugin import AgentOrchestrator, global_registry
        
        # 创建编排器
        orchestrator = AgentOrchestrator(registry=global_registry)
        
        # 准备测试数据
        test_cases = {
            "framework": "pytest",
            "language": "python",
            "test_suites": {
                "unit": [
                    {"name": "test_1", "test_code": "def test_1(): pass"}
                ]
            },
            "coverage_estimate": {"overall": 0.8}
        }
        
        # 创建上下文
        context = AgentContext(
            workflow_id="integration_test_001",
            input_data={"test_path": "tests/"},
            artifacts={"test": test_cases}
        )
        
        # 获取并执行 agent
        agent = global_registry.get("test_execution")
        result = agent.execute(context)
        
        assert result is not None
        assert result.output is not None
        assert "report" in result.output


class TestTestExecutionWorkflowFunction:
    """测试 workflow.py 中的测试执行函数"""
    
    def test_run_test_execution_agent_mock(self):
        """测试 run_test_execution_agent 函数（模拟模式）"""
        from workflow import run_test_execution_agent
        
        # 准备测试用例
        test_cases = {
            "framework": "pytest",
            "language": "python",
            "test_suites": {
                "unit": [
                    {"name": "test_add", "test_code": "def test_add(): pass"},
                    {"name": "test_sub", "test_code": "def test_sub(): pass"}
                ]
            },
            "coverage_estimate": {"overall": 0.8}
        }
        
        # 执行测试
        result = run_test_execution_agent(
            test_cases=test_cases,
            test_path="non_existent_path/",  # 使用不存在的路径触发模拟执行
            project_type="calculator"
        )
        
        assert "framework" in result
        assert "total_tests" in result
        assert "passed" in result
        assert "failed" in result
        assert "execution_time" in result
        assert "report" in result
    
    def test_calculate_success_rate_function(self):
        """测试成功率计算函数"""
        from workflow import _calculate_success_rate
        
        result = {"total_tests": 10, "passed": 7}
        rate = _calculate_success_rate(result)
        assert rate == 70.0
    
    def test_generate_test_report(self):
        """测试测试报告生成函数"""
        from workflow import _generate_test_report
        
        test_result = {
            "framework": "pytest",
            "language": "python",
            "test_path": "tests/",
            "total_tests": 3,
            "passed": 3,
            "failed": 0,
            "skipped": 0,
            "execution_time": 1.5,
            "success_rate": 100.0,
            "status": "passed",
            "coverage": {
                "line_coverage": 0.9,
                "branch_coverage": 0.8,
                "function_coverage": 0.95
            },
            "failures": []
        }
        
        report = _generate_test_report(test_result)
        
        assert "# 测试执行报告" in report
        assert "pytest" in report
        assert "90.0%" in report  # line coverage


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
