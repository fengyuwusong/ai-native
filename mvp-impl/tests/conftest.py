"""
pytest 配置文件
提供通用的 fixtures 和测试配置
"""
import os
import sys
import pytest
import tempfile
import shutil
from pathlib import Path

# 添加父目录到路径，以便导入模块
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def temp_dir():
    """创建临时目录用于测试"""
    temp = tempfile.mkdtemp()
    yield temp
    shutil.rmtree(temp, ignore_errors=True)


@pytest.fixture
def mock_env_vars(monkeypatch):
    """Mock 环境变量"""
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


@pytest.fixture
def sample_requirement():
    """示例需求文本"""
    return "实现一个简单的网页计算器，支持加减乘除四则运算"


@pytest.fixture
def sample_artifact_content():
    """示例产物内容"""
    return {
        "requirement": "# 需求文档\n\n实现一个网页计算器",
        "prd": "# PRD\n\n## 功能需求\n- 支持四则运算",
        "design": "# 技术设计\n\n## 技术栈\n- HTML/CSS/JS",
        "code": "// calculator.js\nfunction add(a, b) { return a + b; }"
    }


@pytest.fixture
def sample_quality_scores():
    """示例质量评分"""
    return {
        "completeness": 85,
        "correctness": 90,
        "clarity": 80,
        "maintainability": 75
    }
