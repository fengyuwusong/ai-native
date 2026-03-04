# AI Native 工作流 - Agent 设计

> 版本：v0.1
> 状态：草案

---

## 一、Agent 总览

| Agent | 类型 | 输入 | 输出 | 触发条件 |
|-------|------|------|------|----------|
| 需求整理 Agent | 生成 | 原始需求记录 | 结构化需求 | 新需求录入 |
| PRD 生成 Agent | 生成 | 结构化需求 | PRD 文档 | 需求整理完成 |
| PRD 校验 Agent | 校验 | PRD 文档 | 校验报告 | PRD 生成完成 |
| 技术设计 Agent | 生成 | PRD 文档 | 技术设计方案 | PRD 校验通过 |
| 技术设计校验 Agent | 校验 | 技术设计方案 | 校验报告 | 设计生成完成 |
| 代码生成 Agent | 生成 | 技术设计方案 | 源代码 | 设计校验通过 |
| 代码审查 Agent | 校验 | 源代码 | 审查报告 | 代码生成完成 |
| 测试用例 Agent | 生成 | PRD + 代码 | 测试用例 | 代码审查通过 |
| 测试执行 Agent | 执行 | 测试用例 + 代码 | 测试报告 | 用例生成完成 |
| 发布 Agent | 执行 | 测试报告 + 代码 | 发布结果 | 测试通过 |

---

## 二、Agent 详细设计

### 2.1 需求整理 Agent

**职责**：将零散的客户反馈整理为结构化需求

#### 输入
```json
{
  "raw_requirements": [
    {
      "source": "customer_feedback",
      "content": "用户反馈的内容...",
      "timestamp": "2026-03-03T10:00:00Z",
      "reporter": "support_agent_123"
    }
  ],
  "context": {
    "product": "Product A",
    "module": "Module X",
    "existing_requirements": ["REQ-001", "REQ-002"]
  }
}
```

#### 输出
```json
{
  "structured_requirement": {
    "title": "需求标题",
    "description": "详细描述",
    "user_story": "As a [user], I want to [action], so that [benefit]",
    "acceptance_criteria": [
      "验收标准1",
      "验收标准2"
    ],
    "dependencies": [],
    "constraints": [],
    "priority": "P1",
    "complexity": "M"
  },
  "confidence_score": 0.85,
  "questions_for_clarification": [
    "需要澄清的问题1"
  ]
}
```

#### Prompt 模板
```
你是一个资深的产品经理助手，需要将以下原始需求整理为结构化的需求文档。

## 原始需求
{raw_requirements}

## 产品上下文
{context}

## 任务
1. 分析原始需求，提取核心需求点
2. 组织成用户故事格式
3. 定义清晰的验收标准
4. 评估优先级和复杂度
5. 识别需要澄清的问题

## 输出格式
{output_format}

请开始整理：
```

#### 知识库依赖
- 历史需求库
- 产品功能文档
- 业务术语表

---

### 2.2 PRD 生成 Agent

**职责**：根据结构化需求生成完整的 PRD 文档

#### 输入
```json
{
  "requirement": {
    "title": "...",
    "description": "...",
    "user_story": "...",
    "acceptance_criteria": [...]
  },
  "project_context": {
    "product_name": "...",
    "tech_stack": [...],
    "existing_features": [...]
  }
}
```

#### 输出
```markdown
# PRD: [需求标题]

## 1. 背景与目标
...

## 2. 用户场景
...

## 3. 功能需求
### 3.1 功能点1
...

### 3.2 功能点2
...

## 4. 非功能需求
...

## 5. 交互设计
...

## 6. 数据指标
...

## 7. 技术约束
...

## 8. 时间规划
...

## 9. 风险评估
...
```

#### Prompt 模板
```
你是一个资深的产品经理，需要根据以下需求生成一份完整的 PRD 文档。

## 需求信息
{requirement}

## 项目上下文
{project_context}

## PRD 模板
{prd_template}

## 参考资料
{reference_prds}

## 要求
1. 严格遵循 PRD 模板格式
2. 所有章节都要有实质内容
3. 功能需求要具体、可执行
4. 验收标准要可测试
5. 考虑边界情况和异常处理

请生成 PRD：
```

---

### 2.3 PRD 校验 Agent

**职责**：校验 PRD 是否符合标准

#### 输入
```json
{
  "prd_document": "# PRD: ...\n...",
  "validation_rules": [
    "completeness",
    "consistency",
    "feasibility",
    "clarity"
  ]
}
```

