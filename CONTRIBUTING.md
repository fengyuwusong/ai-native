# 贡献指南

感谢你考虑为 AI Native 工作流 MVP 项目做出贡献！🎉

本文档将帮助你了解如何参与项目贡献。

---

## 目录

- [如何贡献](#如何贡献)
- [开发环境设置](#开发环境设置)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Code Review 流程](#code-review-流程)
- [行为准则](#行为准则)

---

## 如何贡献

### 提交 Issue

在提交 Issue 之前，请先：

1. **搜索现有 Issues**：确保问题未被报告
2. **使用 Issue 模板**：选择合适的模板（Bug 报告、功能请求等）
3. **提供详细信息**：
   - Bug 报告：描述问题、复现步骤、预期行为、实际行为
   - 功能请求：描述需求、使用场景、预期效果

#### Bug 报告模板

```markdown
**描述问题**
简明扼要描述遇到的问题

**复现步骤**
1. 执行 '...'
2. 点击 '....'
3. 滚动到 '....'
4. 出现错误

**预期行为**
描述你期望发生的事情

**实际行为**
描述实际发生的事情

**环境信息**
- OS: [e.g. macOS 12.0]
- Python 版本: [e.g. 3.11.0]
- 项目版本: [e.g. v1.0.0]

**截图**
如果适用，添加截图帮助解释问题

**其他信息**
添加任何其他关于问题的信息
```

### Pull Request 流程

#### 1. Fork 并克隆仓库

```bash
# Fork 后克隆你的仓库
git clone https://github.com/YOUR_USERNAME/ai-native-workflow-mvp.git
cd ai-native-workflow-mvp

# 添加上游仓库
git remote add upstream https://github.com/ORIGINAL_REPO/ai-native-workflow-mvp.git
```

#### 2. 创建功能分支

```bash
# 确保本地 develop 分支是最新的
git checkout develop
git pull upstream develop

# 创建新分支
git checkout -b feature/your-feature-name
```

**分支命名规范**：

- `feature/<name>` - 新功能（如 `feature/add-release-agent`）
- `fix/<name>` - Bug 修复（如 `fix/llm-timeout-error`）
- `docs/<name>` - 文档更新（如 `docs/update-api-guide`）
- `refactor/<name>` - 代码重构（如 `refactor/error-handler`）
- `test/<name>` - 测试相关（如 `test/workflow-coverage`）

#### 3. 开发和测试

```bash
# 安装依赖
pip install -r requirements.txt

# 进行开发...

# 运行测试
cd mvp-impl
pytest tests/ -v

# 运行代码格式化
black .

# 检查代码风格
flake8 .
```

#### 4. 提交变更

```bash
git add .
git commit -m "feat: 添加新功能描述"
```

#### 5. 推送并创建 PR

```bash
# 推送到你的 fork
git push origin feature/your-feature-name
```

然后在 GitHub 上创建 Pull Request，目标分支为 `develop`。

#### PR 检查清单

- [ ] 代码遵循项目代码规范
- [ ] 通过所有测试
- [ ] 测试覆盖率达标（参考模块要求）
- [ ] 更新相关文档
- [ ] Commit message 遵循规范
- [ ] PR 描述清晰完整

---

## 开发环境设置

### 快速开始

详细的开发环境设置请参考 **[开发指南](docs/DEVELOPMENT.md)**。

#### 基本要求

- **Python 3.9+**（推荐 3.11+）
- **pip** 包管理器
- **Git** 版本控制

#### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/YOUR_USERNAME/ai-native-workflow-mvp.git
cd ai-native-workflow-mvp

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入必要的 API 密钥

# 5. 运行测试验证
cd mvp-impl
pytest tests/ -v
```

#### IDE 配置

推荐使用 **VS Code** 或 **PyCharm**，配置详情见 [开发指南 - IDE 配置建议](docs/DEVELOPMENT.md#ide-配置建议)。

---

## 代码规范

本项目遵循 **PEP 8** 编码规范。以下是核心要点：

### 代码风格

#### 格式化工具

使用 **Black** 进行代码格式化：

```bash
# 格式化所有代码
black .

# 检查但不修改
black --check .
```

#### 基本规则

- **缩进**：4 个空格（不使用 Tab）
- **行长度**：最大 100 字符
- **编码**：UTF-8
- **换行符**：Unix 风格（LF）

#### 导入顺序

```python
# 1. 标准库
import os
import json
from typing import Dict, List, Optional

# 2. 第三方库
from fastapi import FastAPI
from pydantic import BaseModel

# 3. 本地模块
from agent_plugin import BaseAgent
from error_handler import with_retry
```

### 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| **模块/包** | 小写下划线 | `workflow.py`, `error_handler.py` |
| **类名** | 大驼峰（PascalCase） | `BaseAgent`, `QualityScorer` |
| **函数/方法** | 小写下划线 | `run_workflow()`, `calculate_score()` |
| **变量** | 小写下划线 | `artifact_type`, `total_count` |
| **常量** | 大写下划线 | `MAX_RETRIES`, `DEFAULT_TIMEOUT` |
| **私有成员** | 单下划线前缀 | `_call_llm()`, `_parse_result()` |

#### 示例

```python
# ✅ Good
class QualityScorer:
    """质量评分器"""
    
    MAX_SCORE = 100  # 常量
    
    def __init__(self):
        self.current_score = 0  # 实例变量
    
    def calculate_score(self, content: str) -> float:
        """计算质量评分"""
        return self._internal_calculation(content)
    
    def _internal_calculation(self, content: str) -> float:
        """内部计算方法"""
        pass


# ❌ Bad
class qualityScorer:
    maxscore = 100
    
    def __init__(self):
        self.currentScore = 0
```

### 注释规范

#### 文档字符串（Docstring）

使用 **Google 风格**：

```python
def run_workflow(user_input: str, project_type: str = "calculator") -> Dict[str, Any]:
    """
    运行完整的 AI Native 工作流。
    
    Args:
        user_input: 用户需求描述文本
        project_type: 项目类型（calculator, web_app, rest_api, cli_tool, library）
    
    Returns:
        包含所有产物和质量评分的字典
    
    Raises:
        ValueError: 当 project_type 无效时
        ConnectionError: 当 LLM API 调用失败时
    
    Example:
        >>> result = run_workflow("实现计算器", "calculator")
        >>> print(result["code"]["files"][0]["path"])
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

---

## 提交规范

### Commit Message 格式

使用 **Conventional Commits** 规范：

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

#### 类型（type）

| 类型 | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat: 添加 Docker 发布支持` |
| `fix` | Bug 修复 | `fix: 修复 LLM 调用超时问题` |
| `docs` | 文档更新 | `docs: 更新 API 文档` |
| `style` | 代码格式（不影响功能） | `style: 格式化代码` |
| `refactor` | 代码重构 | `refactor: 优化错误处理逻辑` |
| `test` | 测试相关 | `test: 添加 workflow 单元测试` |
| `chore` | 构建/工具相关 | `chore: 更新依赖版本` |
| `perf` | 性能优化 | `perf: 优化产物存储性能` |

#### 作用域（scope）

可选，表示影响范围：

- `workflow` - 工作流模块
- `agent` - Agent 插件系统
- `error` - 错误处理
- `quality` - 质量评分
- `db` - 数据库
- `api` - Web API

#### 示例

```bash
# 简单提交
feat: 添加 GitHub Releases 发布支持

# 带作用域
fix(workflow): 修复工作流执行顺序错误

# 带正文和页脚
feat(release): 添加 GitHub Releases 发布支持

- 实现 GitHub API 集成
- 支持自动生成 Release Notes
- 添加下载链接管理

Closes #123
```

### 提交最佳实践

1. **原子性**：每个 commit 只做一件事
2. **清晰性**：描述清楚做了什么
3. **一致性**：遵循项目规范
4. **可追溯**：关联相关 Issue

```bash
# ✅ Good
git commit -m "feat: 添加发布 Agent 实现"
git commit -m "fix: 修复质量评分计算错误"

# ❌ Bad
git commit -m "update"
git commit -m "fix bug"
git commit -m "WIP"
```

---

## Code Review 流程

### 作为 PR 作者

#### 提交前自检

- [ ] 代码通过所有测试
- [ ] 代码通过 linting（flake8/pylint）
- [ ] 代码已格式化（black）
- [ ] 测试覆盖率达标
- [ ] 文档已更新（如需要）
- [ ] Commit message 遵循规范

#### PR 描述模板

```markdown
## 变更类型
- [ ] Bug 修复
- [ ] 新功能
- [ ] 代码重构
- [ ] 文档更新
- [ ] 其他

## 变更说明
清晰描述本次 PR 的变更内容

## 变更原因
解释为什么需要这些变更

## 测试方法
描述如何测试这些变更

## 相关 Issue
Closes #issue_number

## 截图（如适用）
添加截图帮助理解变更

## 检查清单
- [ ] 通过所有测试
- [ ] 更新相关文档
- [ ] 遵循代码规范
```

#### 响应审查意见

- **及时响应**：24 小时内回复评论
- **开放心态**：接受建设性批评
- **清晰沟通**：解释设计决策
- **主动修改**：根据反馈及时调整

### 作为 Reviewer

#### 审查重点

1. **正确性**：代码是否实现了预期功能？
2. **测试覆盖**：是否有足够的测试？
3. **代码风格**：是否遵循项目规范？
4. **性能影响**：是否会引入性能问题？
5. **安全风险**：是否存在安全隐患？
6. **可维护性**：代码是否易于理解和维护？

#### 审查时效

- **响应时间**：24 小时内开始审查
- **审查周期**：小型 PR 1-2 天，大型 PR 3-5 天

#### 审查标签

- ✅ **LGTM** (Looks Good To Me) - 通过审查
- ⚠️ **Needs Work** - 需要修改
- 🚫 **Blocking** - 阻塞合并（严重问题）

#### 审查礼仪

```markdown
# ✅ Good - 建设性反馈
建议：这里可以使用列表推导式提高可读性
```python
result = [x for x in items if x.valid]
```

# ❌ Bad - 无帮助的批评
这代码写得太烂了
```

### 合并要求

PR 需要满足以下条件才能合并：

- ✅ 至少 1 个 Reviewer 批准
- ✅ 通过所有 CI 检查
- ✅ 没有未解决的审查意见
- ✅ 分支与 develop 同步
- ✅ 符合代码规范

---

## 行为准则

### 我们的承诺

为了营造开放和友好的环境，我们作为贡献者和维护者承诺：无论年龄、体型、残疾、种族、性别认同和表达、经验水平、教育程度、社会经济地位、国籍、外貌、种族、宗教或性取向如何，参与我们的项目和社区都将为每个人提供无骚扰的体验。

### 我们的标准

**积极行为包括**：

- 使用友好和包容的语言
- 尊重不同的观点和经验
- 优雅地接受建设性批评
- 关注对社区最有利的事情
- 对其他社区成员表示同理心

**不可接受的行为包括**：

- 使用性化的语言或图像，以及不受欢迎的性关注或性骚扰
- 捣乱、侮辱/贬损评论以及人身或政治攻击
- 公开或私下的骚扰
- 未经明确许可，不发布他人的私人信息（例如物理地址或电子地址）
- 在专业环境中可能被合理认为不适当的其他行为

### 责任

项目维护者负责阐明可接受行为的标准，并期望对任何不可接受行为采取适当和公平的纠正措施。

### 执行

如果发生不可接受的行为，请通过项目维护团队联系。所有投诉都将被审查和调查，并将做出被认为必要和适当的回应。

### 适用范围

本行为准则适用于项目空间和公共空间，当个人代表项目或其社区时。

### 联系方式

如有问题或需要报告违规行为，请：
- 创建 Issue（标记为 `code-of-conduct`）
- 发送邮件至项目维护团队

---

## 获取帮助

- 📖 查看 [开发指南](docs/DEVELOPMENT.md)
- 🐛 查看 [Issues](../../issues)
- 💬 在 [Discussions](../../discussions) 中提问
- 📧 联系项目维护团队

---

感谢你花时间阅读本指南！期待你的贡献！❤️

*最后更新: 2026-03-05*
