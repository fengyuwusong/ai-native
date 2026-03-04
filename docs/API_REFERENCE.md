# AI Native 工作流 MVP - API 参考文档

> 版本: v1.0
> 基础 URL: `http://localhost:8000`
> 更新日期: 2026-03-04

---

## 目录

1. [概述](#概述)
2. [认证](#认证)
3. [工作流 API](#工作流-api)
4. [产物管理 API](#产物管理-api)
5. [评审 API](#评审-api)
6. [Agent API](#agent-api)
7. [通知 API](#通知-api)
8. [审计 API](#审计-api)
9. [LLM 配置 API](#llm-配置-api)
10. [数据库 API](#数据库-api)
11. [错误码](#错误码)
12. [WebSocket](#websocket)

---

## 概述

AI Native 工作流 API 提供 RESTful 接口，用于管理工作流、产物、评审等资源。

### 通用请求头

```
Content-Type: application/json
Accept: application/json
```

### 通用响应格式

**成功响应**:
```json
{
  "success": true,
  "data": { ... }
}
```

**错误响应**:
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述"
  }
}
```

---

## 认证

> 当前版本暂未实现认证，所有 API 均可公开访问。
> 生产环境请配置适当的认证机制。

---

## 工作流 API

### 启动工作流

创建并启动一个新的工作流实例。

**请求**:
```
POST /api/workflow/start
```

**请求体**:
```json
{
  "requirement": "创建一个网页计算器，支持加减乘除运算"
}
```

**参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| requirement | string | 是 | 需求描述 |

**响应**:
```json
{
  "workflow_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started"
}
```

**示例**:
```bash
curl -X POST http://localhost:8000/api/workflow/start \
  -H "Content-Type: application/json" \
  -d '{"requirement": "创建一个待办事项应用"}'
```

---

## 产物管理 API

### 获取产物标准

获取各阶段产物的标准定义。

**请求**:
```
GET /api/standards
```

**响应**:
```json
{
  "requirement": {
    "name": "结构化需求",
    "required_fields": ["title", "description", "user_story", "acceptance_criteria", "priority"],
    "quality_checklist": ["需求标题是否清晰", "描述是否完整"]
  },
  "prd": {
    "name": "产品需求文档(PRD)",
    "required_fields": ["background", "user_scenarios", "functional_requirements"],
    "quality_checklist": ["背景与目标是否清晰"]
  }
}
```

### 列出产物

获取产物列表。

**请求**:
```
GET /api/artifacts?project_id={project_id}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| project_id | string | 否 | 项目 ID，筛选指定项目的产物 |

**响应**:
```json
{
  "success": true,
  "artifacts": [
    {
      "id": "art-001",
      "name": "Calculator PRD",
      "type": "prd",
      "project_id": "proj-001",
      "version": 3,
      "status": "approved",
      "created_at": "2026-03-04T10:00:00Z",
      "updated_at": "2026-03-04T12:00:00Z"
    }
  ]
}
```

### 获取产物详情

获取单个产物的详细信息。

**请求**:
```
GET /api/artifacts/{artifact_id}
```

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| artifact_id | string | 产物 ID |

**响应**:
```json
{
  "success": true,
  "artifact": {
    "id": "art-001",
    "name": "Calculator PRD",
    "type": "prd",
    "project_id": "proj-001",
    "version": 3,
    "status": "approved",
    "quality_score": 0.85,
    "created_at": "2026-03-04T10:00:00Z",
    "updated_at": "2026-03-04T12:00:00Z",
    "metadata": {
      "author": "agent-prd",
      "reviewer": "user@example.com"
    }
  }
}
```

### 获取产物内容

获取产物的具体内容。

**请求**:
```
GET /api/artifacts/{artifact_id}/content?version={version}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| artifact_id | string | 是 | 产物 ID (路径参数) |
| version | string | 否 | 版本号，不指定则返回最新版本 |

**响应**:
```json
{
  "success": true,
  "content": "# PRD: 网页计算器\n\n## 1. 背景与目标\n...",
  "version": 3,
  "format": "markdown"
}
```

### 获取产物历史

获取产物的版本历史。

**请求**:
```
GET /api/artifacts/{artifact_id}/history
```

**响应**:
```json
{
  "success": true,
  "history": [
    {
      "version": 3,
      "changes": "修复了验收标准的表述",
      "created_at": "2026-03-04T12:00:00Z",
      "author": "agent-prd"
    },
    {
      "version": 2,
      "changes": "补充了非功能需求",
      "created_at": "2026-03-04T11:00:00Z",
      "author": "agent-prd"
    },
    {
      "version": 1,
      "changes": "初始版本",
      "created_at": "2026-03-04T10:00:00Z",
      "author": "agent-prd"
    }
  ]
}
```

### 创建产物

创建一个新的产物。

**请求**:
```
POST /api/artifacts
```

**请求体**:
```json
{
  "name": "Calculator Design",
  "artifact_type": "design",
  "project_id": "proj-001",
  "content": "# 技术设计文档\n\n## 架构设计\n...",
  "metadata": {
    "tech_stack": ["Python", "FastAPI"]
  },
  "changes": "初始版本"
}
```

**参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 产物名称 |
| artifact_type | string | 是 | 产物类型: requirement/prd/design/code/test/release |
| project_id | string | 是 | 项目 ID |
| content | string | 是 | 产物内容 |
| metadata | object | 否 | 元数据 |
| changes | string | 否 | 变更说明 |

**响应**:
```json
{
  "success": true,
  "artifact": {
    "id": "art-002",
    "name": "Calculator Design",
    "type": "design",
    "version": 1
  }
}
```

### 添加产物版本

为现有产物添加新版本。

**请求**:
```
POST /api/artifacts/{artifact_id}/versions
```

**请求体**:
```json
{
  "content": "# PRD: 网页计算器 (v2)\n\n## 1. 背景与目标\n...",
  "changes": "更新了功能需求",
  "is_major": false
}
```

**参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| content | string | 是 | 新版本内容 |
| changes | string | 否 | 变更说明 |
| is_major | boolean | 否 | 是否主版本更新，默认 false |

**响应**:
```json
{
  "success": true,
  "version": 4,
  "message": "版本已创建"
}
```

### 更新产物状态

更新产物的审核状态。

**请求**:
```
POST /api/artifacts/{artifact_id}/status
```

**请求体**:
```json
{
  "status": "approved",
  "comment": "符合质量标准，批准通过"
}
```

**参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 是 | 状态: draft/pending/approved/rejected |
| comment | string | 否 | 状态变更说明 |

**响应**:
```json
{
  "success": true,
  "message": "状态已更新"
}
```

### 比较产物版本

比较两个版本的差异。

**请求**:
```
GET /api/artifacts/{artifact_id}/compare?from={v1}&to={v2}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| from | string | 是 | 起始版本 |
| to | string | 是 | 目标版本 |

**响应**:
```json
{
  "success": true,
  "comparison": {
    "from_version": 2,
    "to_version": 3,
    "diff": "--- v2\n+++ v3\n@@ -1,5 +1,5 @@\n...",
    "additions": 10,
    "deletions": 5
  }
}
```

---

## 评审 API

### 获取评审统计

获取评审相关的统计数据。

**请求**:
```
GET /api/review/stats
```

**响应**:
```json
{
  "total_reviews": 42,
  "pending_reviews": 5,
  "completed_reviews": 37,
  "average_score": 0.82
}
```

### 获取待审列表

获取等待评审的产物列表。

**请求**:
```
GET /api/review/pending
```

**响应**:
```json
{
  "success": true,
  "pending": [
    {
      "id": "rev-001",
      "artifact_id": "art-001",
      "artifact_name": "Calculator PRD",
      "created_at": "2026-03-04T10:00:00Z",
      "quality_score": 0.75
    }
  ]
}
```

### 获取评审列表

获取所有评审记录。

**请求**:
```
GET /api/review/list
```

**响应**:
```json
{
  "success": true,
  "reviews": [
    {
      "id": "rev-001",
      "artifact_id": "art-001",
      "status": "completed",
      "score": 0.85,
      "reviewer": "user@example.com",
      "created_at": "2026-03-04T10:00:00Z",
      "completed_at": "2026-03-04T11:00:00Z"
    }
  ]
}
```

### 获取评审详情

获取单个评审的详细信息。

**请求**:
```
GET /api/review/{review_id}
```

**响应**:
```json
{
  "success": true,
  "review": {
    "id": "rev-001",
    "artifact_id": "art-001",
    "status": "completed",
    "score": 0.85,
    "reviewer": "user@example.com",
    "comments": [
      {
        "id": "cmt-001",
        "content": "验收标准需要更具体",
        "created_at": "2026-03-04T10:30:00Z"
      }
    ],
    "created_at": "2026-03-04T10:00:00Z",
    "completed_at": "2026-03-04T11:00:00Z"
  }
}
```

### 创建评审

为产物创建评审任务。

**请求**:
```
POST /api/review/create
```

**请求体**:
```json
{
  "artifact_id": "art-001",
  "reviewer": "user@example.com"
}
```

**响应**:
```json
{
  "success": true,
  "review": {
    "id": "rev-002",
    "artifact_id": "art-001",
    "status": "pending"
  }
}
```

### 开始评审

标记评审开始。

**请求**:
```
POST /api/review/{review_id}/start
```

**响应**:
```json
{
  "success": true,
  "message": "评审已开始"
}
```

### 完成评审

提交评审结果。

**请求**:
```
POST /api/review/{review_id}/complete
```

**请求体**:
```json
{
  "approved": true,
  "score": 0.85,
  "feedback": "整体质量良好，验收标准清晰"
}
```

**参数**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| approved | boolean | 是 | 是否通过 |
| score | number | 否 | 评分 (0-1) |
| feedback | string | 否 | 评审反馈 |

**响应**:
```json
{
  "success": true,
  "message": "评审已完成"
}
```

### 添加评审评论

为评审添加评论。

**请求**:
```
POST /api/review/{review_id}/comment
```

**请求体**:
```json
{
  "content": "建议增加异常处理的描述",
  "section": "functional_requirements"
}
```

**响应**:
```json
{
  "success": true,
  "comment": {
    "id": "cmt-002",
    "content": "建议增加异常处理的描述",
    "created_at": "2026-03-04T10:30:00Z"
  }
}
```

### 删除评审

删除评审记录。

**请求**:
```
DELETE /api/review/{review_id}
```

**响应**:
```json
{
  "success": true,
  "message": "评审已删除"
}
```

---

## Agent API

### 发布 Agent

执行发布任务。

**请求**:
```
POST /api/agents/release
```

**请求体**:
```json
{
  "project_id": "proj-001",
  "version": "1.0.0",
  "platforms": ["docker", "pypi"],
  "config": {
    "docker_image": "myapp:latest",
    "pypi_package": "myapp"
  }
}
```

**响应**:
```json
{
  "success": true,
  "task_id": "task-001",
  "status": "running"
}
```

### 获取发布任务状态

**请求**:
```
GET /api/agents/release/{task_id}
```

**响应**:
```json
{
  "success": true,
  "task": {
    "id": "task-001",
    "status": "completed",
    "progress": 100,
    "result": {
      "docker": "pushed",
      "pypi": "published"
    },
    "logs": ["Building Docker image...", "Pushing to registry..."]
  }
}
```

### 获取支持的平台

**请求**:
```
GET /api/agents/release/platforms
```

**响应**:
```json
{
  "success": true,
  "platforms": [
    {"id": "docker", "name": "Docker", "enabled": true},
    {"id": "pypi", "name": "PyPI", "enabled": true},
    {"id": "npm", "name": "NPM", "enabled": false}
  ]
}
```

### 列出发布任务

**请求**:
```
GET /api/agents/release
```

**响应**:
```json
{
  "success": true,
  "tasks": [
    {
      "id": "task-001",
      "project_id": "proj-001",
      "status": "completed",
      "created_at": "2026-03-04T10:00:00Z"
    }
  ]
}
```

### 删除发布任务

**请求**:
```
DELETE /api/agents/release/{task_id}
```

**响应**:
```json
{
  "success": true,
  "message": "任务已删除"
}
```

### 测试生成 Agent

**请求**:
```
POST /api/agents/test-generation
```

**请求体**:
```json
{
  "code_artifact_id": "art-code-001",
  "test_types": ["unit", "integration"],
  "coverage_target": 80
}
```

**响应**:
```json
{
  "success": true,
  "task_id": "test-task-001",
  "status": "running"
}
```

### 获取测试生成状态

**请求**:
```
GET /api/agents/test-generation/{task_id}
```

**响应**:
```json
{
  "success": true,
  "task": {
    "id": "test-task-001",
    "status": "completed",
    "tests_generated": 15,
    "coverage_estimate": 82
  }
}
```

### 测试执行 Agent

**请求**:
```
POST /api/agents/test-execution
```

**请求体**:
```json
{
  "test_artifact_id": "art-test-001",
  "env": "staging"
}
```

**响应**:
```json
{
  "success": true,
  "execution_id": "exec-001",
  "status": "running"
}
```

### 获取测试执行状态

**请求**:
```
GET /api/agents/test-execution/{execution_id}
```

**响应**:
```json
{
  "success": true,
  "execution": {
    "id": "exec-001",
    "status": "completed",
    "total_tests": 20,
    "passed": 18,
    "failed": 2,
    "duration_ms": 5000
  }
}
```

---

## 通知 API

### 获取通知状态

**请求**:
```
GET /api/notification/status
```

**响应**:
```json
{
  "success": true,
  "enabled": true,
  "pending_count": 3
}
```

### 获取通知配置

**请求**:
```
GET /api/notification/config
```

**响应**:
```json
{
  "success": true,
  "config": {
    "webhook_url": "https://hooks.example.com/...",
    "email_enabled": true,
    "events": ["workflow_complete", "review_required"]
  }
}
```

### 发送测试通知

**请求**:
```
POST /api/notification/test
```

**请求体**:
```json
{
  "channel": "webhook"
}
```

**响应**:
```json
{
  "success": true,
  "message": "测试通知已发送"
}
```

### 获取通知历史

**请求**:
```
GET /api/notification/history
```

**响应**:
```json
{
  "success": true,
  "history": [
    {
      "id": "notif-001",
      "event": "workflow_complete",
      "status": "sent",
      "sent_at": "2026-03-04T10:00:00Z"
    }
  ]
}
```

### 切换通知状态

**请求**:
```
POST /api/notification/toggle
```

**请求体**:
```json
{
  "enabled": true
}
```

**响应**:
```json
{
  "success": true,
  "enabled": true
}
```

---

## 审计 API

### 获取审计日志列表

**请求**:
```
GET /api/audit/logs?action_type={type}&severity={level}&start={date}&end={date}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| action_type | string | 否 | 操作类型筛选 |
| severity | string | 否 | 严重级别: info/warning/error/critical |
| start | string | 否 | 开始日期 (ISO 8601) |
| end | string | 否 | 结束日期 (ISO 8601) |

**响应**:
```json
{
  "success": true,
  "logs": [
    {
      "id": "log-001",
      "action_type": "workflow_start",
      "severity": "info",
      "message": "工作流启动",
      "user_id": "user-001",
      "timestamp": "2026-03-04T10:00:00Z"
    }
  ],
  "total": 100
}
```

### 获取审计日志详情

**请求**:
```
GET /api/audit/logs/{log_id}
```

**响应**:
```json
{
  "success": true,
  "log": {
    "id": "log-001",
    "action_type": "workflow_start",
    "severity": "info",
    "message": "工作流启动",
    "details": {
      "workflow_id": "wf-001",
      "requirement": "创建计算器"
    },
    "user_id": "user-001",
    "timestamp": "2026-03-04T10:00:00Z"
  }
}
```

### 获取审计统计

**请求**:
```
GET /api/audit/stats
```

**响应**:
```json
{
  "success": true,
  "stats": {
    "total_logs": 1000,
    "by_severity": {
      "info": 800,
      "warning": 150,
      "error": 45,
      "critical": 5
    },
    "by_action": {
      "workflow_start": 50,
      "artifact_create": 200,
      "review_complete": 100
    }
  }
}
```

### 导出审计日志

**请求**:
```
GET /api/audit/export?format={format}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| format | string | 否 | 导出格式: json/csv，默认 json |

**响应**:
- JSON: 返回日志数组
- CSV: 返回可下载的 CSV 文件

### 创建审计日志

**请求**:
```
POST /api/audit/logs
```

**请求体**:
```json
{
  "action_type": "custom_action",
  "severity": "info",
  "message": "自定义审计事件",
  "details": {
    "key": "value"
  }
}
```

**响应**:
```json
{
  "success": true,
  "log_id": "log-002"
}
```

### 获取操作类型列表

**请求**:
```
GET /api/audit/action-types
```

**响应**:
```json
{
  "success": true,
  "types": [
    "workflow_start",
    "workflow_complete",
    "workflow_fail",
    "artifact_create",
    "artifact_update",
    "review_start",
    "review_complete"
  ]
}
```

### 获取严重级别列表

**请求**:
```
GET /api/audit/severities
```

**响应**:
```json
{
  "success": true,
  "severities": ["info", "warning", "error", "critical"]
}
```

### 清理审计日志

**请求**:
```
POST /api/audit/cleanup
```

**请求体**:
```json
{
  "older_than_days": 90
}
```

**响应**:
```json
{
  "success": true,
  "deleted_count": 500
}
```

### 审计对比

**请求**:
```
GET /api/audit/comparison?period1={start1,end1}&period2={start2,end2}
```

**响应**:
```json
{
  "success": true,
  "comparison": {
    "period1": {
      "start": "2026-02-01",
      "end": "2026-02-28",
      "total": 500,
      "by_severity": {"error": 20}
    },
    "period2": {
      "start": "2026-03-01",
      "end": "2026-03-04",
      "total": 100,
      "by_severity": {"error": 5}
    },
    "change": {
      "total": -80,
      "error_rate": -25
    }
  }
}
```

---

## LLM 配置 API

### 获取 LLM 配置

**请求**:
```
GET /api/llm/config
```

**响应**:
```json
{
  "success": true,
  "config": {
    "provider": "openai",
    "model": "gpt-4",
    "available_providers": ["openai", "anthropic", "glm", "mock"]
  }
}
```

### 更新 LLM 配置

**请求**:
```
POST /api/llm/config
```

**请求体**:
```json
{
  "provider": "anthropic",
  "model": "claude-3-opus-20240229",
  "api_key": "sk-ant-xxx"
}
```

**响应**:
```json
{
  "success": true,
  "message": "配置已更新"
}
```

### 测试 LLM 连接

**请求**:
```
POST /api/llm/test
```

**请求体**:
```json
{
  "prompt": "Hello, this is a test."
}
```

**响应**:
```json
{
  "success": true,
  "response": "Hello! How can I help you today?",
  "latency_ms": 500
}
```

---

## 数据库 API

### 获取数据库统计

**请求**:
```
GET /api/db/statistics
```

**响应**:
```json
{
  "success": true,
  "statistics": {
    "total_projects": 10,
    "total_artifacts": 50,
    "total_executions": 100
  }
}
```

### 获取执行记录列表

**请求**:
```
GET /api/db/executions?status={status}&limit={n}
```

**参数**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 否 | 状态筛选: running/completed/failed |
| limit | number | 否 | 返回数量限制，默认 50 |

**响应**:
```json
{
  "success": true,
  "executions": [
    {
      "id": "exec-001",
      "workflow_id": "wf-001",
      "status": "completed",
      "started_at": "2026-03-04T10:00:00Z",
      "completed_at": "2026-03-04T11:00:00Z"
    }
  ]
}
```

### 获取执行记录详情

**请求**:
```
GET /api/db/executions/{execution_id}
```

**响应**:
```json
{
  "success": true,
  "execution": {
    "id": "exec-001",
    "workflow_id": "wf-001",
    "status": "completed",
    "stages": [
      {"name": "requirement", "status": "completed", "duration_ms": 5000},
      {"name": "prd", "status": "completed", "duration_ms": 10000}
    ],
    "started_at": "2026-03-04T10:00:00Z",
    "completed_at": "2026-03-04T11:00:00Z"
  }
}
```

### 获取项目产物列表

**请求**:
```
GET /api/db/projects/{project_id}/artifacts
```

**响应**:
```json
{
  "success": true,
  "artifacts": [
    {
      "id": "art-001",
      "type": "prd",
      "status": "approved",
      "version": 3
    }
  ]
}
```

### 获取产物质量评分

**请求**:
```
GET /api/db/artifacts/{artifact_id}/quality
```

**响应**:
```json
{
  "success": true,
  "quality": {
    "overall_score": 0.85,
    "dimensions": {
      "completeness": 0.9,
      "correctness": 0.85,
      "clarity": 0.8,
      "consistency": 0.85
    },
    "issues": [
      {
        "dimension": "clarity",
        "severity": "minor",
        "message": "部分描述可以更清晰"
      }
    ]
  }
}
```

---

## 错误码

### 通用错误码

| 错误码 | 说明 |
|--------|------|
| `INVALID_REQUEST` | 请求参数无效 |
| `UNAUTHORIZED` | 未授权访问 |
| `FORBIDDEN` | 禁止访问 |
| `NOT_FOUND` | 资源不存在 |
| `INTERNAL_ERROR` | 服务器内部错误 |

### 工作流错误码

| 错误码 | 说明 |
|--------|------|
| `WORKFLOW_NOT_FOUND` | 工作流不存在 |
| `WORKFLOW_ALREADY_RUNNING` | 工作流已在运行 |
| `WORKFLOW_FAILED` | 工作流执行失败 |

### 产物错误码

| 错误码 | 说明 |
|--------|------|
| `ARTIFACT_NOT_FOUND` | 产物不存在 |
| `ARTIFACT_VERSION_NOT_FOUND` | 产物版本不存在 |
| `INVALID_ARTIFACT_TYPE` | 无效的产物类型 |
| `ARTIFACT_CREATE_FAILED` | 产物创建失败 |

### LLM 错误码

| 错误码 | 说明 |
|--------|------|
| `LLM_PROVIDER_NOT_AVAILABLE` | LLM Provider 不可用 |
| `LLM_API_ERROR` | LLM API 调用错误 |
| `LLM_RATE_LIMITED` | LLM API 限流 |
| `INVALID_API_KEY` | 无效的 API Key |

### Agent 错误码

| 错误码 | 说明 |
|--------|------|
| `AGENT_NOT_FOUND` | Agent 不存在 |
| `AGENT_EXECUTION_FAILED` | Agent 执行失败 |
| `TASK_NOT_FOUND` | 任务不存在 |

---

## WebSocket

### 连接

```
ws://localhost:8000/ws
```

### 消息格式

**客户端发送**:
```json
{
  "type": "subscribe",
  "channel": "workflow",
  "workflow_id": "wf-001"
}
```

**服务端推送**:
```json
{
  "type": "workflow_progress",
  "workflow_id": "wf-001",
  "stage": "prd",
  "status": "completed",
  "progress": 50,
  "timestamp": "2026-03-04T10:30:00Z"
}
```

### 支持的事件类型

| 事件类型 | 说明 |
|----------|------|
| `workflow_start` | 工作流启动 |
| `workflow_progress` | 工作流进度更新 |
| `workflow_complete` | 工作流完成 |
| `workflow_failed` | 工作流失败 |
| `artifact_created` | 产物创建 |
| `artifact_updated` | 产物更新 |
| `review_required` | 需要人工审核 |
| `review_completed` | 审核完成 |

### 示例 (JavaScript)

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => {
  // 订阅工作流事件
  ws.send(JSON.stringify({
    type: 'subscribe',
    channel: 'workflow',
    workflow_id: 'wf-001'
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Event:', data.type, data);
  
  if (data.type === 'workflow_complete') {
    console.log('Workflow completed!');
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};
```

---

## 附录

### 数据类型

**产物类型 (ArtifactType)**:
- `requirement` - 需求文档
- `prd` - 产品需求文档
- `design` - 技术设计
- `code` - 代码
- `test` - 测试用例
- `release` - 发布产物

**状态 (Status)**:
- `draft` - 草稿
- `pending` - 待审核
- `approved` - 已批准
- `rejected` - 已拒绝

**严重级别 (Severity)**:
- `info` - 信息
- `warning` - 警告
- `error` - 错误
- `critical` - 严重

---

*最后更新: 2026-03-04*
