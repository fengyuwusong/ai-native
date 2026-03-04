# AI Native 工作流 - 技术架构设计

> 版本：v0.1
> 状态：草案

---

## 一、系统架构概览

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI Native 研发平台                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │   Web UI    │    │  Slack/IM   │    │  API 接口   │    │  Webhook    │  │
│  │   前端界面   │    │   通知      │    │   外部调用   │    │   事件触发   │  │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘  │
│         │                  │                  │                  │          │
│         └──────────────────┴──────────────────┴──────────────────┘          │
│                                      │                                      │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                           API Gateway                                  │  │
│  │                    (认证/限流/路由/日志)                                 │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                      │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        Workflow Orchestrator                           │  │
│  │                       (工作流编排引擎)                                   │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐      │  │
│  │  │ 状态机  │  │ 调度器  │  │ 消息队列 │  │ 事件总线 │  │ 重试器  │      │  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                      │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                           Agent Layer                                  │  │
│  │                           (Agent 层)                                   │  │
│  │                                                                        │  │
│  │  ┌────────────────────┐    ┌────────────────────┐                     │  │
│  │  │  Generation Agents │    │  Validation Agents │                     │  │
│  │  │    (生成类 Agent)   │    │    (校验类 Agent)   │                     │  │
│  │  ├────────────────────┤    ├────────────────────┤                     │  │
│  │  │ • 需求整理 Agent   │    │ • PRD 校验 Agent   │                     │  │
│  │  │ • PRD 生成 Agent   │    │ • 技术设计校验     │                     │  │
│  │  │ • 技术设计 Agent   │    │ • 代码审查 Agent   │                     │  │
│  │  │ • 代码生成 Agent   │    │ • 测试校验 Agent   │                     │  │
│  │  │ • 测试用例 Agent   │    │ • 发布检查 Agent   │                     │  │
│  │  │ • 发布 Agent      │    │                    │                     │  │
│  │  └────────────────────┘    └────────────────────┘                     │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                      │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                         Core Services                                  │  │
│  │                         (核心服务层)                                    │  │
│  │                                                                        │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐      │  │
│  │  │ LLM     │  │ Prompt  │  │ Vector  │  │ Storage │  │ Rating  │      │  │
│  │  │ Service │  │ Manager │  │ Store   │  │ Service │  │ Service │      │  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                      │                                      │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                          Data Layer                                    │  │
│  │                          (数据层)                                      │  │
│  │                                                                        │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐      │  │
│  │  │ 用户库  │  │ 产物库  │  │ 知识库  │  │ 日志库  │  │ 缓存    │      │  │
│  │  │ PostgreSQL│  │ PostgreSQL│ │ 向量DB │  │ 日志DB │  │ Redis  │      │  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      External Integrations                             │  │
│  │                        (外部集成)                                      │  │
│  │                                                                        │  │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐      │  │
│  │  │ GitHub  │  │ Jira    │  │ Notion  │  │ Slack   │  │ CI/CD   │      │  │
│  │  │ GitLab  │  │ Linear  │  │ Confluence│ │ 企业微信 │  │ Jenkins │      │  │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 二、核心组件设计

### 2.1 工作流编排引擎 (Workflow Orchestrator)

**职责**：协调各个 Agent 的执行顺序，管理状态流转

```python
# 工作流状态定义
class WorkflowState:
    REQUIREMENT_COLLECTED = "requirement_collected"
    REQUIREMENT_PROCESSED = "requirement_processed"
    PRD_GENERATED = "prd_generated"
    PRD_VALIDATED = "prd_validated"
    DESIGN_GENERATED = "design_generated"
    DESIGN_VALIDATED = "design_validated"
    CODE_GENERATED = "code_generated"
    CODE_REVIEWED = "code_reviewed"
    TEST_GENERATED = "test_generated"
    TEST_EXECUTED = "test_executed"
    RELEASED = "released"

# 工作流定义
WORKFLOW = {
    WorkflowState.REQUIREMENT_COLLECTED: {
        "agent": "RequirementProcessAgent",
        "next": WorkflowState.REQUIREMENT_PROCESSED,
        "on_failure": "notify_human"
    },
    WorkflowState.REQUIREMENT_PROCESSED: {
        "agent": "PRDGenerationAgent",
        "next": WorkflowState.PRD_GENERATED,
    },
    WorkflowState.PRD_GENERATED: {
        "agent": "PRDValidationAgent",
        "on_pass": WorkflowState.PRD_VALIDATED,
        "on_fail": WorkflowState.REQUIREMENT_PROCESSED,  # 回退重试
    },
    # ... 更多状态
}
```

### 2.2 Agent 基类设计

