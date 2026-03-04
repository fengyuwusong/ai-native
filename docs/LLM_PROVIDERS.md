# LLM Provider 配置指南

本项目支持多种 LLM Provider，可以根据需求选择最适合的方案。

## 支持的 Provider

| Provider | 状态 | 特点 | 适用场景 |
|----------|------|------|----------|
| **mock** | ✅ | 无需 API，内置响应 | 开发测试、演示 |
| **openai** | ✅ | GPT-4o 等模型 | 通用场景 |
| **anthropic** | ✅ | Claude 3.5 等模型 | 长上下文、安全场景 |
| **azure** | ✅ | 企业级 OpenAI 部署 | 企业应用、合规要求 |
| **gemini** | ✅ | Gemini 1.5 Pro/Flash | 多模态、长上下文 |
| **ollama** | ✅ | 本地部署模型 | 隐私保护、离线使用 |

## 配置方法

### 1. Mock（默认）

无需配置，适合开发和测试。

```bash
LLM_PROVIDER=mock
```

### 2. OpenAI

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o  # 可选: gpt-4-turbo, gpt-3.5-turbo
# OPENAI_BASE_URL=https://api.openai.com/v1  # 可选代理
```

获取 API Key: https://platform.openai.com/api-keys

### 3. Anthropic Claude

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key-here
ANTHROPIC_MODEL=claude-sonnet-4-20250514  # 可选: claude-opus-4, claude-haiku
```

获取 API Key: https://console.anthropic.com/

### 4. Azure OpenAI

企业级部署，需要 Azure 订阅。

```bash
LLM_PROVIDER=azure
AZURE_OPENAI_API_KEY=your-azure-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o-deployment  # 你的部署名称
AZURE_OPENAI_API_VERSION=2024-02-01
```

部署指南: https://learn.microsoft.com/azure/ai-services/openai/

### 5. Google Gemini

```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-1.5-flash  # 可选: gemini-1.5-pro, gemini-pro
```

获取 API Key: https://makersuite.google.com/app/apikey

### 6. Ollama（本地模型）

无需 API Key，完全本地运行。

**安装 Ollama:**
```bash
# macOS/Linux
curl -fsSL https://ollama.com/install.sh | sh

# 拉取模型
ollama pull llama2
ollama pull mistral
ollama pull qwen2
```

**配置:**
```bash
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2  # 可选: mistral, codellama, qwen2, phi3
```

## 性能对比

| Provider | 响应速度 | 输出质量 | 成本 | 上下文长度 |
|----------|----------|----------|------|-----------|
| GPT-4o | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 💰💰💰 | 128K |
| Claude 3.5 Sonnet | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 💰💰💰 | 200K |
| Gemini 1.5 Flash | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 💰 | 1M |
| Gemini 1.5 Pro | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 💰💰 | 2M |
| Ollama (本地) | ⭐⭐⭐ | ⭐⭐⭐ | 免费 | 取决于模型 |
| Mock | ⭐⭐⭐⭐⭐ | ⭐⭐ | 免费 | N/A |

## 推荐配置

### 开发测试
```bash
LLM_PROVIDER=mock
```

### 日常使用（平衡）
```bash
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-1.5-flash
```

### 高质量输出
```bash
LLM_PROVIDER=openai
OPENAI_MODEL=gpt-4o
# 或
LLM_PROVIDER=anthropic
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

### 企业部署
```bash
LLM_PROVIDER=azure
```

### 隐私保护/离线
```bash
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama2
```

## 切换 Provider

只需修改 `.env` 文件中的 `LLM_PROVIDER` 即可切换：

```bash
# 切换到 OpenAI
LLM_PROVIDER=openai

# 切换到 Gemini
LLM_PROVIDER=gemini

# 切换到本地
LLM_PROVIDER=ollama
```

系统会自动使用对应的配置，无需修改代码。

## 错误处理

所有 Provider 都内置了：
- 自动重试机制（网络错误、API 限流）
- 优雅降级（失败时回退到 Mock）
- 错误监控和日志

## 扩展新 Provider

要添加新的 Provider，修改 `mvp-impl/workflow.py` 中的 `_call_llm_impl` 函数：

```python
elif LLM_PROVIDER == "your_provider":
    # 实现调用逻辑
    pass
```

然后添加对应的环境变量配置到 `.env.example`。
