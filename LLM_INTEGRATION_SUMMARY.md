# LLM 实际集成修改总结

## 修改概述

将前端从使用 mock 数据改为接入实际的 LLM 执行，支持使用配置好的 GLM provider。

## 修改内容

### 1. 后端修改 (`mvp-web/app.py`)

#### 1.1 添加 workflow 模块导入
```python
# 导入 workflow 执行函数
try:
    from workflow import run_workflow_with_agents
    WORKFLOW_AVAILABLE = True
except ImportError:
    WORKFLOW_AVAILABLE = False
    print("⚠️ workflow 模块未找到")
```

#### 1.2 修改 `run_workflow` 方法
- 添加 `project_type` 参数支持
- 使用 `asyncio.to_thread()` 在线程池中执行同步的 `run_workflow_with_agents()` 函数
- 保留 WebSocket 实时进度推送功能
- 当 `WORKFLOW_AVAILABLE` 为 False 时，自动降级到 mock 模式

关键代码：
```python
async def run_workflow(self, workflow_id: str, user_input: str, project_type: str = "calculator"):
    """执行完整工作流 - 使用实际的 workflow.py"""
    if not WORKFLOW_AVAILABLE:
        # 降级到 mock 模式
        ...
    else:
        # 使用实际的 workflow 执行
        def execute_workflow():
            return run_workflow_with_agents(user_input, project_type)

        result = await asyncio.to_thread(execute_workflow)
        # 处理结果并更新 WebSocket 状态
        ...
```

#### 1.3 修改 `start_workflow` API 端点
- 添加 `project_type` 参数支持
- 返回响应中包含 `llm_provider` 信息

```python
async def start_workflow(input: dict):
    """启动工作流"""
    project_type = input.get("project_type", "calculator")
    asyncio.create_task(engine.run_workflow(workflow_id, user_input, project_type))
    return {
        "workflow_id": workflow_id,
        "status": "started",
        "project_type": project_type,
        "llm_provider": LLM_PROVIDER
    }
```

### 2. 前端修改 (`mvp-web/static/index.html`)

#### 2.1 重写 `startWorkflow` 函数
- 从前端 mock 执行改为调用后端 API
- 建立 WebSocket 连接接收实时进度
- 处理各种 WebSocket 消息类型

关键代码：
```javascript
async function startWorkflow() {
    // 使用 WebSocket 连接后端
    await runWorkflowWithBackend(input);
}

async function runWorkflowWithBackend(userInput) {
    // 建立 WebSocket 连接
    ws = new WebSocket(wsUrl);

    // 处理 WebSocket 消息
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
    };

    // 调用后端 API 启动 workflow
    const response = await fetch('/api/workflow/start', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            requirement: userInput,
            project_type: projectType
        })
    });
}
```

#### 2.2 添加 WebSocket 消息处理函数
- `handleWebSocketMessage()` - 路由不同类型的消息
- `handleAgentStarted()` - 处理 agent 开始执行
- `handleAgentProgress()` - 处理进度更新
- `handleAgentFinished()` - 处理 agent 完成并保存产物
- `handleWorkflowFinished()` - 处理 workflow 完成
- `handleWorkflowFailed()` - 处理 workflow 失败

## 配置验证

### 环境变量配置（已配置）
```bash
LLM_PROVIDER=glm
GLM_API_KEY=f89ce4b6f9944b5495be0cea4a013bef.3wIuLS3UMdDXuUVS
GLM_MODEL=glm-4-flash
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

### GLM Provider 支持
`mvp-impl/workflow.py` 中已实现 GLM provider 支持：
- 使用智谱AI 的 OpenAI 兼容 API
- 支持自定义 base_url 和 model
- 包含完整的错误处理

## 工作流程

1. 用户在前端输入需求并点击"开始执行"
2. 前端建立 WebSocket 连接到 `/ws` 端点
3. 前端调用 `/api/workflow/start` API，传递需求和项目类型
4. 后端使用 `asyncio.to_thread()` 在线程池中执行 `run_workflow_with_agents()`
5. `run_workflow_with_agents()` 通过 AgentOrchestrator 编排各个 agent
6. 每个 agent 调用 `call_llm()` 函数，该函数根据 `LLM_PROVIDER` 配置调用实际的 LLM
7. GLM API 被调用，获取实际的 AI 响应
8. 后端通过 WebSocket 推送进度更新到前端
9. 前端实时更新 UI 显示执行进度和产物

## 支持的 LLM Providers

系统支持以下 LLM providers（通过 `LLM_PROVIDER` 环境变量配置）：
- `mock` - Mock 模式（用于测试）
- `openai` - OpenAI GPT-4o/GPT-4 Turbo
- `anthropic` - Claude 3.5/4 Sonnet
- `glm` - 智谱AI GLM-4 系列
- `azure` - Azure OpenAI
- `gemini` - Google Gemini 1.5
- `ollama` - 本地模型（Llama2, Mistral, Qwen2等）
- `zai/*` - ZAI 自定义模型（如 zai/glm-5）

## 测试建议

1. 启动后端服务：
```bash
cd mvp-web && python app.py
```

2. 访问前端：`http://localhost:8080`

3. 输入测试需求，例如："创建一个简单的计算器"

4. 观察控制台输出，应该看到：
```
🚀 开始执行实际 workflow (LLM_PROVIDER=glm, project_type=calculator)
```

5. 观察 WebSocket 消息和前端 UI 实时更新

## 注意事项

1. **API Key 安全**：确保 `.env` 文件不被提交到版本控制
2. **并发限制**：GLM API 有速率限制，避免短时间内发起过多请求
3. **超时处理**：GLM API 调用设置了 60 秒超时
4. **错误处理**：如果 GLM API 调用失败，系统会自动降级到 mock 模式
5. **产物管理**：生成的产物会保存到 `mvp-impl/output/<project_name>/` 目录

## 后续优化建议

1. **流式输出**：实现 LLM 响应的流式输出，提升用户体验
2. **进度条优化**：在后端执行过程中提供更细粒度的进度更新
3. **错误重试**：增强 API 调用失败的重试机制
4. **成本控制**：添加 token 使用统计和成本控制
5. **模型选择**：在前端 UI 中添加模型选择功能
