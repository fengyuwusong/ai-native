# 发布 Agent (Release Agent)

P6-6 实现的发布 Agent，负责将代码产物发布到各种平台。

## 功能特性

### 1. 支持的发布平台

- **GitHub Pages** - 静态网站托管
- **GitHub Releases** - GitHub 版本发布
- **Docker** - Docker Hub 镜像发布
- **Vercel** - 前端项目部署
- **PyPI** - Python 包发布
- **npm** - JavaScript 包发布

### 2. 核心功能

- ✅ 版本管理（自动生成或手动指定）
- ✅ 测试验证（可配置跳过）
- ✅ LLM 模式和 Mock 模式
- ✅ 发布日志生成
- ✅ 下载链接生成
- ✅ 发布状态跟踪

### 3. 发布结果结构

```python
{
    "platform": "github_releases",          # 平台 ID
    "platform_name": "GitHub Releases",     # 平台名称
    "version": "v1.0.0",                    # 版本号
    "release_time": "2024-01-01T12:00:00", # 发布时间
    "release_url": "https://...",           # 发布 URL
    "release_log": "# Release v1.0.0\n...", # 发布日志
    "download_links": [                     # 下载链接
        {"name": "Source Code (zip)", "url": "https://..."}
    ],
    "status": "success",                    # 发布状态
    "metadata": {                           # 元数据
        "project_type": "web_app",
        "test_passed": true,
        "artifacts_count": 3
    }
}
```

## 使用方法

### 1. 作为 Agent 使用

```python
from agent_plugin import ReleaseAgent, AgentContext

# 创建 Agent
agent = ReleaseAgent(config={
    "platform": "github_releases",
    "project_type": "web_app",
    "version": "v1.0.0"  # 可选，默认自动生成
})

# 创建上下文
context = AgentContext(
    workflow_id="my_workflow",
    input_data={},
    artifacts={
        "code": code_result,  # 代码产物
        "test": test_result   # 测试产物
    }
)

# 执行发布
result = agent.execute(context)

if result.success:
    print(f"发布成功: {result.output['release_url']}")
else:
    print(f"发布失败: {result.error}")
```

### 2. 使用 workflow 函数

```python
from workflow import run_release_agent, get_supported_release_platforms

# 获取支持的平台列表
platforms = get_supported_release_platforms()
for platform in platforms:
    print(f"{platform['id']}: {platform['name']}")

# 执行发布
result = run_release_agent(
    code_result=code_result,
    test_result=test_result,
    platform="github_releases",
    project_type="web_app",
    version="v1.0.0"
)

if result["success"]:
    print(f"发布成功: {result['release_url']}")
```

### 3. 通过 Web API

#### 执行发布
```bash
POST /api/agents/release
Content-Type: application/json

{
    "code": {"files": [...]},
    "test": {"test_suites": {...}},
    "platform": "github_releases",
    "project_type": "web_app",
    "version": "v1.0.0"
}

# 响应
{
    "success": true,
    "task_id": "uuid",
    "status": "pending"
}
```

#### 获取发布结果
```bash
GET /api/agents/release/{task_id}

# 响应
{
    "success": true,
    "task_id": "uuid",
    "status": "completed",
    "release_info": {
        "platform": "github_releases",
        "version": "v1.0.0",
        "release_url": "https://...",
        ...
    }
}
```

#### 获取支持的平台列表
```bash
GET /api/agents/release/platforms

# 响应
{
    "success": true,
    "platforms": [
        {
            "id": "github_releases",
            "name": "GitHub Releases",
            "description": "GitHub 版本发布",
            "requires": ["GITHUB_TOKEN"]
        },
        ...
    ]
}
```

## 配置选项

### Agent 配置

```python
config = {
    "platform": "github_releases",  # 发布平台（必需）
    "project_type": "web_app",      # 项目类型（可选）
    "version": "v1.0.0",            # 版本号（可选，默认自动生成）
    "skip_tests": False             # 是否跳过测试验证（可选，默认 False）
}
```

### 平台要求

每个平台可能需要特定的环境变量或配置：

| 平台 | 需要的环境变量 |
|------|---------------|
| GitHub Pages | GITHUB_TOKEN |
| GitHub Releases | GITHUB_TOKEN |
| Docker | DOCKER_USERNAME, DOCKER_PASSWORD |
| Vercel | VERCEL_TOKEN |
| PyPI | PYPI_TOKEN |
| npm | NPM_TOKEN |

## 测试

### 运行单元测试

```bash
cd mvp-impl
python3 -m pytest tests/test_release_agent.py -v
```

### 运行演示脚本

```bash
python3 demo_release_agent.py
```

## 审计日志

发布 Agent 会自动记录审计日志（如果审计系统可用），包括：

- 发布开始时间
- 发布平台
- 版本号
- 发布结果（成功/失败）
- 错误信息（如果失败）

## 通知

发布成功后会自动发送通知（如果通知系统可用），通知内容包括：

- 项目名称
- 发布平台
- 版本号
- 发布 URL

## 架构设计

```
ReleaseAgent
├── execute()               # 主执行方法
├── _validate_tests()       # 测试验证
├── _auto_version()         # 自动版本号生成
├── _release_with_llm()     # LLM 模式发布
├── _mock_release()         # Mock 模式发布
└── SUPPORTED_PLATFORMS     # 支持的平台配置
```

## 未来扩展

- [ ] 支持更多发布平台（AWS, Azure, Google Cloud 等）
- [ ] 实现真实的发布功能（目前是 Mock）
- [ ] 支持蓝绿部署和金丝雀发布
- [ ] 发布回滚功能
- [ ] 发布通知和审批流程
- [ ] 发布历史和版本对比

## 相关文件

- `mvp-impl/agent_plugin.py` - ReleaseAgent 实现
- `mvp-impl/workflow.py` - 发布相关函数
- `mvp-web/app.py` - Web API 端点
- `mvp-impl/tests/test_release_agent.py` - 单元测试
- `demo_release_agent.py` - 演示脚本
