# LLM 集成测试指南

## ✅ 修改完成总结

已成功将前端从 mock 数据模式切换到实际的 LLM 执行模式，现在系统使用您配置好的 GLM provider。

## 📋 已完成的修改

### 1. 后端修改 (`mvp-web/app.py`)
- ✅ 添加了 `workflow` 模块导入
- ✅ 修改 `run_workflow` 方法，调用实际的 `run_workflow_with_agents()` 函数
- ✅ 使用 `asyncio.to_thread()` 在线程池中执行同步 workflow
- ✅ 保留 WebSocket 实时进度推送
- ✅ 添加 `project_type` 参数支持
- ✅ 修改 `start_workflow` API 端点，返回 LLM provider 信息

### 2. 前端修改 (`mvp-web/static/index.html`)
- ✅ 重写 `startWorkflow` 函数，从 mock 执行改为调用后端 API
- ✅ 添加 WebSocket 连接和消息处理
- ✅ 实现实时进度更新
- ✅ 添加错误处理和降级机制

### 3. 配置验证
- ✅ GLM API Key 已配置
- ✅ GLM Model 已设置 (glm-4-flash)
- ✅ GLM Base URL 已配置
- ✅ API 连接测试通过

## 🚀 快速开始测试

### 步骤 1：启动后端服务

```bash
cd /root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-web
python3 app.py
```

你应该看到类似输出：
```
✅ 已注册 Agent: requirement (v1.0.0)
✅ 已注册 Agent: prd_generation (v1.0.0)
...
🚀 Starting server at http://0.0.0.0:8080
```

### 步骤 2：访问前端

在浏览器中打开：`http://localhost:8080`

### 步骤 3：测试执行

1. 在页面中的"需求输入"框中输入测试需求，例如：
   - "创建一个简单的网页计算器"
   - "开发一个待办事项管理应用"

2. 点击"🚀 开始执行"按钮

3. 观察执行过程：
   - 你应该看到各个阶段（需求整理、PRD生成、技术设计等）依次执行
   - 每个阶段会显示实时进度（0% → 100%）
   - 执行完成后会展示生成的产物

### 步骤 4：查看后端日志

在后端控制台，你应该看到类似输出：
```
🚀 开始执行实际 workflow (LLM_PROVIDER=glm, project_type=calculator)
📝 Agent: 需求整理
📝 Agent: PRD 生成
...
```

## 🧪 验证要点

### ✅ 检查清单

- [ ] 后端服务成功启动，没有错误
- [ ] 前端页面可以正常访问
- [ ] 点击"开始执行"后，前端显示执行进度
- [ ] 后端日志显示 "🚀 开始执行实际 workflow"
- [ ] 各个 agent 依次执行完成
- [ ] 生成的产物内容合理（不是 mock 数据）
- [ ] WebSocket 连接正常，实时更新进度

### ❌ 常见问题排查

**问题 1：前端无法连接后端**
```
解决方案：
1. 检查后端服务是否启动：ps aux | grep app.py
2. 检查端口是否被占用：lsof -i :8080
3. 检查防火墙设置
```

**问题 2：GLM API 调用失败**
```
解决方案：
1. 检查 API Key 是否正确：cat .env | grep GLM_API_KEY
2. 运行测试脚本：python3 test_glm_connection.py
3. 检查网络连接：curl https://open.bigmodel.cn
```

**问题 3：产物内容异常**
```
解决方案：
1. 检查 LLM_PROVIDER 是否设置为 glm
2. 查看后端日志中的错误信息
3. 检查 output 目录中的产物文件
```

## 📊 测试命令汇总

```bash
# 1. 测试 GLM API 连接
python3 test_glm_connection.py

# 2. 启动后端服务
cd mvp-web && python3 app.py

# 3. 检查后端日志
tail -f /var/log/ai-workflow/app.log  # 如果配置了日志

# 4. 查看生成的产物
ls -la mvp-impl/output/

# 5. 重启服务（如果需要）
cd mvp-web && ./manage-service.sh restart
```

## 🎯 预期结果

成功运行后，你应该能够：

1. **实时看到执行进度**
   - 需求整理 → PRD生成 → 技术设计 → 代码生成 → 测试验证 → 发布

2. **获得实际的 AI 生成内容**
   - 结构化的需求文档
   - 完整的 PRD
   - 技术设计方案
   - 可运行的代码
   - 测试用例

3. **产物被正确保存**
   - 位置：`mvp-impl/output/<project_type>/`
   - 格式：JSON 或 Markdown

## 🔍 监控和调试

### 查看后端日志
```bash
# 实时查看日志
tail -f mvp-web/app.log

# 查看 workflow 执行记录
sqlite3 mvp-impl/data/workflow.db "SELECT * FROM executions ORDER BY created_at DESC LIMIT 5;"
```

### 查看 WebSocket 消息
打开浏览器开发者工具（F12），切换到 Console 标签，你会看到：
```
收到 WebSocket 消息: {type: "agent_started", stage: "requirement", ...}
收到 WebSocket 消息: {type: "agent_progress", stage: "requirement", progress: 50, ...}
...
```

### 性能监控
访问健康检查端点：
```
http://localhost:8080/api/health
```

## 📝 下一步建议

1. **优化用户体验**
   - 添加项目类型选择器到前端 UI
   - 实现流式输出显示
   - 添加执行历史记录

2. **增强稳定性**
   - 实现更细粒度的重试机制
   - 添加请求限流
   - 优化错误提示

3. **扩展功能**
   - 支持多轮对话
   - 添加产物版本管理
   - 实现产物对比功能

---

如有任何问题，请查看 `LLM_INTEGRATION_SUMMARY.md` 获取详细的技术说明。
