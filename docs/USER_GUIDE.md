# AI Native 工作流 MVP - 用户使用指南

> 版本: v1.0
> 更新日期: 2026-03-04

---

## 目录

1. [快速开始](#快速开始)
2. [使用流程](#使用流程)
3. [配置说明](#配置说明)
4. [常见问题](#常见问题)
5. [示例项目](#示例项目)

---

## 快速开始

### 环境准备

#### 系统要求

- **操作系统**: Linux / macOS / Windows (WSL2)
- **Python**: 3.9+
- **Node.js**: 16+ (可选，用于前端开发)
- **内存**: 至少 4GB RAM
- **磁盘空间**: 至少 2GB

#### 依赖安装

```bash
# 克隆项目
git clone <repository-url>
cd ai-native-workflow-mvp

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

#### LLM Provider 配置

项目支持多种 LLM Provider，根据需求选择配置：

**GLM (智谱 AI)**:
```bash
pip install zhipuai
export LLM_PROVIDER=glm
export GLM_API_KEY=your_glm_api_key
```

**OpenAI**:
```bash
pip install openai
export LLM_PROVIDER=openai
export OPENAI_API_KEY=your_openai_api_key
```

**Anthropic (Claude)**:
```bash
pip install anthropic
export LLM_PROVIDER=anthropic
export ANTHROPIC_API_KEY=your_anthropic_api_key
```

**Mock 模式 (测试用)**:
```bash
export LLM_PROVIDER=mock
```

### 安装步骤

```bash
# 1. 进入项目目录
cd ai-native-workflow-mvp

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 配置环境变量 (复制示例配置)
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key

# 4. 初始化数据库 (可选)
python -c "from mvp_impl.database import db_manager; db_manager.init_db()"

# 5. 验证安装
python mvp-impl/workflow.py --help
```

### 基本配置

创建 `.env` 文件：

```env
# LLM Provider 配置
LLM_PROVIDER=openai          # 可选: openai, anthropic, glm, mock

# OpenAI 配置
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4           # 可选: gpt-3.5-turbo, gpt-4

# Anthropic 配置
ANTHROPIC_API_KEY=sk-ant-xxx
ANTHROPIC_MODEL=claude-3-opus-20240229

# GLM 配置
GLM_API_KEY=xxx
GLM_MODEL=glm-4

# 服务配置
HOST=0.0.0.0
PORT=8000
DEBUG=false

# 数据库配置 (可选)
DATABASE_URL=sqlite:///workflow.db

# 通知配置 (可选)
NOTIFICATION_ENABLED=true
NOTIFICATION_WEBHOOK_URL=https://your-webhook-url
```

---

## 使用流程

### Web UI 使用

#### 启动服务

```bash
# 启动 Web 服务
cd mvp-web
python app.py

# 或使用 uvicorn
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

访问 http://localhost:8000 打开 Web UI。

#### 主要功能

1. **需求输入**
   - 在首页输入框中描述你的需求
   - 点击「开始工作流」启动自动化流程

2. **实时监控**
   - 查看工作流执行状态
   - 实时显示各阶段产出物

3. **产物查看**
   - 查看需求文档 (PRD)
   - 查看技术设计文档
   - 查看生成的代码
   - 查看测试用例

4. **质量评审**
   - 查看质量评分
   - 添加评审意见
   - 标记产物状态

### 命令行使用

#### 运行完整工作流

```bash
# 基本用法
python mvp-impl/workflow.py --requirement "创建一个网页计算器"

# 指定项目类型
python mvp-impl/workflow.py --requirement "创建CLI工具" --type cli_tool

# 指定输出目录
python mvp-impl/workflow.py --requirement "你的需求" --output ./my-project
```

#### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--requirement, -r` | 需求描述 (必填) | - |
| `--type, -t` | 项目类型 | `web_app` |
| `--output, -o` | 输出目录 | `./output` |
| `--provider` | LLM Provider | 环境变量 `LLM_PROVIDER` |
| `--debug` | 调试模式 | `false` |

#### 支持的项目类型

- `web_app` - Web 应用
- `cli_tool` - 命令行工具
- `api_service` - API 服务
- `library` - 库/包

### API 调用示例

#### 启动工作流

```bash
curl -X POST http://localhost:8000/api/workflow/start \
  -H "Content-Type: application/json" \
  -d '{"requirement": "创建一个简单的待办事项应用"}'
```

响应:
```json
{
  "workflow_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started"
}
```

#### 查询产物列表

```bash
curl http://localhost:8000/api/artifacts?project_id=<project_id>
```

#### 获取产物详情

```bash
curl http://localhost:8000/api/artifacts/<artifact_id>
```

#### 获取产物内容

```bash
curl http://localhost:8000/api/artifacts/<artifact_id>/content
```

#### 创建评审

```bash
curl -X POST http://localhost:8000/api/review/create \
  -H "Content-Type: application/json" \
  -d '{
    "artifact_id": "<artifact_id>",
    "reviewer": "user@example.com"
  }'
```

---

## 配置说明

### LLM Provider 配置

#### OpenAI

```python
# .env 配置
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4
OPENAI_BASE_URL=https://api.openai.com/v1  # 可选，用于自定义端点
```

#### Anthropic (Claude)

```python
# .env 配置
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-xxx
ANTHROPIC_MODEL=claude-3-opus-20240229
```

#### GLM (智谱 AI)

```python
# .env 配置
LLM_PROVIDER=glm
GLM_API_KEY=xxx
GLM_MODEL=glm-4
```

### 环境变量说明

| 变量名 | 说明 | 必填 | 默认值 |
|--------|------|------|--------|
| `LLM_PROVIDER` | LLM 提供商 | 是 | `mock` |
| `OPENAI_API_KEY` | OpenAI API Key | 条件必填 | - |
| `ANTHROPIC_API_KEY` | Anthropic API Key | 条件必填 | - |
| `GLM_API_KEY` | GLM API Key | 条件必填 | - |
| `HOST` | 服务监听地址 | 否 | `0.0.0.0` |
| `PORT` | 服务端口 | 否 | `8000` |
| `DEBUG` | 调试模式 | 否 | `false` |
| `DATABASE_URL` | 数据库连接串 | 否 | SQLite |
| `NOTIFICATION_ENABLED` | 启用通知 | 否 | `false` |
| `NOTIFICATION_WEBHOOK_URL` | 通知 Webhook | 否 | - |

### 高级配置

#### 工作流配置

在 `mvp-impl/project_types.yaml` 中配置项目类型：

```yaml
project_types:
  web_app:
    name: "Web 应用"
    description: "前端 Web 应用项目"
    stages:
      - requirement
      - prd
      - design
      - code
      - test
      - release
    templates:
      prd: "templates/prd_web.md"
      design: "templates/design_web.md"
```

#### 质量评分配置

```python
# 自定义质量评分阈值
QUALITY_THRESHOLD = 0.7  # 低于此分数需要人工审核

# 评分维度权重
DIMENSION_WEIGHTS = {
    "completeness": 0.3,
    "correctness": 0.3,
    "clarity": 0.2,
    "consistency": 0.2
}
```

---

## 常见问题

### FAQ

#### Q1: 如何切换 LLM Provider？

**A**: 修改 `.env` 文件中的 `LLM_PROVIDER` 变量，或设置环境变量：

```bash
export LLM_PROVIDER=anthropic
python mvp-impl/workflow.py --requirement "..."
```

#### Q2: 工作流执行失败怎么办？

**A**: 检查以下几点：
1. 确认 LLM API Key 配置正确
2. 检查网络连接是否正常
3. 查看日志文件获取详细错误信息
4. 尝试使用 `--debug` 模式运行

#### Q3: 如何查看生成的产物？

**A**: 产物保存在 `mvp-impl/output/` 目录下，按项目和时间戳组织：
```
output/
├── calculator/
│   ├── 20260304_005834_01_requirement.md
│   ├── 20260304_005834_02_prd.md
│   ├── 20260304_005834_04_technical_design.md
│   └── 20260304_005834_05_code.md
```

#### Q4: 支持哪些编程语言的代码生成？

**A**: 目前主要支持：
- Python
- JavaScript/TypeScript
- HTML/CSS

可通过配置扩展支持更多语言。

#### Q5: 如何自定义产物模板？

**A**: 在 `templates/` 目录下创建自定义模板，并在 `project_types.yaml` 中引用：

```yaml
project_types:
  custom_type:
    templates:
      prd: "templates/my_prd_template.md"
```

### 故障排除

#### 问题: API Key 无效

```
Error: Invalid API key
```

**解决方案**:
1. 确认 API Key 格式正确
2. 检查 API Key 是否过期
3. 确认账户余额充足

#### 问题: 网络超时

```
Error: Connection timeout
```

**解决方案**:
1. 检查网络连接
2. 配置代理 (如需要)
3. 增加超时时间配置

#### 问题: 内存不足

```
Error: Out of memory
```

**解决方案**:
1. 减少并发请求数
2. 使用更小的模型
3. 增加系统内存

### 最佳实践

1. **需求描述要清晰**
   - 明确功能需求
   - 提供具体的使用场景
   - 指定技术栈偏好

2. **分阶段验证**
   - 在每个阶段检查产物质量
   - 及时提供反馈和修改建议

3. **合理使用 Mock 模式**
   - 开发测试时使用 Mock 模式
   - 生产环境使用真实 LLM

4. **定期清理输出**
   - 定期清理 `output/` 目录
   - 归档重要项目

---

## 示例项目

### Calculator Demo

完整的网页计算器示例：

```bash
# 运行示例
python mvp-impl/workflow.py --requirement "创建一个网页计算器，支持加减乘除基本运算，有清晰的数字显示和操作按钮" --type web_app
```

#### 生成的产物

1. **需求文档** (`01_requirement.md`)
   - 功能需求分析
   - 用户故事
   - 验收标准

2. **PRD 文档** (`02_prd.md`)
   - 产品背景
   - 功能规格
   - UI/UX 设计要点

3. **技术设计** (`04_technical_design.md`)
   - 架构设计
   - 技术选型
   - 接口定义

4. **代码实现** (`05_code.md`)
   - HTML 结构
   - CSS 样式
   - JavaScript 逻辑

#### 运行生成的代码

```bash
# 找到生成的代码文件
cd mvp-impl/output/calculator/latest

# 打开 HTML 文件
open calculator.html  # macOS
xdg-open calculator.html  # Linux
start calculator.html  # Windows
```

### CLI 工具示例

```bash
python mvp-impl/workflow.py --requirement "创建一个命令行文件重命名工具，支持批量重命名和正则表达式" --type cli_tool
```

### API 服务示例

```bash
python mvp-impl/workflow.py --requirement "创建一个 REST API 服务，提供用户 CRUD 操作" --type api_service
```

---

## 附录

### 相关文档

- [API 参考文档](./API_REFERENCE.md)
- [技术架构](../TECHNICAL_ARCHITECTURE.md)
- [产物标准](../DELIVERABLE_STANDARDS.md)

### 获取帮助

- 查看项目 README
- 提交 Issue
- 联系开发团队

---

*最后更新: 2026-03-04*