#### 输出
```json
{
  "passed": true,
  "score": 85,
  "checks": [
    {
      "rule": "completeness",
      "passed": true,
      "score": 90,
      "details": "所有必填章节都有内容"
    },
    {
      "rule": "consistency",
      "passed": true,
      "score": 85,
      "details": "需求描述与验收标准一致"
    },
    {
      "rule": "feasibility",
      "passed": true,
      "score": 80,
      "details": "技术实现可行"
    }
  ],
  "suggestions": [
    "建议补充性能指标的具体数值",
    "建议添加异常处理场景"
  ]
}
```

#### 校验规则

| 规则 | 检查项 | 权重 |
|------|--------|------|
| 完整性 | 所有必填章节是否有内容 | 30% |
| 一致性 | 各章节描述是否矛盾 | 20% |
| 可行性 | 技术实现是否可行 | 20% |
| 清晰度 | 表述是否清晰无歧义 | 15% |
| 可测试性 | 验收标准是否可测试 | 15% |

---

### 2.4 技术设计 Agent

**职责**：根据 PRD 生成技术设计方案

#### 输入
```json
{
  "prd_document": "...",
  "tech_context": {
    "current_architecture": "...",
    "tech_stack": ["Go", "PostgreSQL", "Redis", "Kubernetes"],
    "constraints": ["不能使用外部服务", "延迟 < 100ms"]
  }
}
```

#### 输出
```markdown
# 技术设计方案: [需求标题]

## 1. 概述
...

## 2. 架构设计
### 2.1 系统架构图
```
[架构图]
```

### 2.2 组件说明
...

## 3. 模块划分
...

## 4. 数据流
...

## 5. 接口设计
### 5.1 API 列表
| API | Method | 描述 |
|-----|--------|------|
| /api/v1/xxx | POST | ... |

## 6. 数据库设计
### 6.1 表结构
...

## 7. 安全设计
...

## 8. 性能设计
...

## 9. 部署方案
...

## 10. 测试策略
...
```

---

### 2.5 代码生成 Agent

**职责**：根据技术设计生成代码

#### 输入
```json
{
  "technical_design": "...",
  "project_context": {
    "language": "Go",
    "framework": "Gin",
    "existing_code_structure": "...",
    "coding_standards": "..."
  },
  "scope": {
    "modules": ["api", "service", "repository"],
    "generate_tests": true
  }
}
```

#### 输出
```json
{
  "files": [
    {
      "path": "internal/api/handler.go",
      "content": "package api\n\n...",
      "description": "API 处理器"
    },
    {
      "path": "internal/service/user_service.go",
      "content": "package service\n\n...",
      "description": "用户服务"
    }
  ],
  "dependencies": [
    "github.com/gin-gonic/gin@v1.9.0"
  ],
  "instructions": "需要执行的后续步骤..."
}
```

#### 代码生成策略
1. **模板驱动**：基于项目代码模板生成
2. **上下文感知**：参考现有代码风格
3. **增量生成**：支持在现有代码基础上扩展
4. **测试先行**：可选先生成测试再生成实现

---

### 2.6 代码审查 Agent

**职责**：自动审查代码质量

#### 输入
```json
{
  "code_changes": [
    {
      "file": "internal/service/user_service.go",
      "diff": "..."
    }
  ],
  "review_rules": [
    "coding_style",
    "security",
    "performance",
    "best_practices"
  ]
}
```

#### 输出
```json
{
  "approved": false,
  "score": 75,
  "issues": [
    {
      "severity": "critical",
      "file": "internal/service/user_service.go",
      "line": 42,
      "message": "SQL 注入风险：直接拼接用户输入",
      "suggestion": "使用参数化查询"
    },
    {
      "severity": "warning",
      "file": "internal/api/handler.go",
      "line": 15,
      "message": "缺少错误处理",
      "suggestion": "添加错误处理逻辑"
    }
  ],
  "suggestions": [
    "建议添加单元测试覆盖新增逻辑"
  ]
}
```

#### 审查维度

| 维度 | 检查项 | 严重等级 |
|------|--------|----------|
| 安全 | SQL 注入、XSS、敏感信息泄露 | Critical |
| 性能 | N+1 查询、内存泄漏、循环优化 | Warning |
| 规范 | 命名规范、注释、代码结构 | Info |
| 最佳实践 | 设计模式、错误处理、日志 | Warning |

---

### 2.7 测试用例 Agent

**职责**：生成测试用例

#### 输入
```json
{
  "prd_document": "...",
  "code_files": [...],
  "test_scope": {
    "types": ["unit", "integration", "e2e"],
    "coverage_target": 80
  }
}
```

