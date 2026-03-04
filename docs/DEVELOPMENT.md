# 开发指南

本文档为 AI Native 工作流 MVP 项目的开发指南，涵盖环境配置、项目结构、开发规范、测试指南和贡献流程。

---

## 目录

- [开发环境设置](#开发环境设置)
- [项目结构说明](#项目结构说明)
- [开发规范](#开发规范)
- [测试指南](#测试指南)
- [贡献指南](#贡献指南)

---

## 开发环境设置

### Python 版本要求

- **最低版本**: Python 3.9+
- **推荐版本**: Python 3.11+

使用以下命令检查 Python 版本：

```bash
python --version
# 或
python3 --version
```

### 依赖安装

1. 克隆仓库：

```bash
git clone <repository-url>
cd ai-native-workflow-mvp
```

2. 创建虚拟环境（推荐）：

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate  # Windows
```

3. 安装依赖：

```bash
pip install -r requirements.txt
```

4. 配置环境变量：

```bash
# 复制示例配置
cp .env.example .env

# 编辑 .env 文件，填入必要的 API 密钥
```

#### 核心依赖

| 依赖 | 用途 |
|------|------|
| `openai>=1.0.0` | OpenAI API 客户端 |
| `anthropic>=0.18.0` | Claude API 客户端 |
| `google-generativeai>=0.3.0` | Gemini API 客户端 |
| `fastapi>=0.104.0` | Web 框架 |
| `pydantic>=2.0.0` | 数据验证 |
| `pytest>=7.4.0` | 测试框架 |
| `python-dotenv>=1.0.0` | 环境变量管理 |

### IDE 配置建议

#### VS Code

推荐安装以下扩展：

- **Python** (ms-python.python) - Python 语言支持
- **Pylance** (ms-python.vscode-pylance) - 类型检查和智能提示
- **Python Docstring Generator** (njp-swler.python-docstring-generator) - 文档字符串生成
- **GitLens** (eamodio.gitlens) - Git 增强

推荐配置（`.vscode/settings.json`）：

```json
{
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": false,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length=100"],
  "editor.formatOnSave": true,
  "files.trimTrailingWhitespace": true,
  "files.insertFinalNewline": true
}
```

#### PyCharm

1. 启用 **PEP 8** 代码检查
2. 配置 **Black** 作为代码格式化工具
3. 启用 **类型检查**（Settings → Editor → Inspections → Python → Type Checker）

---

## 项目结构说明

### 目录结构

```
ai-native-workflow-mvp/
├── mvp-impl/                 # 核心实现模块
│   ├── workflow.py          # 主工作流入口
│   ├── agent_plugin.py      # Agent 插件系统
│   ├── error_handler.py     # 错误处理框架
│   ├── quality_scorer.py    # 质量评分系统
│   ├── project_config.py    # 项目配置管理
│   ├── database.py          # 数据库存储
│   ├── artifact_manager.py  # 产物管理
│   ├── notification.py      # 通知系统
│   ├── audit.py             # 审计日志
│   ├── review.py            # 代码评审
│   └── tests/               # 单元测试
│       ├── conftest.py      # pytest 配置
│       ├── test_workflow.py
│       ├── test_agent_plugin.py
│       ├── test_error_handler.py
│       └── ...
├── mvp-web/                  # Web API 服务
│   └── app.py               # FastAPI 应用
├── docs/                     # 文档目录
│   └── DEVELOPMENT.md       # 本文档
├── .github/                  # GitHub 配置
├── .env.example             # 环境变量示例
├── .gitignore               # Git 忽略配置
├── requirements.txt         # Python 依赖
├── README.md                # 项目说明
├── ACTION_PLAN.md           # 行动计划
├── TECHNICAL_ARCHITECTURE.md # 技术架构
├── AGENT_DESIGN.md          # Agent 设计文档
└── DELIVERABLE_STANDARDS.md # 产物标准
```

### 核心模块说明

#### workflow.py - 主工作流

工作流入口文件，定义了完整的 AI Native 工作流程：

- `requirement_agent()` - 需求整理
- `prd_generation_agent()` - PRD 生成
- `prd_validation_agent()` - PRD 校验
- `design_generation_agent()` - 技术设计
- `code_generation_agent()` - 代码生成
- `test_generation_agent()` - 测试生成
- `run_workflow()` - 运行完整工作流

#### agent_plugin.py - Agent 插件系统

提供可扩展的 Agent 架构：

- `BaseAgent` - Agent 基类
- `AgentOrchestrator` - Agent 编排器
- `AgentRegistry` - Agent 注册表
- 内置 Agent 实现（需求、PRD、设计、代码、测试、发布等）

#### error_handler.py - 错误处理

统一的错误处理框架：

- `ErrorClassifier` - 错误分类器
- `RetryPolicy` - 重试策略
- `@with_retry` - 重试装饰器
- `ErrorMonitor` - 错误监控

#### quality_scorer.py - 质量评分

产物质量自动评估：

- `QualityScorer` - 质量评分器
- 支持多维度评分（完整性、正确性、清晰度等）
- 支持多种产物类型（需求、PRD、设计、代码、测试）

#### database.py - 数据库存储

SQLite 持久化存储：

- `DatabaseManager` - 数据库管理器
- 产物版本追踪
- 工作流执行记录
- 质量评分存储

---

## 开发规范

### 代码风格

本项目遵循 **PEP 8** 编码规范，主要规则：

#### 缩进和空格

- 使用 **4 个空格** 缩进（不使用 Tab）
- 每行最大长度 **100 字符**
- 运算符两侧各加一个空格
- 逗号后加一个空格

```python
# ✅ Good
result = calculate_score(a, b, c)
if score >= 80:
    return True

# ❌ Bad
result=calculate_score(a,b,c)
if score>=80:
    return True
```

#### 导入顺序

导入按以下顺序分组，每组之间空一行：

1. 标准库
2. 第三方库
3. 本地模块

```python
# 标准库
import os
import json
from typing import Dict, List, Optional

# 第三方库
from fastapi import FastAPI
from pydantic import BaseModel

# 本地模块
from agent_plugin import BaseAgent
from error_handler import with_retry
```

#### 代码格式化

使用 **Black** 进行代码格式化：

```bash
# 格式化所有代码
black .

# 格式化特定文件
black workflow.py

# 检查但不修改
black --check .
```

### 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 模块/包 | 小写下划线 | `workflow.py`, `error_handler.py` |
| 类名 | 大驼峰 | `BaseAgent`, `QualityScorer` |
| 函数/方法 | 小写下划线 | `run_workflow()`, `calculate_score()` |
| 变量 | 小写下划线 | `artifact_type`, `total_count` |
| 常量 | 大写下划线 | `MAX_RETRIES`, `DEFAULT_TIMEOUT` |
| 私有属性/方法 | 单下划线前缀 | `_call_llm_impl()`, `_parse_result()` |

```python
# ✅ Good
class QualityScorer:
    MAX_SCORE = 100
    
    def __init__(self):
        self.current_score = 0
    
    def calculate_score(self, content: str) -> float:
        return self._internal_calculation(content)
    
    def _internal_calculation(self, content: str) -> float:
        pass

# ❌ Bad
class qualityScorer:
    maxscore = 100
    
    def __init__(self):
        self.currentScore = 0
```

### 注释规范

#### 文档字符串（Docstring）

使用 **Google 风格** 的文档字符串：

```python
def run_workflow(user_input: str, project_type: str = "calculator") -> Dict[str, Any]:
    """
    运行完整的 AI Native 工作流。
    
    执行从需求整理到代码生成的完整流程，生成所有中间产物
    并进行质量评分。
    
    Args:
        user_input: 用户需求描述文本
        project_type: 项目类型标识符
            - calculator: 计算器应用
            - web_app: Web 应用
            - rest_api: REST API
            - cli_tool: 命令行工具
            - library: 代码库
    
    Returns:
        包含所有产物和质量评分的字典：
        {
            "requirement": {...},
            "prd": "...",
            "design": "...",
            "code": {...},
            "test": {...}
        }
    
    Raises:
        ValueError: 当 project_type 无效时
        ConnectionError: 当 LLM API 调用失败时
    
    Example:
        >>> result = run_workflow(
        ...     user_input="实现一个待办事项应用",
        ...     project_type="web_app"
        ... )
        >>> print(result["code"]["files"][0]["path"])
        todo.html
    """
    pass
```

#### 行内注释

```python
# ✅ Good - 解释"为什么"
# 使用指数退避避免 API 限流
delay = base_delay * (2 ** attempt)

# ❌ Bad - 重复代码含义
# 增加计数器
counter += 1
```

#### TODO 注释

```python
# TODO(author): 简短描述
# FIXME(author): 需要修复的问题
```

---

## 测试指南

### 如何运行测试

#### 运行所有测试

```bash
# 在项目根目录执行
cd mvp-impl
pytest tests/ -v
```

#### 运行特定测试

```bash
# 运行单个测试文件
pytest tests/test_workflow.py -v

# 运行特定测试函数
pytest tests/test_workflow.py::test_requirement_agent -v

# 使用关键字匹配
pytest tests/ -k "quality" -v
```

#### 生成覆盖率报告

```bash
# 生成覆盖率报告
pytest tests/ --cov=. --cov-report=html --cov-report=term

# 查看 HTML 报告
open htmlcov/index.html  # macOS
# 或
xdg-open htmlcov/index.html  # Linux
```

### 测试覆盖率要求

| 模块 | 最低覆盖率 |
|------|-----------|
| workflow.py | 80% |
| agent_plugin.py | 75% |
| error_handler.py | 85% |
| quality_scorer.py | 80% |
| database.py | 70% |

### 测试编写规范

#### 测试文件命名

- 测试文件以 `test_` 开头
- 测试类以 `Test` 开头
- 测试函数以 `test_` 开头

#### 测试结构

```python
import pytest
from workflow import run_workflow


class TestWorkflow:
    """工作流测试类"""
    
    @pytest.fixture
    def sample_input(self):
        """测试输入数据"""
        return "实现一个网页计算器"
    
    def test_run_workflow_with_valid_input(self, sample_input, mock_env_vars):
        """测试有效输入的工作流执行"""
        # Arrange - 准备
        expected_agents = ["requirement", "prd_generation", "code_generation"]
        
        # Act - 执行
        result = run_workflow(sample_input, project_type="calculator")
        
        # Assert - 断言
        assert result is not None
        assert "requirement" in result
        assert "prd" in result
        assert "code" in result
    
    def test_run_workflow_with_invalid_project_type(self, sample_input):
        """测试无效项目类型的错误处理"""
        with pytest.raises(ValueError) as exc_info:
            run_workflow(sample_input, project_type="invalid_type")
        
        assert "Invalid project type" in str(exc_info.value)
```

#### 使用 Fixtures

项目提供以下常用 fixtures（定义在 `conftest.py`）：

- `temp_dir` - 临时目录（自动清理）
- `mock_env_vars` - Mock 环境变量
- `sample_requirement` - 示例需求文本
- `sample_artifact_content` - 示例产物内容
- `sample_quality_scores` - 示例质量评分

---

## 贡献指南

### Git 工作流

#### 分支命名

- `main` - 主分支，稳定版本
- `develop` - 开发分支
- `feature/<name>` - 功能分支
- `fix/<name>` - 修复分支
- `docs/<name>` - 文档分支

#### 工作流程

```bash
# 1. 从 develop 创建功能分支
git checkout develop
git pull origin develop
git checkout -b feature/add-release-agent

# 2. 开发和提交
git add .
git commit -m "feat: 添加发布 Agent 实现"

# 3. 推送到远程
git push origin feature/add-release-agent

# 4. 创建 Pull Request
# 在 GitHub 上创建 PR，目标分支为 develop
```

### PR 提交规范

#### Commit Message 格式

使用 **Conventional Commits** 规范：

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**类型（type）**：

| 类型 | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | feat: 添加 Docker 发布支持 |
| `fix` | Bug 修复 | fix: 修复 LLM 调用超时问题 |
| `docs` | 文档更新 | docs: 更新开发指南 |
| `style` | 代码格式（不影响功能） | style: 格式化代码 |
| `refactor` | 代码重构 | refactor: 优化错误处理逻辑 |
| `test` | 测试相关 | test: 添加 workflow 单元测试 |
| `chore` | 构建/工具相关 | chore: 更新依赖版本 |
| `perf` | 性能优化 | perf: 优化产物存储性能 |

**示例**：

```bash
feat(release): 添加 GitHub Releases 发布支持

- 实现 GitHub API 集成
- 支持自动生成 Release Notes
- 添加下载链接管理

Closes #123
```

#### Pull Request 要求

1. **标题清晰**：简明扼要描述 PR 内容
2. **描述完整**：
   - 变更内容
   - 变更原因
   - 测试方法
   - 相关 Issue
3. **代码质量**：
   - 通过所有测试
   - 覆盖率达标
   - 无 Pylint/Flake8 警告
4. **文档更新**：如有必要，更新相关文档

### Code Review 要求

#### 作为 PR 作者

- 确保 CI 通过
- 自我审查代码变更
- 回复所有评论
- 保持 PR 粒度适中（建议 < 500 行）

#### 作为 Reviewer

- **24 小时内**开始审查
- 关注点：
  - 代码正确性
  - 测试覆盖率
  - 代码风格
  - 性能影响
  - 安全风险
- 使用建设性语言

#### 审查标签

- `LGTM` - Looks Good To Me（通过）
- ` Needs Work` - 需要修改
- `Blocking` - 阻塞合并

---

## 常见问题

### 环境配置

**Q: 如何切换 LLM Provider？**

A: 在 `.env` 文件中设置：

```bash
LLM_PROVIDER=openai  # 可选: openai, anthropic, gemini, mock
```

**Q: 如何运行 Mock 模式（不调用真实 API）？**

A: 设置环境变量：

```bash
export LLM_PROVIDER=mock
python workflow.py
```

### 开发调试

**Q: 如何查看详细的日志输出？**

A: 设置日志级别：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

**Q: 如何单独测试某个 Agent？**

A: 使用 Agent 插件系统：

```python
from agent_plugin import RequirementAgent, AgentContext

agent = RequirementAgent()
context = AgentContext(
    workflow_id="test",
    input_data={"user_input": "实现计算器"}
)
result = agent.execute(context)
```

---

## 联系方式

如有问题，请：
1. 查看 [Issues](../../issues)
2. 创建新 Issue（使用 Issue 模板）
3. 联系维护团队

---

*最后更新: 2026-03-05*