```python
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from dataclasses import dataclass

@dataclass
class AgentResult:
    success: bool
    output: Any
    score: Optional[float] = None  # 质量评分
    feedback: Optional[str] = None  # 改进建议
    metadata: Optional[Dict] = None

class BaseAgent(ABC):
    """Agent 基类"""
    
    def __init__(self, llm_service, knowledge_base, config):
        self.llm = llm_service
        self.kb = knowledge_base
        self.config = config
    
    @abstractmethod
    async def execute(self, context: Dict) -> AgentResult:
        """执行 Agent 任务"""
        pass
    
    @abstractmethod
    def get_prompt_template(self) -> str:
        """获取 Prompt 模板"""
        pass
    
    async def retrieve_context(self, query: str) -> str:
        """从知识库检索上下文"""
        return await self.kb.search(query)
    
    async def call_llm(self, prompt: str) -> str:
        """调用 LLM"""
        return await self.llm.generate(prompt)

class GenerationAgent(BaseAgent):
    """生成类 Agent 基类"""
    
    async def execute(self, context: Dict) -> AgentResult:
        # 1. 检索相关上下文
        relevant_context = await self.retrieve_context(context.get("input", ""))
        
        # 2. 构建 Prompt
        prompt = self.build_prompt(context, relevant_context)
        
        # 3. 调用 LLM 生成
        output = await self.call_llm(prompt)
        
        # 4. 后处理
        processed_output = self.post_process(output)
        
        return AgentResult(
            success=True,
            output=processed_output
        )
    
    @abstractmethod
    def build_prompt(self, context: Dict, retrieved_context: str) -> str:
        pass
    
    @abstractmethod
    def post_process(self, raw_output: str) -> Any:
        pass

class ValidationAgent(BaseAgent):
    """校验类 Agent 基类"""
    
    async def execute(self, context: Dict) -> AgentResult:
        # 1. 获取待校验的产物
        artifact = context.get("artifact")
        
        # 2. 获取校验规则
        rules = self.get_validation_rules()
        
        # 3. 执行校验
        validation_result = await self.validate(artifact, rules)
        
        # 4. 生成评分和反馈
        score = self.calculate_score(validation_result)
        feedback = self.generate_feedback(validation_result)
        
        return AgentResult(
            success=validation_result.passed,
            output=validation_result,
            score=score,
            feedback=feedback
        )
    
    @abstractmethod
    def get_validation_rules(self) -> List[ValidationRule]:
        pass
    
    @abstractmethod
    async def validate(self, artifact: Any, rules: List) -> ValidationResult:
        pass
```

### 2.3 具体 Agent 实现

#### PRD 生成 Agent

```python
class PRDGenerationAgent(GenerationAgent):
    """PRD 生成 Agent"""
    
    def get_prompt_template(self) -> str:
        return """
你是一个资深的产品经理，需要根据以下需求信息生成一份标准化的 PRD 文档。

## 输入需求
{requirement}

## 参考上下文
{context}

## PRD 模板
{template}

## 要求
1. 严格遵循 PRD 模板格式
2. 确保所有必填字段都有内容
3. 使用清晰、专业的语言
4. 包含完整的验收标准

请生成 PRD 文档：
"""

    def build_prompt(self, context: Dict, retrieved_context: str) -> str:
        template = self.load_prd_template()
        return self.get_prompt_template().format(
            requirement=context.get("requirement"),
            context=retrieved_context,
            template=template
        )
    
    def post_process(self, raw_output: str) -> PRDDocument:
        # 解析 LLM 输出为结构化 PRD
        return PRDDocument.from_markdown(raw_output)
```

#### PRD 校验 Agent

```python
class PRDValidationAgent(ValidationAgent):
    """PRD 校验 Agent"""
    
    def get_validation_rules(self) -> List[ValidationRule]:
        return [
            FormatValidationRule(),      # 格式校验
            CompletenessRule(),          # 完整性校验
            ConsistencyRule(),           # 一致性校验
            AcceptanceCriteriaRule(),    # 验收标准校验
            TechnicalFeasibilityRule(),  # 技术可行性校验
        ]
    
    async def validate(self, prd: PRDDocument, rules: List) -> ValidationResult:
        results = []
        for rule in rules:
            result = await rule.check(prd)
            results.append(result)
        
        return ValidationResult(
            passed=all(r.passed for r in results),
            details=results
        )
```

---

## 三、数据模型

### 3.1 核心实体

```python
from datetime import datetime
from typing import List, Optional
from enum import Enum

class ArtifactType(Enum):
    REQUIREMENT = "requirement"
    PRD = "prd"
    TECHNICAL_DESIGN = "technical_design"
    CODE = "code"
    TEST_CASE = "test_case"
    TEST_REPORT = "test_report"

class Artifact:
    """产物实体"""
    id: str
    type: ArtifactType
    content: str  # Markdown 格式
    version: int
    created_at: datetime
    created_by: str  # agent_id or user_id
    score: Optional[float]
    feedback: List[str]
    metadata: dict

class WorkflowInstance:
    """工作流实例"""
    id: str
    project_id: str
    current_state: str
    artifacts: List[Artifact]
    history: List[StateTransition]
    created_at: datetime
    updated_at: datetime

class StateTransition:
    """状态转换记录"""
    from_state: str
    to_state: str
    agent: str
    artifact_id: str
    timestamp: datetime
    score: Optional[float]
    human_approved: bool
```

### 3.2 知识库结构

