# 修复总结

## 修复日期
2026-03-05

## 修复的问题

### 1. ✅ GLM Provider 未实现

**问题描述：**
- web app 前端配置支持 GLM provider
- 测试连接 API 已实现 GLM 支持  
- 但 workflow.py 中的 _call_llm_impl 函数缺少 GLM 实现
- 导致实际运行工作流时抛出 "不支持的 LLM_PROVIDER" 错误

**修复内容：**
- 在 workflow.py 的 _call_llm_impl 函数中添加了 GLM provider 支持
- 使用智谱AI的OpenAI兼容API接口
- 支持自定义 GLM_BASE_URL 和 GLM_MODEL 配置

**修复位置：**
- 文件：mvp-impl/workflow.py
- 函数：_call_llm_impl

### 2. ✅ 审计数据记录缺失

**问题描述：**
- 审计系统实现完善，但 web app 的 WorkflowEngine 没有调用审计日志记录
- log_agent_action 函数使用了不存在的 AuditActionType
- 导致审计数据无法正确记录到数据库

**修复内容：**
1. 修复 log_agent_action 函数使用正确的 AuditActionType
2. 在 WorkflowEngine.run_workflow 中添加审计日志
3. 在 LLM 调用时添加审计日志记录

## 测试验证

检查审计日志：
```bash
sqlite3 mvp-impl/data/audit.db "SELECT COUNT(*) FROM audit_logs;"
```

GLM Provider 测试：
```bash
export LLM_PROVIDER=glm
export GLM_API_KEY=your_api_key
cd mvp-impl && python workflow.py
```

## 文件修改清单
1. mvp-impl/workflow.py - 添加 GLM provider 支持
2. mvp-web/app.py - 修复审计日志记录
3. mvp-web/static/index.html - 前端 provider 卡片修复
