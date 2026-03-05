# 双服务配置总结

## ✅ 配置完成

已成功配置两个独立的服务实例：

### 📋 服务列表

| 服务 | 端口 | 模式 | LLM Provider | 用途 |
|------|------|------|--------------|------|
| **稳定版** | 40399 | Mock | mock | 演示和测试（快速，无API调用） |
| **开发版** | 8080 | Production | glm | 真实开发（使用GLM API） |

## 🚀 启动命令

### 启动所有服务
```bash
# 稳定版 (40399)
/root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-web/start-stable.sh

# 开发版 (8080)
/root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-web/start-dev.sh
```

### 查看日志
```bash
# 稳定版日志
tail -f /root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-web/logs/stable.log

# 开发版日志
tail -f /root/.openclaw/workspace/projects/ai-native-workflow-mvp/mvp-web/logs/dev.log
```

### 停止服务
```bash
pkill -f "python.*app.py"
```

## 🔍 访问地址

- **稳定版**: http://localhost:40399 (使用 Mock 数据，执行快速)
- **开发版**: http://localhost:8080 (使用真实 GLM API，执行较慢)

## 🎯 关键修改

### 1. 前端增强
添加了 `normalizeArtifact()` 函数，可以处理多种数据格式：
- JSON 对象
- 纯文本/Markdown
- 代码文件
- 测试用例

### 2. 后端集成
- ✅ 集成了真实的 `run_workflow_with_agents()` 执行
- ✅ 使用 `asyncio.to_thread()` 在线程池中执行同步 workflow
- ✅ 保留 WebSocket 实时进度推送
- ✅ 支持通过 `project_type` 参数指定项目类型

### 3. 环境隔离
- 稳定版通过 `LLM_PROVIDER=mock` 强制使用 Mock 模式
- 开发版从 `.env` 文件加载完整的 LLM 配置

## 🧪 测试建议

### 稳定版测试 (40399)
```bash
curl http://localhost:40399/api/health
```
预期：快速响应，使用 Mock 数据

### 开发版测试 (8080)
```bash
curl http://localhost:8080/api/health
```
预期：正常响应，使用 GLM API

## 📊 前端功能验证

访问 http://localhost:8080，验证以下功能：

### ✅ 应该正常工作的功能
1. **需求输入**：输入需求描述
2. **执行进度**：实时显示各阶段进度
3. **产物展示**：每个阶段完成后弹出产物展示
4. **质量评分**：显示 AI 评估的质量分数
5. **审核操作**：通过/拒绝/重新生成/编辑产物
6. **多格式支持**：
   - 需求：结构化 JSON 或 Markdown
   - PRD：Markdown 格式
   - 设计：Markdown 格式
   - 代码：文件列表 + 依赖
   - 测试：测试用例 + 结果

### 🔍 故障排查

#### 问题1：弹窗不显示
**原因**：artifact 数据格式不匹配
**解决**：已添加 `normalizeArtifact()` 函数自动转换格式

#### 问题2：产物内容为空
**原因**：WebSocket 消息解析失败
**解决**：检查浏览器控制台日志，查看消息格式

#### 问题3：服务启动失败
**原因**：端口被占用
**解决**：
```bash
lsof -i :40399 -i :8080
kill -9 <PID>
```

## 📝 代码修改摘要

### mvp-web/app.py
- 导入 `run_workflow_with_agents` 函数
- 修改 `run_workflow()` 方法，调用真实 workflow
- 添加 `project_type` 参数支持
- 使用 `asyncio.to_thread()` 执行同步 workflow

### mvp-web/static/index.html
- 添加 `normalizeArtifact()` 函数
- 添加 `renderGenericContent()` 函数
- 增强 `handleAgentFinished()` 函数
- 添加 `handleWebSocketMessage()` 函数
- 实现完整的 WebSocket 消息处理

### 启动脚本
- `start-stable.sh`: 稳定版启动脚本（Mock 模式）
- `start-dev.sh`: 开发版启动脚本（真实 LLM）

## 🎯 下一步

1. **测试弹窗显示**：在开发版 (8080) 中执行一个完整 workflow
2. **验证产物格式**：确保各种类型的 artifact 都能正确显示
3. **性能优化**：如果需要，可以添加流式输出
4. **错误处理**：增强 API 调用失败时的用户体验

## 📞 支持

如有问题，请查看：
- `LLM_INTEGRATION_SUMMARY.md` - 详细的技术说明
- `TESTING_GUIDE.md` - 测试指南
- `logs/stable.log` - 稳定版日志
- `logs/dev.log` - 开发版日志