```python
class KnowledgeEntry:
    """知识库条目"""
    id: str
    type: str  # "prd", "design", "code", "guideline"
    title: str
    content: str
    embedding: List[float]
    metadata: dict
    created_at: datetime
```

---

## 四、技术选型建议

### 4.1 核心技术栈

| 组件 | 推荐方案 | 备选方案 |
|------|----------|----------|
| LLM | Claude 3.5 / GPT-4 | DeepSeek / Qwen |
| Agent 框架 | LangChain / AutoGen | CrewAI / LlamaIndex |
| 向量数据库 | Pinecone / Weaviate | Milvus / Qdrant |
| 工作流引擎 | Temporal / n8n | Airflow / Prefect |
| 消息队列 | Redis Streams | RabbitMQ / Kafka |
| 主数据库 | PostgreSQL | MySQL |
| 缓存 | Redis | Memcached |
| 容器编排 | Kubernetes | Docker Compose |

### 4.2 外部集成

| 集成 | 用途 |
|------|------|
| GitHub/GitLab | 代码仓库、PR 管理 |
| Jira/Linear | 需求管理、任务跟踪 |
| Notion/Confluence | 文档存储、知识库 |
| Slack/企业微信 | 消息通知、人工审批 |
| Jenkins/GitHub Actions | CI/CD 集成 |

---

## 五、API 设计

### 5.1 核心 API

```yaml
# 工作流 API
POST   /api/v1/workflows                  # 创建工作流
GET    /api/v1/workflows/{id}             # 获取工作流状态
POST   /api/v1/workflows/{id}/approve     # 人工审批
POST   /api/v1/workflows/{id}/reject      # 人工拒绝

# 产物 API
GET    /api/v1/artifacts/{id}             # 获取产物
POST   /api/v1/artifacts/{id}/feedback    # 提交反馈
GET    /api/v1/artifacts/{id}/versions    # 获取版本历史

# Agent API (内部)
POST   /api/internal/agents/{type}/execute  # 执行 Agent
GET    /api/internal/agents/{type}/status   # 获取状态

# 知识库 API
POST   /api/v1/knowledge/search           # 搜索知识库
POST   /api/v1/knowledge/index            # 索引新知识
```

---

## 六、部署架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         Kubernetes Cluster                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Ingress   │  │    CDN      │  │  Load Balancer│             │
│  └──────┬──────┘  └─────────────┘  └──────┬──────┘             │
│         │                                   │                    │
│  ┌──────┴───────────────────────────────────┴──────┐            │
│  │                  API Gateway                     │            │
│  └──────────────────────┬──────────────────────────┘            │
│                         │                                        │
│  ┌──────────────────────┼──────────────────────────┐            │
│  │                      │                          │            │
│  │  ┌─────────────┐  ┌──┴───┐  ┌─────────────┐    │            │
│  │  │  Workflow   │  │ Agent │  │  Storage    │    │            │
│  │  │  Service    │  │ Pool  │  │  Service    │    │            │
│  │  │  (3 replicas)│  │(auto) │  │  (3 replicas)│   │            │
│  │  └─────────────┘  └───────┘  └─────────────┘    │            │
│  │                                                   │            │
│  └───────────────────────────────────────────────────┘            │
│                         │                                        │
│  ┌──────────────────────┼──────────────────────────┐            │
│  │                      │                          │            │
│  │  ┌─────────────┐  ┌──┴───┐  ┌─────────────┐    │            │
│  │  │ PostgreSQL  │  │ Redis │  │  Vector DB  │    │            │
│  │  │  (Primary + │  │Cluster│  │   Cluster   │    │            │
│  │  │  Replicas)  │  │       │  │             │    │            │
│  │  └─────────────┘  └───────┘  └─────────────┘    │            │
│  │                                                   │            │
│  └───────────────────────────────────────────────────┘            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 七、监控与告警

### 7.1 关键指标

```yaml
# Agent 指标
agent.execution.duration: histogram
agent.execution.success_rate: gauge
agent.output.quality_score: gauge
agent.llm.token_usage: counter

# 工作流指标
workflow.duration: histogram
workflow.state_transitions: counter
workflow.human_intervention_rate: gauge

# 系统指标
api.latency: histogram
api.error_rate: gauge
llm.api.latency: histogram
vector_db.query.latency: histogram
```

### 7.2 告警规则

```yaml
alerts:
  - name: agent_failure_rate_high
    condition: agent.execution.success_rate < 0.8
    severity: warning
    
  - name: workflow_stuck
    condition: workflow.duration > 4h
    severity: critical
    
  - name: llm_api_slow
    condition: llm.api.latency_p99 > 30s
    severity: warning
```

---

## 八、安全考虑

1. **认证与授权**
   - 所有 API 需要 JWT 认证
   - 基于角色的访问控制 (RBAC)
   
2. **数据安全**
   - 敏感信息加密存储
   - 传输层 TLS 加密
   
3. **AI 安全**
   - Prompt 注入防护
   - 输出内容过滤
   - 敏感数据脱敏

4. **审计日志**
   - 所有操作记录审计日志
   - 保留 90 天