#### 输出
```json
{
  "test_cases": [
    {
      "id": "TC-001",
      "type": "unit",
      "description": "测试用户创建功能",
      "preconditions": ["数据库已初始化"],
      "steps": [
        "调用 CreateUser 接口",
        "验证返回结果",
        "验证数据库记录"
      ],
      "expected_result": "用户创建成功，返回用户ID",
      "test_code": "func TestCreateUser(t *T) {...}"
    }
  ],
  "coverage_estimate": 82
}
```

---

### 2.8 测试执行 Agent

**职责**：执行测试并生成报告

#### 输入
```json
{
  "test_cases": [...],
  "code_repository": "...",
  "environment": "staging"
}
```

#### 输出
```json
{
  "summary": {
    "total": 50,
    "passed": 48,
    "failed": 2,
    "skipped": 0,
    "coverage": 82.5
  },
  "failures": [
    {
      "test_id": "TC-015",
      "error": "Expected status 200, got 500",
      "stack_trace": "...",
      "analysis": "可能原因：数据库连接超时"
    }
  ],
  "recommendation": "建议修复 TC-015 和 TC-023 后重新测试"
}
```

---

### 2.9 发布 Agent

**职责**：执行发布流程

#### 输入
```json
{
  "version": "v1.2.0",
  "test_report": {...},
  "release_notes_template": "...",
  "deployment_config": {
    "environment": "production",
    "strategy": "blue-green",
    "rollback_enabled": true
  }
}
```

#### 输出
```json
{
  "status": "success",
  "version": "v1.2.0",
  "deployment_url": "https://app.example.com",
  "release_notes": "...",
  "metrics": {
    "deployment_time": "2026-03-03T12:00:00Z",
    "duration_seconds": 180,
    "instances_updated": 5
  }
}
```

---

## 三、Agent 协作模式

### 3.1 顺序执行模式

```
需求 → 需求整理 → PRD生成 → PRD校验 → 技术设计 → 设计校验 → 代码生成 → 代码审查 → 测试 → 发布
         ↓           ↓          ↓          ↓          ↓          ↓          ↓        ↓
      [人工审核]  [人工审核] [失败回退]  [人工审核] [失败回退]  [人工审核] [失败回退] [失败回退]
```

### 3.2 并行执行模式

```
                    ┌─────────────────┐
                    │   PRD 校验通过   │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        API 设计生成   数据库设计生成   架构设计生成
              │              │              │
              └──────────────┼──────────────┘
                             ▼
                       设计合并校验
```

### 3.3 迭代优化模式

```
┌─────────────────────────────────────────────────┐
│                                                 │
│   生成 → 校验 → [不通过] → 重新生成 (with feedback)│
│                 ↓                               │
│              [通过] → 下一阶段                    │
│                                                 │
└─────────────────────────────────────────────────┘
```

---

## 四、Agent 评分机制

### 4.1 评分维度

| 维度 | 权重 | 说明 |
|------|------|------|
| 准确性 | 40% | 产物内容是否正确 |
| 完整性 | 25% | 是否包含所有必要内容 |
| 规范性 | 20% | 是否符合格式规范 |
| 效率 | 15% | 生成时间和资源消耗 |

### 4.2 评分反馈闭环

```
Agent 生成产物
    │
    ▼
人工评分 (1-5分)
    │
    ▼
评分数据收集
    │
    ▼
Prompt 优化建议
    │
    ▼
Prompt 迭代更新
    │
    ▼
Agent 能力提升
```

---

## 五、Agent 容错机制

### 5.1 重试策略

```python
class RetryStrategy:
    max_retries: int = 3
    backoff_base: float = 2.0  # 指数退避基数
    
    async def execute_with_retry(self, agent, context):
        for attempt in range(self.max_retries):
            try:
                result = await agent.execute(context)
                if result.success:
                    return result
                # 失败但无异常，增加反馈后重试
                context["previous_failure"] = result.feedback
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.backoff_base ** attempt)
```

### 5.2 降级策略

```python
class FallbackStrategy:
    async def execute(self, agent, context):
        try:
            # 尝试使用 AI Agent
            return await agent.execute(context)
        except AgentFailureError:
            # 降级到规则引擎
            return await self.rule_engine.execute(context)
        except Exception:
            # 最终降级到人工
            return await self.request_human_intervention(context)
```

---

## 六、待完成工作

- [ ] 为每个 Agent 编写详细 Prompt 模板
- [ ] 建立 Agent 测试用例库
- [ ] 实现评分反馈收集系统
- [ ] 优化 Agent 协作编排
- [ ] 添加 Agent 监控和日志
