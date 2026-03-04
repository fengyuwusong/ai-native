# AI Native 工作流 MVP - 测试文档

## 概述

本测试套件为 AI Native 工作流 MVP 项目提供全面的单元测试和集成测试覆盖。

## 测试结构

```
tests/
├── __init__.py              # 测试包初始化
├── conftest.py              # pytest 配置和通用 fixtures
├── test_error_handler.py    # 错误处理模块测试
├── test_artifact_manager.py # 产物管理模块测试
├── test_quality_scorer.py   # 质量评分模块测试
├── test_database.py         # 数据库模块测试
├── test_project_config.py   # 项目配置模块测试
├── test_workflow.py         # 工作流集成测试
├── test_agent_plugin.py     # Agent 插件系统测试
├── run_tests.py             # 测试运行脚本
└── README.md                # 本文件
```

## 快速开始

### 安装依赖

```bash
pip install pytest pytest-cov pytest-asyncio pytest-mock
```

或使用项目 requirements.txt:

```bash
pip install -r requirements.txt
```

### 运行所有测试

```bash
# 方式 1: 使用测试脚本
cd mvp-impl/tests
python run_tests.py

# 方式 2: 使用 pytest
cd mvp-impl
pytest tests/ -v
```

### 运行特定测试

```bash
# 运行单个测试文件
pytest tests/test_error_handler.py -v

# 运行特定测试类
pytest tests/test_error_handler.py::TestErrorHandler -v

# 运行特定测试方法
pytest tests/test_error_handler.py::TestErrorHandler::test_initialization -v

# 使用脚本运行特定文件
python run_tests.py test_error_handler.py
```

### 查看测试覆盖率

```bash
# 生成覆盖率报告
pytest --cov=. --cov-report=term-missing --cov-report=html

# 使用脚本
python run_tests.py --coverage

# 查看 HTML 报告
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

## 测试覆盖范围

### 1. error_handler.py (错误处理)
- ✅ 错误分类（网络、超时、验证等）
- ✅ 错误严重程度评估
- ✅ 重试策略（指数退避、线性退避）
- ✅ 错误统计追踪
- ✅ 重试装饰器

### 2. artifact_manager.py (产物管理)
- ✅ 产物创建和删除
- ✅ 产物版本管理
- ✅ 产物状态转换
- ✅ 内容哈希验证
- ✅ 产物持久化

### 3. quality_scorer.py (质量评分)
- ✅ 6 种产物类型评分
- ✅ 8 个质量维度评分
- ✅ 质量报告生成
- ✅ Markdown 输出
- ✅ 改进建议生成

### 4. database.py (数据库)
- ✅ SQLite 数据库管理
- ✅ 产物 CRUD 操作
- ✅ 版本管理
- ✅ 执行记录追踪
- ✅ 质量评分存储
- ✅ 统计查询

### 5. project_config.py (项目配置)
- ✅ 项目类型加载
- ✅ 技术栈配置
- ✅ 质量要求配置
- ✅ 配置验证

### 6. workflow.py (工作流)
- ✅ Agent 函数测试
- ✅ LLM Provider 测试
- ✅ 工作流集成测试
- ✅ 错误处理测试
- ✅ 项目类型支持

### 7. agent_plugin.py (Agent 插件)
- ✅ Agent 注册表
- ✅ Agent 编排器
- ✅ Agent 钩子机制
- ✅ 插件加载器
- ✅ 完整工作流测试

## 测试最佳实践

### 1. 使用 Fixtures

```python
@pytest.fixture
def temp_dir():
    """创建临时目录"""
    temp = tempfile.mkdtemp()
    yield temp
    shutil.rmtree(temp, ignore_errors=True)

def test_something(temp_dir):
    # 使用 temp_dir
    pass
```

### 2. 使用 Mock

```python
@patch('workflow._call_llm')
def test_with_mock(mock_call_llm):
    mock_call_llm.return_value = "Mock response"
    # 测试代码
```

### 3. 测试异常

```python
def test_exception():
    with pytest.raises(ValueError):
        raise ValueError("Expected error")
```

### 4. 跳过测试

```python
@pytest.mark.skipif(condition, reason="说明")
def test_something():
    pass
```

## 持续集成

### GitHub Actions

测试已集成到 GitHub Actions CI/CD 管道：

- 每次 push 到 main/develop 分支自动运行
- Pull Request 自动运行
- 测试覆盖率自动上传到 Codecov

### 本地 CI 测试

```bash
# 运行与 CI 相同的测试
pytest tests/ -v --cov=. --cov-fail-under=50
```

## 测试覆盖率目标

| 模块 | 目标覆盖率 | 当前状态 |
|------|----------|---------|
| error_handler.py | 80% | 待测试 |
| artifact_manager.py | 80% | 待测试 |
| quality_scorer.py | 80% | 待测试 |
| database.py | 80% | 待测试 |
| project_config.py | 80% | 待测试 |
| workflow.py | 70% | 待测试 |
| agent_plugin.py | 80% | 待测试 |
| **总体** | **75%** | **待测试** |

## 故障排除

### 问题 1: 导入错误

```
ModuleNotFoundError: No module named 'workflow'
```

**解决方案**:
```bash
cd mvp-impl
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest tests/
```

### 问题 2: 数据库锁定

```
sqlite3.OperationalError: database is locked
```

**解决方案**: 测试使用临时数据库，不应该出现锁定。如果出现，检查是否有其他进程占用。

### 问题 3: 测试依赖缺失

```
ImportError: cannot import name 'pytest'
```

**解决方案**:
```bash
pip install pytest pytest-cov pytest-asyncio pytest-mock
```

## 扩展测试

### 添加新测试

1. 在 `tests/` 目录创建 `test_<module>.py`
2. 导入必要的模块和 pytest
3. 编写测试类和方法
4. 使用 fixtures 和 mocks
5. 运行测试验证

### 测试模板

```python
"""
<module_name>.py 单元测试
"""
import pytest
from unittest.mock import Mock, patch


class Test<ClassName>:
    """<ClassName> 类测试"""
    
    def test_<feature>(self):
        """测试 <feature>"""
        # Arrange
        # Act
        # Assert
        pass
```

## 参考资料

- [pytest 文档](https://docs.pytest.org/)
- [pytest-cov 文档](https://pytest-cov.readthedocs.io/)
- [unittest.mock 文档](https://docs.python.org/3/library/unittest.mock.html)

## 维护

- 定期运行测试确保通过
- 更新测试覆盖率目标
- 添加新功能的测试
- 修复失败的测试
- 优化测试性能

---

**最后更新**: 2026-03-03
**维护者**: AI Agent
