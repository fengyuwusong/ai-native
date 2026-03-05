"""
AI Native 工作流 - 可视化 Agent 系统
后端服务
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
import os
from pathlib import Path
import sys
import time
import shutil
import psutil

# 加载环境变量
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(env_path)
except ImportError:
    pass  # dotenv 未安装时跳过

# 应用启动时间（用于计算运行时长）
APP_START_TIME = time.time()
APP_VERSION = "1.0.0"

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# 导入错误处理模块
sys.path.insert(0, str(Path(__file__).parent.parent / "mvp-impl"))
try:
    from error_handler import (
        with_retry_async, ErrorClassifier, ErrorMonitor, WorkflowError,
        ErrorCategory, ErrorSeverity, error_monitor, RETRY_POLICIES
    )
    ERROR_HANDLER_AVAILABLE = True
except ImportError:
    ERROR_HANDLER_AVAILABLE = False
    print("⚠️ error_handler 模块未找到，使用基础错误处理")

# 导入 workflow 执行函数
try:
    from workflow import run_workflow_with_agents
    WORKFLOW_AVAILABLE = True
except ImportError:
    WORKFLOW_AVAILABLE = False
    print("⚠️ workflow 模块未找到")

# 导入产物管理器
try:
    from artifact_manager import (
        ArtifactManager, ArtifactType, ArtifactStatus, artifact_manager
    )
    ARTIFACT_MANAGER_AVAILABLE = True
except ImportError:
    ARTIFACT_MANAGER_AVAILABLE = False
    artifact_manager = None
    print("⚠️ artifact_manager 模块未找到")

# 导入数据库管理器
try:
    from database import DatabaseManager, db_manager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    db_manager = None
    print("⚠️ database 模块未找到")

# LLM Provider 配置
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")  # openai / anthropic / mock

# ============================================================
# 产物标准定义
# ============================================================

class Stage(Enum):
    REQUIREMENT = "requirement"
    PRD = "prd"
    DESIGN = "design"
    CODE = "code"
    TEST = "test"
    RELEASE = "release"

@dataclass
class ArtifactStandard:
    """产物标准定义"""
    name: str
    stage: Stage
    required_fields: List[str]
    format_template: str
    quality_checklist: List[str]

# 各阶段产物标准
ARTIFACT_STANDARDS = {
    Stage.REQUIREMENT: ArtifactStandard(
        name="结构化需求",
        stage=Stage.REQUIREMENT,
        required_fields=[
            "title",
            "description",
            "user_story",
            "acceptance_criteria",
            "priority"
        ],
        format_template="""# 需求: {title}

## 描述
{description}

## 用户故事
{user_story}

## 验收标准
{acceptance_criteria}

## 优先级
{priority}
""",
        quality_checklist=[
            "需求标题是否清晰",
            "描述是否完整",
            "用户故事是否符合格式",
            "验收标准是否可测试",
            "优先级是否合理"
        ]
    ),
    Stage.PRD: ArtifactStandard(
        name="产品需求文档(PRD)",
        stage=Stage.PRD,
        required_fields=[
            "background",
            "user_scenarios",
            "functional_requirements",
            "non_functional_requirements",
            "acceptance_criteria"
        ],
        format_template="""# PRD: {title}

## 1. 背景与目标
{background}

## 2. 用户场景
{user_scenarios}

## 3. 功能需求
{functional_requirements}

## 4. 非功能需求
{non_functional_requirements}

## 5. 验收标准
{acceptance_criteria}
""",
        quality_checklist=[
            "背景与目标是否清晰",
            "用户场景是否完整",
            "功能需求是否具体",
            "非功能需求是否合理",
            "验收标准是否可测试"
        ]
    ),
    Stage.DESIGN: ArtifactStandard(
        name="技术设计方案",
        stage=Stage.DESIGN,
        required_fields=[
            "overview",
            "architecture",
            "modules",
            "api_design",
            "data_design"
        ],
        format_template="""# 技术设计: {title}

## 1. 概述
{overview}

## 2. 架构设计
{architecture}

## 3. 模块划分
{modules}

## 4. API 设计
{api_design}

## 5. 数据设计
{data_design}
""",
        quality_checklist=[
            "设计概述是否清晰",
            "架构是否合理",
            "模块划分是否清晰",
            "API 设计是否完整",
            "数据设计是否合理"
        ]
    ),
    Stage.CODE: ArtifactStandard(
        name="源代码",
        stage=Stage.CODE,
        required_fields=[
            "files",
            "dependencies",
            "instructions"
        ],
        format_template="",
        quality_checklist=[
            "代码是否符合规范",
            "是否有必要的注释",
            "是否处理了边界情况",
            "是否有安全风险"
        ]
    ),
    Stage.TEST: ArtifactStandard(
        name="测试报告",
        stage=Stage.TEST,
        required_fields=[
            "test_cases",
            "results",
            "coverage"
        ],
        format_template="",
        quality_checklist=[
            "测试用例是否覆盖主要功能",
            "边界条件是否测试",
            "覆盖率是否达标"
        ]
    ),
    Stage.RELEASE: ArtifactStandard(
        name="发布说明",
        stage=Stage.RELEASE,
        required_fields=[
            "version",
            "changes",
            "deployment_info"
        ],
        format_template="",
        quality_checklist=[
            "版本号是否正确",
            "变更说明是否完整",
            "部署信息是否清晰"
        ]
    )
}

# ============================================================
# Agent 状态定义
# ============================================================

class AgentStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"

@dataclass
class AgentState:
    """Agent 状态"""
    name: str
    stage: Stage
    status: AgentStatus = AgentStatus.PENDING
    progress: int = 0
    message: str = ""
    output: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None

@dataclass
class WorkflowState:
    """工作流状态"""
    workflow_id: str
    input: str
    current_stage: Optional[Stage] = None
    agents: Dict[str, AgentState] = field(default_factory=dict)
    artifacts: Dict[Stage, dict] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    status: str = "pending"

# ============================================================
# LLM 调用（Mock 实现）
# ============================================================

MOCK_RESPONSES = {
    Stage.REQUIREMENT: {
        "title": "网页计算器",
        "description": "实现一个简洁易用的网页计算器，支持基本的数学运算",
        "user_story": "As a 用户, I want to 使用计算器进行数学运算, so that 我可以快速得到计算结果",
        "acceptance_criteria": [
            "支持加法运算",
            "支持减法运算",
            "支持乘法运算",
            "支持除法运算",
            "支持清除功能",
            "界面简洁美观"
        ],
        "priority": "P1"
    },
    Stage.PRD: {
        "title": "网页计算器 PRD",
        "background": "为用户提供一个简洁易用的在线计算工具，支持基本数学运算。",
        "user_scenarios": "用户打开网页，看到计算器界面，输入数字和运算符，得到计算结果。",
        "functional_requirements": "1. 支持加减乘除四则运算\n2. 支持小数点输入\n3. 支持清除功能\n4. 显示当前输入和计算结果",
        "non_functional_requirements": "1. 响应式设计，支持移动端\n2. 页面加载时间 < 1秒\n3. 兼容主流浏览器",
        "acceptance_criteria": "1. 所有运算功能正常\n2. 界面显示正确\n3. 响应速度符合要求"
    },
    Stage.DESIGN: {
        "title": "网页计算器技术设计",
        "overview": "采用纯前端技术实现，单 HTML 文件包含所有代码。",
        "architecture": "单页面应用，结构：\n- HTML: 页面结构\n- CSS: 样式设计\n- JavaScript: 计算逻辑",
        "modules": "1. Calculator 类 - 核心计算逻辑\n2. UI 模块 - 界面渲染\n3. Event 模块 - 事件处理",
        "api_design": "无后端 API，纯前端实现",
        "data_design": "使用 JavaScript 变量存储状态，无需数据库"
    },
    Stage.CODE: {
        "files": [
            {
                "path": "calculator.html",
                "content": """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>计算器</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            display: flex; justify-content: center; align-items: center;
            min-height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        .calculator {
            background: #1c1c1e; border-radius: 30px; padding: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.5); width: 320px;
        }
        .display {
            background: #000; color: #fff; font-size: 3rem;
            padding: 20px; border-radius: 15px; text-align: right;
            margin-bottom: 15px; min-height: 80px; font-weight: 300;
        }
        .buttons { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
        button {
            padding: 20px; font-size: 1.5rem; border: none; border-radius: 50%;
            cursor: pointer; transition: all 0.2s; font-weight: 500;
        }
        button:active { transform: scale(0.95); }
        .num { background: #333; color: #fff; }
        .num:hover { background: #444; }
        .op { background: #ff9500; color: #fff; }
        .op:hover { background: #ffaa33; }
        .func { background: #a5a5a5; color: #000; }
        .func:hover { background: #bbb; }
        .zero { grid-column: span 2; border-radius: 35px; }
    </style>
</head>
<body>
    <div class="calculator">
        <div class="display" id="display">0</div>
        <div class="buttons">
            <button class="func" onclick="clearAll()">AC</button>
            <button class="func" onclick="toggleSign()">±</button>
            <button class="func" onclick="percent()">%</button>
            <button class="op" onclick="setOp('/')">÷</button>
            <button class="num" onclick="appendNum('7')">7</button>
            <button class="num" onclick="appendNum('8')">8</button>
            <button class="num" onclick="appendNum('9')">9</button>
            <button class="op" onclick="setOp('*')">×</button>
            <button class="num" onclick="appendNum('4')">4</button>
            <button class="num" onclick="appendNum('5')">5</button>
            <button class="num" onclick="appendNum('6')">6</button>
            <button class="op" onclick="setOp('-')">−</button>
            <button class="num" onclick="appendNum('1')">1</button>
            <button class="num" onclick="appendNum('2')">2</button>
            <button class="num" onclick="appendNum('3')">3</button>
            <button class="op" onclick="setOp('+')">+</button>
            <button class="num zero" onclick="appendNum('0')">0</button>
            <button class="num" onclick="appendNum('.')">.</button>
            <button class="op" onclick="calculate()">=</button>
        </div>
    </div>
    <script>
        let current = '0';
        let previous = '';
        let operator = '';
        let shouldReset = false;
        
        function updateDisplay() {
            document.getElementById('display').textContent = current;
        }
        
        function appendNum(num) {
            if (shouldReset) { current = '0'; shouldReset = false; }
            if (num === '.' && current.includes('.')) return;
            if (current === '0' && num !== '.') current = '';
            current += num;
            updateDisplay();
        }
        
        function setOp(op) {
            if (operator && !shouldReset) calculate();
            previous = current;
            operator = op;
            shouldReset = true;
        }
        
        function calculate() {
            if (!operator || shouldReset) return;
            const prev = parseFloat(previous);
            const curr = parseFloat(current);
            let result;
            switch(operator) {
                case '+': result = prev + curr; break;
                case '-': result = prev - curr; break;
                case '*': result = prev * curr; break;
                case '/': result = prev / curr; break;
                default: return;
            }
            current = String(result);
            operator = '';
            shouldReset = true;
            updateDisplay();
        }
        
        function clearAll() {
            current = '0'; previous = ''; operator = ''; shouldReset = false;
            updateDisplay();
        }
        
        function toggleSign() {
            current = String(-parseFloat(current));
            updateDisplay();
        }
        
        function percent() {
            current = String(parseFloat(current) / 100);
            updateDisplay();
        }
    </script>
</body>
</html>"""
            }
        ],
        "dependencies": [],
        "instructions": "直接在浏览器中打开 calculator.html 即可使用"
    },
    Stage.TEST: {
        "test_cases": [
            {"name": "加法测试", "input": "1+1", "expected": "2"},
            {"name": "减法测试", "input": "5-3", "expected": "2"},
            {"name": "乘法测试", "input": "2*3", "expected": "6"},
            {"name": "除法测试", "input": "6/2", "expected": "3"}
        ],
        "results": {"passed": 4, "failed": 0, "total": 4},
        "coverage": "100%"
    },
    Stage.RELEASE: {
        "version": "v1.0.0",
        "changes": "初始版本，支持加减乘除基本运算",
        "deployment_info": "静态文件，可直接部署到任意 Web 服务器"
    }
}

async def call_llm(stage: Stage, context: dict) -> dict:
    """
    调用 LLM（带错误处理和重试）
    
    使用统一的错误处理框架，提供：
    - 细粒度错误分类
    - 指数退避重试策略
    - 优雅降级机制
    - 错误监控和日志
    """
    if ERROR_HANDLER_AVAILABLE:
        # 使用错误处理框架
        async def _call_with_error_handling():
            return await _call_llm_internal(stage, context)
        
        # 定义降级函数
        async def _fallback():
            await asyncio.sleep(1)
            return MOCK_RESPONSES.get(stage, {})
        
        # 重试回调
        async def _on_retry(error: WorkflowError, attempt: int, delay: float):
            print(f"⚠️ [{stage.value}] {error.message} (尝试 {attempt}/3)，{delay:.1f}秒后重试...")
        
        # 应用重试装饰器
        retry_func = with_retry_async(
            policy=RETRY_POLICIES["llm"],
            on_retry=_on_retry,
            fallback=_fallback
        )(_call_with_error_handling)
        
        try:
            result = await retry_func()
            return result
        except Exception as e:
            # 最终错误处理
            error = ErrorClassifier.classify(e, {
                "stage": stage.value,
                "context_preview": str(context)[:200]
            })
            error_monitor.record(error)
            print(f"❌ [{stage.value}] 最终失败: {error.message}")
            # 返回 Mock 响应
            return MOCK_RESPONSES.get(stage, {})
    else:
        # 基础错误处理（旧逻辑，保留兼容性）
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                return await _call_llm_internal(stage, context)
            except Exception as e:
                error_msg = str(e)
                print(f"⚠️ LLM 调用失败 (尝试 {attempt + 1}/{max_retries}): {error_msg}")
                
                if attempt < max_retries - 1:
                    print(f"等待 {retry_delay} 秒后重试...")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    print(f"❌ 所有重试失败，使用 Mock 响应")
                    await asyncio.sleep(1)
                    return MOCK_RESPONSES.get(stage, {})


async def _call_llm_internal(stage: Stage, context: dict) -> dict:
    """
    LLM 调用内部实现
    """
    if LLM_PROVIDER == "mock":
        # 模拟延迟
        await asyncio.sleep(2)
        return MOCK_RESPONSES.get(stage, {})
    
    from workflow import call_llm as sync_call_llm
    
    # 记录审计日志 - LLM 调用开始
    if AUDIT_AVAILABLE:
        log_agent_action(
            agent_name="llm",
            action="call",
            details={
                "stage": stage.value,
                "provider": LLM_PROVIDER,
                "prompt_preview": str(context)[:200]
            }
        )
    
    # 根据阶段构建 prompt
    if stage == Stage.REQUIREMENT:
        prompt = f"请将以下需求整理为结构化需求：\n{context.get('input', '')}"
        system_prompt = "你是一个资深的产品经理助手，需要将用户的需求整理为结构化的需求描述。输出 JSON 格式。"
    elif stage == Stage.PRD:
        prompt = f"请根据以下需求生成 PRD 文档：\n{json.dumps(context, ensure_ascii=False)}"
        system_prompt = "你是一个资深的产品经理，需要根据需求生成标准的 PRD 文档。使用 Markdown 格式。"
    elif stage == Stage.DESIGN:
        prompt = f"请根据以下 PRD 生成技术设计方案：\n{json.dumps(context, ensure_ascii=False)}"
        system_prompt = "你是一个资深的技术架构师，需要根据 PRD 生成技术设计方案。使用 Markdown 格式。"
    elif stage == Stage.CODE:
        prompt = f"请根据以下设计生成代码实现：\n{json.dumps(context, ensure_ascii=False)[:3000]}"
        system_prompt = "你是一个资深的全栈开发工程师，需要根据技术设计生成代码。输出 JSON 格式，包含 files 和 instructions 字段。"
    elif stage == Stage.TEST:
        prompt = f"请为以下代码生成测试用例：\n{json.dumps(context.get('files', []), ensure_ascii=False)[:2000]}"
        system_prompt = "你是一个测试工程师，需要生成测试用例。输出 JSON 格式。"
    else:
        prompt = f"请为以下内容生成发布说明：\n{json.dumps(context, ensure_ascii=False)}"
        system_prompt = "你是一个发布工程师，需要生成发布说明。输出 JSON 格式。"
    
    # 调用同步 LLM（在事件循环中执行）
    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(None, lambda: sync_call_llm(prompt, system_prompt))
    
    # 尝试解析 JSON
    try:
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()
        result = json.loads(json_str)
    except:
        # 如果不是 JSON，返回文本包装
        result = {"content": response}
    
    return result

# ============================================================
# 工作流引擎
# ============================================================

class WorkflowEngine:
    def __init__(self):
        self.workflows: Dict[str, WorkflowState] = {}
        self.connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.connections:
            self.connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.connections:
            try:
                await connection.send_json(message)
            except:
                pass
    
    async def run_workflow(self, workflow_id: str, user_input: str, project_type: str = "calculator"):
        """执行完整工作流 - 使用实际的 workflow.py"""
        # 记录审计日志 - 工作流开始
        if AUDIT_AVAILABLE:
            log_agent_action(
                agent_name="workflow",
                action="start",
                details={
                    "workflow_id": workflow_id,
                    "user_input": user_input[:500],
                    "project_type": project_type
                }
            )
        
        workflow = WorkflowState(
            workflow_id=workflow_id,
            input=user_input,
            status="running"
        )
        self.workflows[workflow_id] = workflow
        
        # 初始化所有 Agent 状态
        stages = [
            ("需求整理", Stage.REQUIREMENT),
            ("PRD 生成", Stage.PRD),
            ("技术设计", Stage.DESIGN),
            ("代码生成", Stage.CODE),
            ("测试验证", Stage.TEST),
            ("发布", Stage.RELEASE)
        ]
        
        for name, stage in stages:
            workflow.agents[stage.value] = AgentState(
                name=name,
                stage=stage
            )
        
        # 广播初始化状态
        await self.broadcast({
            "type": "workflow_started",
            "workflow": asdict(workflow)
        })
        
        try:
            if not WORKFLOW_AVAILABLE:
                # Workflow 模块不可用，使用旧的 mock 逻辑
                print("⚠️ workflow 模块不可用，使用 mock 模式")
                context = {"input": user_input}
                
                for name, stage in stages:
                    workflow.current_stage = stage
                    agent = workflow.agents[stage.value]
                    agent.status = AgentStatus.RUNNING
                    agent.started_at = datetime.now().isoformat()
                    agent.message = f"正在执行..."
                    
                    await self.broadcast({
                        "type": "agent_started",
                        "stage": stage.value,
                        "agent": asdict(agent)
                    })
                    
                    try:
                        # 模拟更详细的 agent 执行过程
                        steps = [
                            {"progress": 25, "message": f"正在分析{name}需求...", "output": "提取关键信息..."},
                            {"progress": 50, "message": f"正在生成{name}...", "output": "调用 LLM 生成内容..."},
                            {"progress": 75, "message": f"正在验证{name}...", "output": "检查产物完整性..."},
                            {"progress": 100, "message": f"{name}生成完成", "output": ""}
                        ]
                        
                        for step in steps:
                            agent.progress = step["progress"]
                            agent.message = step["message"]
                            agent.output = step["output"]
                            
                            await self.broadcast({
                                "type": "agent_progress",
                                "stage": stage.value,
                                "progress": step["progress"],
                                "message": step["message"],
                                "output": step["output"],
                                "agent": asdict(agent)
                            })
                            await asyncio.sleep(0.5)  # 增加延迟，让前端有时间显示
                        
                        result = await call_llm(stage, context)
                        
                        workflow.artifacts[stage] = result
                        context.update(result)
                        
                        agent.status = AgentStatus.SUCCESS
                        agent.finished_at = datetime.now().isoformat()
                        agent.message = "完成"
                        agent.output = json.dumps(result, ensure_ascii=False, indent=2)[:500]
                        
                    except Exception as e:
                        agent.status = AgentStatus.FAILED
                        agent.message = str(e)
                    
                    await self.broadcast({
                        "type": "agent_finished",
                        "stage": stage.value,
                        "agent": asdict(agent),
                        "artifact": workflow.artifacts.get(stage)
                    })
            else:
                # 使用实际的 workflow 执行
                print(f"🚀 开始执行实际 workflow (LLM_PROVIDER={LLM_PROVIDER}, project_type={project_type})")
                
                # 在线程池中执行同步的 workflow 函数
                def execute_workflow():
                    return run_workflow_with_agents(user_input, project_type)
                
                # 执行 workflow 并获取结果
                result = await asyncio.to_thread(execute_workflow)
                
                # 处理结果并更新 WebSocket 状态
                artifacts = result.get("artifacts", {})
                
                for name, stage in stages:
                    stage_key = stage.value
                    if stage_key in artifacts:
                        agent = workflow.agents[stage_key]
                        agent.status = AgentStatus.RUNNING
                        agent.started_at = datetime.now().isoformat()
                        agent.message = f"正在执行..."
                        
                        await self.broadcast({
                            "type": "agent_started",
                            "stage": stage_key,
                            "agent": asdict(agent)
                        })
                        
                        # 模拟进度（因为实际 workflow 已经完成）
                        steps = [
                            {"progress": 50, "message": f"正在执行{name}...", "output": f"Agent: {name} 正在处理..."},
                            {"progress": 100, "message": f"{name}执行完成", "output": ""}
                        ]
                        
                        for step in steps:
                            agent.progress = step["progress"]
                            agent.message = step["message"]
                            agent.output = step["output"]
                            
                            await self.broadcast({
                                "type": "agent_progress",
                                "stage": stage_key,
                                "progress": step["progress"],
                                "message": step["message"],
                                "output": step["output"],
                                "agent": asdict(agent)
                            })
                            await asyncio.sleep(0.3)
                        
                        # 保存产物
                        artifact_content = artifacts[stage_key]
                        workflow.artifacts[stage] = artifact_content
                        
                        agent.status = AgentStatus.SUCCESS
                        agent.finished_at = datetime.now().isoformat()
                        agent.message = "完成"
                        
                        if isinstance(artifact_content, dict):
                            agent.output = json.dumps(artifact_content, ensure_ascii=False, indent=2)[:500]
                        else:
                            agent.output = str(artifact_content)[:500]
                        
                        await self.broadcast({
                            "type": "agent_finished",
                            "stage": stage_key,
                            "agent": asdict(agent),
                            "artifact": artifact_content
                        })
            
            workflow.status = "completed"
            workflow.current_stage = None
            
            # 记录审计日志 - 工作流完成
            if AUDIT_AVAILABLE:
                log_agent_action(
                    agent_name="workflow",
                    action="complete",
                    details={
                        "workflow_id": workflow_id,
                        "artifacts": list(workflow.artifacts.keys())
                    }
                )
            
            # 广播工作流完成
            await self.broadcast({
                "type": "workflow_finished",
                "workflow": asdict(workflow)
            })
            
            return workflow
            
        except Exception as e:
            print(f"❌ Workflow 执行失败: {e}")
            import traceback
            traceback.print_exc()
            
            workflow.status = "failed"
            workflow.error = str(e)
            
            await self.broadcast({
                "type": "workflow_failed",
                "workflow": asdict(workflow),
                "error": str(e)
            })
            
            return workflow
# ============================================================
# FastAPI 应用
# ============================================================

app = FastAPI(title="AI Native Workflow")

engine = WorkflowEngine()

@app.get("/", response_class=HTMLResponse)
async def index():
    """主页"""
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/standards")
async def get_standards():
    """获取产物标准"""
    return {
        stage.value: {
            "name": std.name,
            "required_fields": std.required_fields,
            "quality_checklist": std.quality_checklist
        }
        for stage, std in ARTIFACT_STANDARDS.items()
    }


@app.get("/api/health")
async def health_check():
    """
    健康检查端点
    
    返回系统健康状态，包括：
    - 服务状态
    - 数据库连接状态
    - 系统资源使用情况（内存、磁盘）
    - 运行时长
    """
    try:
        # 计算运行时长
        uptime_seconds = int(time.time() - APP_START_TIME)
        
        # 检查数据库连接状态
        db_status = "not_available"
        artifacts_count = 0
        
        if DATABASE_AVAILABLE and db_manager:
            try:
                # 尝试获取数据库统计信息来验证连接
                stats = db_manager.get_statistics()
                db_status = "connected"
                # 统计产物数量
                artifacts_count = stats.get("artifacts_count", 0)
            except Exception as e:
                db_status = f"error: {str(e)}"
        
        # 检查系统资源
        memory_info = {}
        disk_info = {}
        system_status = "healthy"
        
        try:
            # 内存信息
            memory = psutil.virtual_memory()
            memory_info = {
                "total_mb": round(memory.total / (1024 * 1024), 2),
                "available_mb": round(memory.available / (1024 * 1024), 2),
                "used_percent": round(memory.percent, 2)
            }
            
            # 如果内存使用率超过 90%，标记为警告
            if memory.percent > 90:
                system_status = "warning"
        except Exception as e:
            memory_info = {"error": str(e)}
            system_status = "warning"
        
        try:
            # 磁盘信息（检查工作目录所在磁盘）
            disk_path = str(Path(__file__).parent.parent)
            disk = psutil.disk_usage(disk_path)
            disk_info = {
                "total_gb": round(disk.total / (1024 * 1024 * 1024), 2),
                "free_gb": round(disk.free / (1024 * 1024 * 1024), 2),
                "used_percent": round((disk.used / disk.total) * 100, 2)
            }
            
            # 如果磁盘使用率超过 90%，标记为警告
            if (disk.used / disk.total) > 0.9:
                system_status = "warning"
        except Exception as e:
            disk_info = {"error": str(e)}
            system_status = "warning"
        
        # 构建响应
        health_response = {
            "status": system_status,
            "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "uptime_seconds": uptime_seconds,
            "database": {
                "status": db_status,
                "artifacts_count": artifacts_count
            },
            "system": {
                "memory": memory_info,
                "disk": disk_info
            },
            "version": APP_VERSION
        }
        
        return health_response
        
    except Exception as e:
        # 错误处理 - 返回错误状态
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "uptime_seconds": int(time.time() - APP_START_TIME),
            "database": {
                "status": "unknown",
                "artifacts_count": 0
            },
            "system": {
                "error": str(e)
            },
            "version": APP_VERSION,
            "error": str(e)
        }

@app.post("/api/workflow/start")
async def start_workflow(input: dict):
    """启动工作流"""
    import uuid
    workflow_id = str(uuid.uuid4())
    user_input = input.get("requirement", "")
    project_type = input.get("project_type", "calculator")

    # 异步执行工作流
    asyncio.create_task(engine.run_workflow(workflow_id, user_input, project_type))

    return {
        "workflow_id": workflow_id,
        "status": "started",
        "project_type": project_type,
        "llm_provider": LLM_PROVIDER
    }


@app.get("/api/errors/stats")
async def get_error_stats():
    """获取错误统计（需要错误处理模块支持）"""
    if not ERROR_HANDLER_AVAILABLE:
        return {
            "available": False,
            "message": "错误处理模块未启用"
        }
    
    return {
        "available": True,
        "stats": error_monitor.get_stats()
    }


@app.post("/api/errors/clear")
async def clear_error_stats():
    """清除错误统计"""
    if ERROR_HANDLER_AVAILABLE:
        error_monitor.clear()
        return {"success": True, "message": "错误统计已清除"}
    return {"success": False, "message": "错误处理模块未启用"}


# ============================================================
# 产物版本管理 API
# ============================================================

class CreateArtifactRequest(BaseModel):
    """创建产物请求"""
    name: str
    artifact_type: str  # requirement / prd / design / code / test / release
    project_id: str
    content: str
    metadata: Optional[dict] = None
    changes: Optional[str] = "初始版本"


class AddVersionRequest(BaseModel):
    """添加版本请求"""
    artifact_id: str
    content: str
    changes: Optional[str] = ""
    is_major: Optional[bool] = False
    metadata: Optional[dict] = None


@app.get("/api/artifacts")
async def list_artifacts(project_id: Optional[str] = None):
    """列出产物"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    if project_id:
        artifacts = artifact_manager.list_project_artifacts(project_id)
    else:
        artifacts = list(artifact_manager.artifacts.values())
    
    return {
        "success": True,
        "artifacts": [a.to_dict() for a in artifacts]
    }


@app.get("/api/artifacts/{artifact_id}")
async def get_artifact(artifact_id: str):
    """获取产物详情"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    artifact = artifact_manager.get_artifact(artifact_id)
    if not artifact:
        return {"success": False, "message": "产物不存在"}
    
    return {"success": True, "artifact": artifact.to_dict()}


@app.get("/api/artifacts/{artifact_id}/content")
async def get_artifact_content(artifact_id: str, version: Optional[str] = None):
    """获取产物内容"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    content = artifact_manager.get_version_content(artifact_id, version)
    if content is None:
        return {"success": False, "message": "内容不存在"}
    
    artifact = artifact_manager.get_artifact(artifact_id)
    return {
        "success": True,
        "content": content,
        "version": version or (artifact.current_version if artifact else None)
    }


@app.get("/api/artifacts/{artifact_id}/history")
async def get_version_history(artifact_id: str):
    """获取版本历史"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    history = artifact_manager.get_version_history(artifact_id)
    return {"success": True, "history": history}


@app.post("/api/artifacts")
async def create_artifact(request: CreateArtifactRequest):
    """创建产物"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    try:
        artifact_type = ArtifactType(request.artifact_type)
    except ValueError:
        return {
            "success": False,
            "message": f"无效的产物类型: {request.artifact_type}"
        }
    
    artifact = artifact_manager.create_artifact(
        name=request.name,
        artifact_type=artifact_type,
        project_id=request.project_id,
        content=request.content,
        metadata=request.metadata,
        changes=request.changes
    )
    
    return {"success": True, "artifact": artifact.to_dict()}


@app.post("/api/artifacts/{artifact_id}/versions")
async def add_version(artifact_id: str, request: AddVersionRequest):
    """添加新版本"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    version = artifact_manager.add_version(
        artifact_id=artifact_id,
        content=request.content,
        changes=request.changes,
        is_major=request.is_major,
        metadata=request.metadata
    )
    
    if version is None:
        return {
            "success": False,
            "message": "产物不存在或内容未变化"
        }
    
    return {"success": True, "version": asdict(version)}


@app.post("/api/artifacts/{artifact_id}/status")
async def update_artifact_status(
    artifact_id: str,
    version: str,
    status: str
):
    """更新产物状态"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    try:
        artifact_status = ArtifactStatus(status)
    except ValueError:
        return {"success": False, "message": f"无效的状态: {status}"}
    
    success = artifact_manager.update_status(
        artifact_id, version, artifact_status
    )
    
    if success:
        return {"success": True, "message": "状态已更新"}
    return {"success": False, "message": "更新失败"}


@app.get("/api/artifacts/{artifact_id}/compare")
async def compare_versions(
    artifact_id: str,
    version1: str,
    version2: str
):
    """比较两个版本"""
    if not ARTIFACT_MANAGER_AVAILABLE:
        return {"success": False, "message": "产物管理模块未启用"}
    
    result = artifact_manager.compare_versions(
        artifact_id, version1, version2
    )
    
    if result is None:
        return {"success": False, "message": "版本比较失败"}
    
    return {"success": True, "comparison": result}

# ============================================================
# 数据库 API 端点
# ============================================================

@app.get("/api/db/statistics")
async def get_database_statistics(project_id: str = None):
    """获取数据库统计数据"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        stats = db_manager.get_statistics(project_id)
        return {
            "success": True,
            "statistics": stats
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/executions")
async def list_executions(project_id: str = None, limit: int = 50):
    """列出工作流执行记录"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        executions = db_manager.list_executions(project_id, limit)
        return {
            "success": True,
            "executions": executions,
            "count": len(executions)
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/executions/{execution_id}")
async def get_execution(execution_id: str):
    """获取执行记录详情"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        executions = db_manager.list_executions(limit=1000)
        execution = next((e for e in executions if e["id"] == execution_id), None)
        
        if not execution:
            return {"success": False, "message": "执行记录不存在"}
        
        return {
            "success": True,
            "execution": execution
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/projects/{project_id}/artifacts")
async def list_project_artifacts_from_db(project_id: str, artifact_type: str = None):
    """从数据库列出项目的所有产物"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        artifacts = db_manager.list_project_artifacts(project_id, artifact_type)
        return {
            "success": True,
            "artifacts": artifacts,
            "count": len(artifacts)
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/artifacts/{artifact_id}")
async def get_artifact_from_db(artifact_id: str):
    """从数据库获取产物详情"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        artifact = db_manager.get_artifact(artifact_id)
        
        if not artifact:
            return {"success": False, "message": "产物不存在"}
        
        # 获取版本历史
        history = db_manager.get_version_history(artifact_id)
        artifact["version_history"] = history
        
        return {
            "success": True,
            "artifact": artifact
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/artifacts/{artifact_id}/content")
async def get_artifact_content_from_db(artifact_id: str, version: str = None):
    """从数据库获取产物内容"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        content = db_manager.get_version_content(artifact_id, version)
        
        if content is None:
            return {"success": False, "message": "内容不存在"}
        
        return {
            "success": True,
            "content": content
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/db/artifacts/{artifact_id}/quality")
async def get_quality_score_from_db(artifact_id: str, version: str = None):
    """从数据库获取质量评分"""
    if not DATABASE_AVAILABLE:
        return {"success": False, "message": "数据库模块未启用"}
    
    try:
        score = db_manager.get_quality_score(artifact_id, version)
        
        if not score:
            return {"success": False, "message": "质量评分不存在"}
        
        return {
            "success": True,
            "quality_score": score
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

# ============================================================
# 通知系统 API
# ============================================================

# 导入通知系统
try:
    sys.path.insert(0, str(Path(__file__).parent.parent / "mvp-impl"))
    from notification import (
        NotificationManager, NotificationConfig, NotificationEvent,
        get_notification_manager
    )
    NOTIFICATION_AVAILABLE = True
except ImportError:
    NOTIFICATION_AVAILABLE = False
    print("⚠️ notification 模块未找到")

@app.get("/api/notification/status")
async def get_notification_status():
    """获取通知系统状态"""
    if not NOTIFICATION_AVAILABLE:
        return {
            "available": False,
            "message": "通知系统模块未安装"
        }
    
    try:
        manager = get_notification_manager()
        return {
            "available": True,
            "enabled": manager.config.enabled,
            "channels": [c.value for c in manager.config.channels],
            "subscribed_events": [e.value for e in manager.config.subscribed_events],
            "quality_threshold": manager.config.quality_threshold
        }
    except Exception as e:
        return {
            "available": False,
            "message": str(e)
        }

@app.get("/api/notification/config")
async def get_notification_config():
    """获取通知配置"""
    if not NOTIFICATION_AVAILABLE:
        return {"success": False, "message": "通知系统模块未安装"}
    
    try:
        manager = get_notification_manager()
        config = manager.config
        
        return {
            "success": True,
            "config": {
                "enabled": config.enabled,
                "channels": [c.value for c in config.channels],
                "telegram_configured": bool(config.telegram_bot_token and config.telegram_chat_id),
                "email_configured": bool(config.smtp_host and config.smtp_user),
                "webhook_configured": bool(config.webhook_url),
                "discord_configured": bool(config.discord_webhook_url),
                "slack_configured": bool(config.slack_webhook_url),
                "subscribed_events": [e.value for e in config.subscribed_events],
                "quality_threshold": config.quality_threshold
            }
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/notification/test")
async def test_notification():
    """测试通知发送"""
    if not NOTIFICATION_AVAILABLE:
        return {"success": False, "message": "通知系统模块未安装"}
    
    try:
        manager = get_notification_manager()
        
        # 发送测试通知
        results = manager.notify_workflow_completed(
            project_name="测试项目",
            project_type="test",
            artifacts=[{"name": "测试产物"}],
            quality_scores={"测试维度": 95.0}
        )
        
        return {
            "success": True,
            "results": results,
            "message": "测试通知已发送"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/notification/history")
async def get_notification_history(limit: int = 50):
    """获取通知历史"""
    if not NOTIFICATION_AVAILABLE:
        return {"success": False, "message": "通知系统模块未安装", "history": []}
    
    try:
        manager = get_notification_manager()
        history = manager.get_notification_history(limit)
        
        return {
            "success": True,
            "history": history,
            "count": len(history)
        }
    except Exception as e:
        return {"success": False, "message": str(e), "history": []}

@app.post("/api/notification/toggle")
async def toggle_notification(enabled: bool):
    """开关通知系统"""
    if not NOTIFICATION_AVAILABLE:
        return {"success": False, "message": "通知系统模块未安装"}
    
    try:
        manager = get_notification_manager()
        manager.config.enabled = enabled
        
        return {
            "success": True,
            "enabled": enabled,
            "message": f"通知系统已{'启用' if enabled else '禁用'}"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

# ============================================================
# 审核系统 API
# ============================================================

# 导入审核系统
try:
    sys.path.insert(0, str(Path(__file__).parent.parent / "mvp-impl"))
    from review import (
        ReviewManager, ReviewStatus, ReviewDecision,
        get_review_manager
    )
    REVIEW_AVAILABLE = True
except ImportError:
    REVIEW_AVAILABLE = False
    print("⚠️ review 模块未找到")

# 导入审计系统
try:
    from audit import (
        AuditManager, AuditActionType, AuditSeverity,
        get_audit_manager
    )
    AUDIT_AVAILABLE = True
except ImportError:
    AUDIT_AVAILABLE = False
    print("⚠️ audit 模块未找到")

@app.get("/api/review/stats")
async def get_review_stats():
    """获取审核统计"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        stats = manager.get_review_stats()
        
        return {
            "success": True,
            "stats": stats
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/api/review/pending")
async def get_pending_reviews():
    """获取待审核列表"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装", "reviews": []}
    
    try:
        manager = get_review_manager()
        reviews = manager.get_pending_reviews()
        
        return {
            "success": True,
            "reviews": [r.to_dict() for r in reviews],
            "count": len(reviews)
        }
    except Exception as e:
        return {"success": False, "message": str(e), "reviews": []}

@app.get("/api/review/list")
async def get_all_reviews(limit: int = 100, status: Optional[str] = None):
    """获取审核列表"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装", "reviews": []}
    
    try:
        manager = get_review_manager()
        
        if status:
            reviews = manager.get_reviews_by_status(ReviewStatus(status))
        else:
            reviews = manager.get_all_reviews(limit)
        
        return {
            "success": True,
            "reviews": [r.to_dict() for r in reviews],
            "count": len(reviews)
        }
    except Exception as e:
        return {"success": False, "message": str(e), "reviews": []}

@app.get("/api/review/{review_id}")
async def get_review(review_id: str):
    """获取审核详情"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        review = manager.get_review(review_id)
        
        if review:
            return {
                "success": True,
                "review": review.to_dict()
            }
        else:
            return {"success": False, "message": "审核记录不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/review/create")
async def create_review(
    artifact_id: str,
    artifact_name: str,
    artifact_type: str,
    metadata: Optional[Dict[str, Any]] = None
):
    """创建审核记录"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        review = manager.create_review(
            artifact_id=artifact_id,
            artifact_name=artifact_name,
            artifact_type=artifact_type,
            metadata=metadata
        )
        
        return {
            "success": True,
            "review": review.to_dict(),
            "message": "审核记录创建成功"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/review/{review_id}/start")
async def start_review(review_id: str, reviewer: str):
    """开始审核"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        review = manager.start_review(review_id, reviewer)
        
        if review:
            return {
                "success": True,
                "review": review.to_dict(),
                "message": "审核已开始"
            }
        else:
            return {"success": False, "message": "审核记录不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/review/{review_id}/complete")
async def complete_review(
    review_id: str,
    decision: str,
    comments: Optional[List[Dict[str, str]]] = None
):
    """完成审核"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        review = manager.complete_review(
            review_id=review_id,
            decision=ReviewDecision(decision),
            comments=comments
        )
        
        if review:
            # 如果审核通过，发送通知
            if NOTIFICATION_AVAILABLE and review.decision == ReviewDecision.APPROVE:
                try:
                    notify_manager = get_notification_manager()
                    notify_manager.notify_workflow_completed(
                        project_name=review.artifact_name,
                        project_type=review.artifact_type,
                        artifacts=[{"name": review.artifact_name}],
                        quality_scores={"审核评分": 100.0}
                    )
                except Exception as notify_error:
                    print(f"⚠️ 发送审核通知失败: {notify_error}")
            
            return {
                "success": True,
                "review": review.to_dict(),
                "message": f"审核已完成: {decision}"
            }
        else:
            return {"success": False, "message": "审核记录不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/api/review/{review_id}/comment")
async def add_review_comment(
    review_id: str,
    reviewer: str,
    content: str,
    position: Optional[Dict[str, int]] = None
):
    """添加审核评论"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        comment = manager.add_comment(
            review_id=review_id,
            reviewer=reviewer,
            content=content,
            position=position
        )
        
        if comment:
            return {
                "success": True,
                "comment": comment.to_dict(),
                "message": "评论已添加"
            }
        else:
            return {"success": False, "message": "审核记录不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.delete("/api/review/{review_id}")
async def delete_review(review_id: str):
    """删除审核记录"""
    if not REVIEW_AVAILABLE:
        return {"success": False, "message": "审核系统模块未安装"}
    
    try:
        manager = get_review_manager()
        success = manager.delete_review(review_id)
        
        if success:
            return {
                "success": True,
                "message": "审核记录已删除"
            }
        else:
            return {"success": False, "message": "审核记录不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}

# ============================================================
# 发布 Agent API
# ============================================================

# 导入 ReleaseAgent
try:
    from agent_plugin import ReleaseAgent
    RELEASE_AGENT_AVAILABLE = True
except ImportError:
    RELEASE_AGENT_AVAILABLE = False
    print("⚠️ agent_plugin 模块未找到，发布 Agent API 不可用")

# 存储发布任务
release_tasks: Dict[str, Dict[str, Any]] = {}


class ReleaseRequest(BaseModel):
    """发布请求"""
    code: dict  # 代码产物
    test: Optional[dict] = None  # 测试产物（可选）
    platform: str = "github_releases"  # 发布平台
    project_type: str = "web_app"  # 项目类型
    version: Optional[str] = None  # 版本号（可选）
    config: Optional[dict] = None  # 额外配置


@app.post("/api/agents/release")
async def execute_release(request: ReleaseRequest):
    """
    执行发布
    
    将代码产物发布到指定平台。
    
    请求体：
    - code: 代码产物（code.json 内容）
    - test: 测试产物（test.json 内容，可选）
    - platform: 发布平台（github_pages/github_releases/docker/vercel/pypi/npm）
    - project_type: 项目类型（web_app/library/cli_tool 等）
    - version: 版本号（可选，默认自动生成）
    - config: 额外配置（可选）
    
    返回：
    - task_id: 任务 ID，可用于查询发布结果
    - status: 任务状态（pending/running/completed/failed）
    """
    if not RELEASE_AGENT_AVAILABLE:
        return {
            "success": False,
            "message": "发布 Agent 模块未安装"
        }
    
    import uuid
    task_id = str(uuid.uuid4())
    
    # 创建任务记录
    release_tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "request": {
            "platform": request.platform,
            "project_type": request.project_type,
            "version": request.version,
            "config": request.config
        },
        "result": None,
        "error": None
    }
    
    # 异步执行发布
    asyncio.create_task(
        _execute_release_task(
            task_id,
            request.code,
            request.test,
            request.platform,
            request.project_type,
            request.version,
            request.config
        )
    )
    
    return {
        "success": True,
        "task_id": task_id,
        "status": "pending",
        "message": "发布任务已创建"
    }


async def _execute_release_task(
    task_id: str,
    code: dict,
    test: Optional[dict],
    platform: str,
    project_type: str,
    version: Optional[str],
    config: Optional[dict]
):
    """
    执行发布任务（内部函数）
    """
    task = release_tasks[task_id]
    task["status"] = "running"
    task["started_at"] = datetime.now().isoformat()
    
    try:
        # 获取 LLM 调用函数
        from workflow import call_llm
        
        # 创建 ReleaseAgent 实例
        agent = ReleaseAgent(
            llm_client=call_llm,
            config={
                "platform": platform,
                "project_type": project_type,
                "version": version,
                **(config or {})
            }
        )
        
        # 创建上下文
        from agent_plugin import AgentContext
        context = AgentContext(
            workflow_id=task_id,
            input_data={},
            artifacts={
                "code": code,
                "test": test or {}
            }
        )
        
        # 执行发布
        result = agent.execute(context)
        
        # 更新任务状态
        task["status"] = "completed" if result.success else "failed"
        task["completed_at"] = datetime.now().isoformat()
        task["result"] = {
            "success": result.success,
            "output": result.output,
            "score": result.score,
            "metadata": result.metadata
        }
        
        if not result.success:
            task["error"] = result.error
        
        # 记录审计日志
        if AUDIT_AVAILABLE:
            try:
                from audit import AuditActionType, AuditSeverity, get_audit_manager
                audit_manager = get_audit_manager()
                audit_manager.log(
                    action_type=AuditActionType.WORKFLOW_COMPLETE,
                    message=f"发布任务完成: {platform} - {version or 'auto'}",
                    severity=AuditSeverity.INFO if result.success else AuditSeverity.ERROR,
                    resource_type="release",
                    resource_id=task_id,
                    details={
                        "platform": platform,
                        "project_type": project_type,
                        "version": version,
                        "success": result.success
                    }
                )
            except Exception as e:
                print(f"⚠️ 记录审计日志失败: {e}")
        
    except Exception as e:
        # 更新任务失败状态
        task["status"] = "failed"
        task["completed_at"] = datetime.now().isoformat()
        task["error"] = str(e)


@app.get("/api/agents/release/{task_id}")
async def get_release_result(task_id: str):
    """
    获取发布结果
    
    根据任务 ID 查询发布结果。
    
    返回：
    - task_id: 任务 ID
    - status: 任务状态（pending/running/completed/failed）
    - result: 发布结果（如果已完成）
    - error: 错误信息（如果失败）
    """
    if not RELEASE_AGENT_AVAILABLE:
        return {
            "success": False,
            "message": "发布 Agent 模块未安装"
        }
    
    if task_id not in release_tasks:
        return {
            "success": False,
            "message": f"任务不存在: {task_id}"
        }
    
    task = release_tasks[task_id]
    
    response = {
        "success": True,
        "task_id": task["task_id"],
        "status": task["status"],
        "created_at": task["created_at"],
        "result": task.get("result"),
        "error": task.get("error")
    }
    
    if task["status"] == "completed" and task.get("result"):
        result = task["result"]
        output = result.get("output", {})
        
        # 添加详细发布信息
        if isinstance(output, dict):
            response["release_info"] = {
                "platform": output.get("platform"),
                "platform_name": output.get("platform_name"),
                "version": output.get("version"),
                "release_time": output.get("release_time"),
                "release_url": output.get("release_url"),
                "release_log": output.get("release_log"),
                "download_links": output.get("download_links", []),
                "status": output.get("status")
            }
    
    return response


@app.get("/api/agents/release/platforms")
async def get_release_platforms():
    """
    获取支持的平台列表
    
    返回所有支持的发布平台及其配置要求。
    
    返回：
    - platforms: 平台列表，每个平台包含 id, name, description, requires 等信息
    """
    if not RELEASE_AGENT_AVAILABLE:
        return {
            "success": False,
            "message": "发布 Agent 模块未安装"
        }
    
    platforms = ReleaseAgent.get_supported_platforms()
    
    platform_list = [
        {
            "id": platform_id,
            **platform_info
        }
        for platform_id, platform_info in platforms.items()
    ]
    
    return {
        "success": True,
        "platforms": platform_list,
        "count": len(platform_list)
    }


@app.get("/api/agents/release")
async def list_release_tasks(limit: int = 50, status: Optional[str] = None):
    """
    列出发布任务
    
    查询所有发布任务记录。
    
    查询参数：
    - limit: 返回数量限制（默认 50）
    - status: 按状态筛选（pending/running/completed/failed）
    """
    if not RELEASE_AGENT_AVAILABLE:
        return {
            "success": False,
            "message": "发布 Agent 模块未安装",
            "tasks": []
        }
    
    tasks = list(release_tasks.values())
    
    # 按状态筛选
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    
    # 按创建时间倒序
    tasks.sort(key=lambda t: t["created_at"], reverse=True)
    
    # 限制数量
    tasks = tasks[:limit]
    
    # 简化返回数据
    simplified_tasks = []
    for task in tasks:
        simplified_tasks.append({
            "task_id": task["task_id"],
            "status": task["status"],
            "created_at": task["created_at"],
            "platform": task["request"]["platform"],
            "project_type": task["request"]["project_type"],
            "version": task["request"]["version"],
            "has_result": task.get("result") is not None
        })
    
    return {
        "success": True,
        "tasks": simplified_tasks,
        "count": len(simplified_tasks)
    }


@app.delete("/api/agents/release/{task_id}")
async def delete_release_task(task_id: str):
    """
    删除发布任务
    
    删除指定的发布任务记录。
    """
    if not RELEASE_AGENT_AVAILABLE:
        return {
            "success": False,
            "message": "发布 Agent 模块未安装"
        }
    
    if task_id not in release_tasks:
        return {
            "success": False,
            "message": f"任务不存在: {task_id}"
        }
    
    del release_tasks[task_id]
    
    return {
        "success": True,
        "message": "任务已删除"
    }


# ============================================================
# 测试生成 API
# ============================================================

# 导入测试生成 Agent
try:
    sys.path.insert(0, str(Path(__file__).parent.parent / "mvp-impl"))
    from agent_plugin import registry as agent_registry
    TEST_GENERATION_AVAILABLE = True
except ImportError:
    TEST_GENERATION_AVAILABLE = False
    print("⚠️ agent_plugin 模块未找到，测试生成 API 不可用")

# 存储测试生成任务
test_generation_tasks: Dict[str, Dict[str, Any]] = {}


class TestGenerationRequest(BaseModel):
    """测试生成请求"""
    design: dict  # 设计产物
    code: dict    # 代码产物
    framework: Optional[str] = None  # 指定测试框架（pytest/jest/junit），默认自动检测


@app.post("/api/agents/test-generation")
async def generate_tests(request: TestGenerationRequest):
    """
    执行测试生成
    
    根据提供的代码产物和设计产物，生成测试用例。
    支持多种测试类型（单元测试、集成测试、端到端测试）和测试框架（pytest、jest、JUnit）。
    
    请求体：
    - design: 设计产物（design.json 内容）
    - code: 代码产物（code.json 内容）
    - framework: 可选，指定测试框架（pytest/jest/junit）
    
    返回：
    - task_id: 任务 ID，可用于查询生成结果
    - status: 任务状态（pending/running/completed/failed）
    """
    if not TEST_GENERATION_AVAILABLE:
        return {
            "success": False,
            "message": "测试生成模块未安装"
        }
    
    import uuid
    task_id = str(uuid.uuid4())
    
    # 创建任务记录
    test_generation_tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "request": {
            "design": request.design,
            "code": request.code,
            "framework": request.framework
        },
        "result": None,
        "error": None
    }
    
    # 异步执行测试生成
    asyncio.create_task(
        _execute_test_generation(
            task_id,
            request.design,
            request.code,
            request.framework
        )
    )
    
    return {
        "success": True,
        "task_id": task_id,
        "status": "pending",
        "message": "测试生成任务已创建"
    }


async def _execute_test_generation(
    task_id: str,
    design: dict,
    code: dict,
    framework: Optional[str] = None
):
    """
    执行测试生成（内部函数）
    """
    task = test_generation_tasks[task_id]
    task["status"] = "running"
    task["started_at"] = datetime.now().isoformat()
    
    try:
        # 获取 TestGenerationAgent
        from workflow import call_llm
        agent = agent_registry.get("test_generation", llm_client=call_llm)
        
        # 创建上下文
        from agent_plugin import AgentContext
        context = AgentContext(
            workflow_id=task_id,
            input_data={},
            artifacts={
                "design": design,
                "code": code
            }
        )
        
        # 如果指定了框架，设置到 agent 配置
        if framework:
            agent.config["framework"] = framework
        
        # 执行测试生成
        result = agent.execute(context)
        
        # 更新任务状态
        task["status"] = "completed"
        task["completed_at"] = datetime.now().isoformat()
        task["result"] = {
            "success": result.success,
            "output": result.output,
            "score": result.score,
            "metadata": result.metadata
        }
        
    except Exception as e:
        # 更新任务失败状态
        task["status"] = "failed"
        task["completed_at"] = datetime.now().isoformat()
        task["error"] = str(e)


@app.get("/api/agents/test-generation/{task_id}")
async def get_test_generation_result(task_id: str):
    """
    获取测试生成结果
    
    根据任务 ID 查询测试生成结果。
    
    返回：
    - task_id: 任务 ID
    - status: 任务状态（pending/running/completed/failed）
    - result: 生成结果（如果已完成）
    - error: 错误信息（如果失败）
    """
    if not TEST_GENERATION_AVAILABLE:
        return {
            "success": False,
            "message": "测试生成模块未安装"
        }
    
    if task_id not in test_generation_tasks:
        return {
            "success": False,
            "message": f"任务不存在: {task_id}"
        }
    
    task = test_generation_tasks[task_id]
    
    response = {
        "success": True,
        "task_id": task["task_id"],
        "status": task["status"],
        "created_at": task["created_at"],
        "result": task.get("result"),
        "error": task.get("error")
    }
    
    if task["status"] == "completed" and task.get("result"):
        result = task["result"]
        output = result.get("output", {})
        
        # 添加详细统计信息
        if isinstance(output, dict):
            test_suites = output.get("test_suites", {})
            coverage = output.get("coverage_estimate", {})
            
            response["statistics"] = {
                "framework": output.get("framework"),
                "language": output.get("language"),
                "total_tests": sum(len(tests) for tests in test_suites.values()),
                "test_distribution": {
                    "unit": len(test_suites.get("unit", [])),
                    "integration": len(test_suites.get("integration", [])),
                    "e2e": len(test_suites.get("e2e", []))
                },
                "coverage_estimate": coverage,
                "quality_score": result.get("score", 0)
            }
    
    return response


@app.get("/api/agents/test-generation")
async def list_test_generation_tasks(limit: int = 50, status: Optional[str] = None):
    """
    列出测试生成任务
    
    查询所有测试生成任务记录。
    
    查询参数：
    - limit: 返回数量限制（默认 50）
    - status: 按状态筛选（pending/running/completed/failed）
    """
    if not TEST_GENERATION_AVAILABLE:
        return {
            "success": False,
            "message": "测试生成模块未安装",
            "tasks": []
        }
    
    tasks = list(test_generation_tasks.values())
    
    # 按状态筛选
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    
    # 按创建时间倒序
    tasks.sort(key=lambda t: t["created_at"], reverse=True)
    
    # 限制数量
    tasks = tasks[:limit]
    
    # 简化返回数据
    simplified_tasks = []
    for task in tasks:
        simplified_tasks.append({
            "task_id": task["task_id"],
            "status": task["status"],
            "created_at": task["created_at"],
            "has_result": task.get("result") is not None
        })
    
    return {
        "success": True,
        "tasks": simplified_tasks,
        "count": len(simplified_tasks)
    }


@app.delete("/api/agents/test-generation/{task_id}")
async def delete_test_generation_task(task_id: str):
    """
    删除测试生成任务
    
    删除指定的测试生成任务记录。
    """
    if not TEST_GENERATION_AVAILABLE:
        return {
            "success": False,
            "message": "测试生成模块未安装"
        }
    
    if task_id not in test_generation_tasks:
        return {
            "success": False,
            "message": f"任务不存在: {task_id}"
        }
    
    del test_generation_tasks[task_id]
    
    return {
        "success": True,
        "message": "任务已删除"
    }

# ============================================================
# 审计系统 API
# ============================================================

@app.get("/api/audit/logs")
async def list_audit_logs(
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    project_id: Optional[str] = None,
    action_type: Optional[str] = None,
    severity: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    列出审计日志
    
    支持的查询参数:
    - start_time: 开始时间 (ISO 格式)
    - end_time: 结束时间 (ISO 格式)
    - project_id: 项目 ID
    - action_type: 操作类型 (workflow_start, artifact_create, llm_call 等)
    - severity: 严重级别 (info, warning, error, critical)
    - resource_type: 资源类型 (workflow, artifact, review, llm)
    - resource_id: 资源 ID
    - limit: 返回数量限制 (默认 100)
    - offset: 偏移量
    """
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装", "logs": []}
    
    try:
        manager = get_audit_manager()
        logs = manager.list_logs(
            start_time=start_time,
            end_time=end_time,
            project_id=project_id,
            action_type=action_type,
            severity=severity,
            resource_type=resource_type,
            resource_id=resource_id,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "logs": logs,
            "count": len(logs),
            "offset": offset,
            "limit": limit
        }
    except Exception as e:
        return {"success": False, "message": str(e), "logs": []}


@app.get("/api/audit/logs/{log_id}")
async def get_audit_log(log_id: str):
    """获取单条审计日志详情"""
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    try:
        manager = get_audit_manager()
        log = manager.get_log(log_id)
        
        if log:
            return {
                "success": True,
                "log": log
            }
        else:
            return {"success": False, "message": "审计日志不存在"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.get("/api/audit/stats")
async def get_audit_stats(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    project_id: Optional[str] = None
):
    """
    获取审计统计数据
    
    查询参数:
    - start_date: 开始日期 (YYYY-MM-DD)
    - end_date: 结束日期 (YYYY-MM-DD)
    - project_id: 项目 ID
    """
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    try:
        manager = get_audit_manager()
        stats = manager.get_stats(
            start_date=start_date,
            end_date=end_date,
            project_id=project_id
        )
        
        return {
            "success": True,
            "stats": stats.to_dict()
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.get("/api/audit/export")
async def export_audit_logs(
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    project_id: Optional[str] = None,
    action_type: Optional[str] = None,
    format: str = "json"
):
    """
    导出审计日志
    
    查询参数:
    - start_time: 开始时间 (ISO 格式)
    - end_time: 结束时间 (ISO 格式)
    - project_id: 项目 ID
    - action_type: 操作类型
    - format: 导出格式 (json 或 csv)
    """
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    try:
        manager = get_audit_manager()
        export_content = manager.export_logs(
            start_time=start_time,
            end_time=end_time,
            project_id=project_id,
            action_type=action_type,
            format=format
        )
        
        from fastapi.responses import Response
        media_type = "application/json" if format == "json" else "text/csv"
        filename = f"audit_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format}"
        
        return Response(
            content=export_content,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except Exception as e:
        return {"success": False, "message": str(e)}


class CreateAuditLogRequest(BaseModel):
    """创建审计日志请求"""
    action_type: str
    message: str
    severity: Optional[str] = "info"
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


@app.post("/api/audit/logs")
async def create_audit_log(request: CreateAuditLogRequest):
    """创建审计日志"""
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    try:
        manager = get_audit_manager()
        
        # 转换枚举类型
        action_type = AuditActionType(request.action_type)
        severity = AuditSeverity(request.severity or "info")
        
        log = manager.log(
            action_type=action_type,
            message=request.message,
            severity=severity,
            project_id=request.project_id,
            user_id=request.user_id,
            resource_type=request.resource_type,
            resource_id=request.resource_id,
            details=request.details,
            metadata=request.metadata
        )
        
        return {
            "success": True,
            "log": log.to_dict(),
            "message": "审计日志已创建"
        }
    except ValueError as e:
        return {"success": False, "message": f"参数错误: {str(e)}"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.get("/api/audit/action-types")
async def get_audit_action_types():
    """获取所有支持的审计操作类型"""
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    action_types = [
        {"value": t.value, "name": t.name}
        for t in AuditActionType
    ]
    
    return {
        "success": True,
        "action_types": action_types
    }


@app.get("/api/audit/severities")
async def get_audit_severities():
    """获取所有支持的严重级别"""
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    severities = [
        {"value": s.value, "name": s.name}
        for s in AuditSeverity
    ]
    
    return {
        "success": True,
        "severities": severities
    }


@app.post("/api/audit/cleanup")
async def cleanup_old_audit_logs(days: int = 90):
    """清理旧审计日志（默认保留 90 天）"""
    if not AUDIT_AVAILABLE:
        return {"success": False, "message": "审计系统模块未安装"}
    
    try:
        manager = get_audit_manager()
        deleted_count = manager.cleanup_old_logs(days)
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "message": f"已清理 {deleted_count} 条旧日志"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


@app.get("/api/audit/comparison")
async def get_audit_comparison(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    project_id: Optional[str] = None
):
    """
    获取人机评分对比数据
    用于审计系统分析 AI 评分与人工审核的差异
    """
    if not DATABASE_AVAILABLE or not AUDIT_AVAILABLE:
        return {
            "success": False,
            "message": "数据库或审计系统模块未安装"
        }
    
    try:
        # 默认统计最近 30 天
        if not start_date:
            from datetime import timedelta
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        # 获取质量评分（AI 评分）
        ai_scores = []
        if db_manager:
            # 查询 quality_scores 表
            conn = db_manager._get_connection()
            cursor = conn.cursor()
            
            query = """
            SELECT 
                qs.artifact_version_id,
                qs.overall_score,
                qs.dimensions,
                qs.created_at,
                av.artifact_id,
                a.name as artifact_name,
                a.type as artifact_type,
                a.project_id
            FROM quality_scores qs
            JOIN artifact_versions av ON qs.artifact_version_id = av.id
            JOIN artifacts a ON av.artifact_id = a.id
            WHERE DATE(qs.created_at) >= ? AND DATE(qs.created_at) <= ?
            """
            params = [start_date, end_date]
            
            if project_id:
                query += " AND a.project_id = ?"
                params.append(project_id)
            
            query += " ORDER BY qs.created_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for row in rows:
                ai_scores.append({
                    "artifact_id": row["artifact_id"],
                    "artifact_name": row["artifact_name"],
                    "artifact_type": row["artifact_type"],
                    "project_id": row["project_id"],
                    "ai_score": row["overall_score"],
                    "dimensions": json.loads(row["dimensions"]) if row["dimensions"] else {},
                    "created_at": row["created_at"]
                })
        
        # 获取人工审核记录
        human_reviews = []
        if REVIEW_AVAILABLE:
            from review import get_review_manager
            review_manager = get_review_manager()
            
            all_reviews = review_manager.get_all_reviews(limit=1000)
            
            for review in all_reviews:
                if review.review_completed_at:
                    review_date = review.review_completed_at[:10]
                    if start_date <= review_date <= end_date:
                        if not project_id or review.metadata.get("project_id") == project_id:
                            human_reviews.append({
                                "review_id": review.id,
                                "artifact_id": review.artifact_id,
                                "artifact_name": review.artifact_name,
                                "artifact_type": review.artifact_type,
                                "decision": review.decision.value if review.decision else None,
                                "status": review.status.value,
                                "reviewer": review.reviewer,
                                "comments_count": len(review.comments),
                                "completed_at": review.review_completed_at
                            })
        
        # 合并数据，匹配 AI 评分和人工审核
        comparison_data = []
        
        # 创建 artifact_id 到审核记录的映射
        review_map = {}
        for review in human_reviews:
            artifact_id = review["artifact_id"]
            if artifact_id not in review_map:
                review_map[artifact_id] = []
            review_map[artifact_id].append(review)
        
        # 匹配 AI 评分和人工审核
        matched_count = 0
        for ai_score in ai_scores:
            artifact_id = ai_score["artifact_id"]
            matched_reviews = review_map.get(artifact_id, [])
            
            if matched_reviews:
                # 有匹配的人工审核
                for review in matched_reviews:
                    # 将 decision 转换为分数（approve=100, request_changes=70, reject=40）
                    decision_scores = {
                        "approve": 100,
                        "request_changes": 70,
                        "reject": 40
                    }
                    human_score = decision_scores.get(review["decision"], 50)
                    
                    comparison_data.append({
                        "artifact_id": artifact_id,
                        "artifact_name": ai_score["artifact_name"],
                        "artifact_type": ai_score["artifact_type"],
                        "project_id": ai_score["project_id"],
                        "ai_score": ai_score["ai_score"],
                        "human_score": human_score,
                        "human_decision": review["decision"],
                        "score_diff": ai_score["ai_score"] - human_score,
                        "dimensions": ai_score["dimensions"],
                        "reviewer": review["reviewer"],
                        "comments_count": review["comments_count"],
                        "ai_created_at": ai_score["created_at"],
                        "review_completed_at": review["completed_at"]
                    })
                    matched_count += 1
            else:
                # 仅有 AI 评分，无人工审核
                comparison_data.append({
                    "artifact_id": artifact_id,
                    "artifact_name": ai_score["artifact_name"],
                    "artifact_type": ai_score["artifact_type"],
                    "project_id": ai_score["project_id"],
                    "ai_score": ai_score["ai_score"],
                    "human_score": None,
                    "human_decision": None,
                    "score_diff": None,
                    "dimensions": ai_score["dimensions"],
                    "reviewer": None,
                    "comments_count": 0,
                    "ai_created_at": ai_score["created_at"],
                    "review_completed_at": None
                })
        
        # 计算统计数据
        stats = {
            "total_ai_scores": len(ai_scores),
            "total_human_reviews": len(human_reviews),
            "matched_count": matched_count,
            "avg_ai_score": sum(s["ai_score"] for s in ai_scores) / len(ai_scores) if ai_scores else 0,
            "avg_human_score": sum(d["human_score"] for d in comparison_data if d["human_score"]) / matched_count if matched_count else 0,
            "avg_score_diff": sum(d["score_diff"] for d in comparison_data if d["score_diff"] is not None) / matched_count if matched_count else 0,
            "approval_rate": len([r for r in human_reviews if r["decision"] == "approve"]) / len(human_reviews) * 100 if human_reviews else 0,
            "by_artifact_type": {}
        }
        
        # 按产物类型统计
        for item in comparison_data:
            artifact_type = item["artifact_type"]
            if artifact_type not in stats["by_artifact_type"]:
                stats["by_artifact_type"][artifact_type] = {
                    "count": 0,
                    "avg_ai_score": 0,
                    "avg_human_score": 0,
                    "matched_count": 0
                }
            
            stats["by_artifact_type"][artifact_type]["count"] += 1
            stats["by_artifact_type"][artifact_type]["avg_ai_score"] += item["ai_score"]
            
            if item["human_score"]:
                stats["by_artifact_type"][artifact_type]["avg_human_score"] += item["human_score"]
                stats["by_artifact_type"][artifact_type]["matched_count"] += 1
        
        # 计算平均值
        for artifact_type in stats["by_artifact_type"]:
            type_data = stats["by_artifact_type"][artifact_type]
            count = type_data["count"]
            matched = type_data["matched_count"]
            
            type_data["avg_ai_score"] = type_data["avg_ai_score"] / count if count > 0 else 0
            type_data["avg_human_score"] = type_data["avg_human_score"] / matched if matched > 0 else 0
        
        return {
            "success": True,
            "comparison": comparison_data,
            "stats": stats,
            "period": {
                "start_date": start_date,
                "end_date": end_date
            }
        }
    
    except Exception as e:
        import traceback
        return {
            "success": False,
            "message": str(e),
            "traceback": traceback.format_exc()
        }

# ============================================================
# 测试执行 Agent API
# ============================================================

# 存储测试执行结果（简单内存存储，生产环境应使用数据库）
test_execution_results: Dict[str, Dict[str, Any]] = {}


class TestExecutionRequest(BaseModel):
    """测试执行请求"""
    test_path: str = "tests/"
    framework: Optional[str] = None
    project_type: str = "calculator"
    test_cases: Optional[Dict[str, Any]] = None


@app.post("/api/agents/test-execution")
async def execute_tests(request: TestExecutionRequest):
    """
    执行测试
    
    执行指定路径的测试用例并返回结果
    
    Args:
        request: 测试执行请求
            - test_path: 测试文件路径（默认: tests/）
            - framework: 测试框架（pytest/jest/junit，可选，自动检测）
            - project_type: 项目类型（默认: calculator）
            - test_cases: 测试用例数据（可选，如果不提供会自动生成）
    
    Returns:
        测试执行结果
    """
    from workflow import run_test_execution_agent, test_generation_agent
    import uuid
    
    execution_id = f"test_exec_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
    
    try:
        # 如果没有提供测试用例，先生成测试用例
        if not request.test_cases:
            # 使用 mock 测试用例
            test_cases = _generate_default_test_cases(request.framework or "pytest")
        else:
            test_cases = request.test_cases
        
        # 确保测试用例有所需字段
        if "framework" not in test_cases:
            test_cases["framework"] = request.framework or "pytest"
        if "test_suites" not in test_cases:
            test_cases["test_suites"] = {"unit": [], "integration": [], "e2e": []}
        if "coverage_estimate" not in test_cases:
            test_cases["coverage_estimate"] = {"overall": 0.5}
        
        # 记录审计日志 - 测试执行开始
        if AUDIT_AVAILABLE:
            log_agent_action(
                agent_name="test_execution",
                action="start",
                details={
                    "execution_id": execution_id,
                    "test_path": request.test_path,
                    "framework": test_cases.get("framework"),
                    "project_type": request.project_type
                }
            )
        
        # 执行测试
        result = run_test_execution_agent(
            test_cases=test_cases,
            test_path=request.test_path,
            project_type=request.project_type
        )
        
        # 添加执行 ID
        result["execution_id"] = execution_id
        
        # 存储结果
        test_execution_results[execution_id] = result
        
        # 记录审计日志 - 测试执行完成
        if AUDIT_AVAILABLE:
            log_agent_action(
                agent_name="test_execution",
                action="complete",
                details={
                    "execution_id": execution_id,
                    "status": result.get("status"),
                    "total_tests": result.get("total_tests"),
                    "passed": result.get("passed"),
                    "failed": result.get("failed"),
                    "execution_time": result.get("execution_time")
                }
            )
        
        return {
            "success": True,
            "execution_id": execution_id,
            "result": result,
            "message": f"测试执行完成: {result.get('passed', 0)} passed, {result.get('failed', 0)} failed"
        }
        
    except Exception as e:
        # 记录审计日志 - 测试执行失败
        if AUDIT_AVAILABLE:
            log_agent_action(
                agent_name="test_execution",
                action="error",
                details={
                    "execution_id": execution_id,
                    "error": str(e)
                }
            )
        
        return {
            "success": False,
            "execution_id": execution_id,
            "error": str(e),
            "message": f"测试执行失败: {str(e)}"
        }


@app.get("/api/agents/test-execution/{execution_id}")
async def get_test_execution_result(execution_id: str):
    """
    获取测试执行结果
    
    根据执行 ID 获取之前执行的测试结果
    
    Args:
        execution_id: 测试执行 ID
    
    Returns:
        测试执行结果
    """
    if execution_id not in test_execution_results:
        return {
            "success": False,
            "message": f"未找到执行记录: {execution_id}"
        }
    
    result = test_execution_results[execution_id]
    
    return {
        "success": True,
        "execution_id": execution_id,
        "result": result
    }


@app.get("/api/agents/test-execution")
async def list_test_executions(limit: int = 20):
    """
    列出测试执行记录
    
    获取最近的测试执行记录
    
    Args:
        limit: 返回数量限制（默认: 20）
    
    Returns:
        测试执行记录列表
    """
    # 按时间倒序排列
    executions = sorted(
        [
            {
                "execution_id": exec_id,
                "framework": result.get("framework"),
                "test_path": result.get("test_path"),
                "status": result.get("status"),
                "total_tests": result.get("total_tests"),
                "passed": result.get("passed"),
                "failed": result.get("failed"),
                "execution_time": result.get("execution_time"),
                "success_rate": result.get("success_rate")
            }
            for exec_id, result in test_execution_results.items()
        ],
        key=lambda x: x["execution_id"],
        reverse=True
    )
    
    return {
        "success": True,
        "executions": executions[:limit],
        "total": len(executions)
    }


@app.delete("/api/agents/test-execution/{execution_id}")
async def delete_test_execution(execution_id: str):
    """
    删除测试执行记录
    
    删除指定的测试执行记录
    
    Args:
        execution_id: 测试执行 ID
    
    Returns:
        删除结果
    """
    if execution_id not in test_execution_results:
        return {
            "success": False,
            "message": f"未找到执行记录: {execution_id}"
        }
    
    # 记录审计日志
    if AUDIT_AVAILABLE:
        log_agent_action(
            agent_name="test_execution",
            action="delete",
            details={
                "execution_id": execution_id
            }
        )
    
    del test_execution_results[execution_id]
    
    return {
        "success": True,
        "message": f"已删除执行记录: {execution_id}"
    }


def _generate_default_test_cases(framework: str = "pytest") -> Dict[str, Any]:
    """
    生成默认测试用例（用于测试）
    
    Args:
        framework: 测试框架
    
    Returns:
        默认测试用例
    """
    if framework == "jest":
        return {
            "framework": "jest",
            "language": "javascript",
            "test_suites": {
                "unit": [
                    {
                        "name": "test addition",
                        "test_code": "test('addition', () => { expect(1+1).toBe(2); });",
                        "file_path": "calculator.test.js"
                    }
                ],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "unit": 0.80,
                "integration": 0.50,
                "e2e": 0.30,
                "overall": 0.53
            }
        }
    elif framework == "junit":
        return {
            "framework": "junit",
            "language": "java",
            "test_suites": {
                "unit": [
                    {
                        "name": "testAddition",
                        "test_code": "@Test public void testAddition() { assertEquals(2, 1+1); }",
                        "file_path": "CalculatorTest.java"
                    }
                ],
                "integration": [],
                "e2e": []
            },
            "coverage_estimate": {
                "unit": 0.75,
                "integration": 0.45,
                "e2e": 0.25,
                "overall": 0.48
            }
        }
    else:  # pytest
        return {
            "framework": "pytest",
            "language": "python",
            "test_suites": {
                "unit": [
                    {
                        "name": "test_addition",
                        "test_code": "def test_addition(): assert 1 + 1 == 2",
                        "file_path": "test_calculator.py"
                    },
                    {
                        "name": "test_subtraction",
                        "test_code": "def test_subtraction(): assert 5 - 3 == 2",
                        "file_path": "test_calculator.py"
                    },
                    {
                        "name": "test_multiplication",
                        "test_code": "def test_multiplication(): assert 3 * 4 == 12",
                        "file_path": "test_calculator.py"
                    },
                    {
                        "name": "test_division",
                        "test_code": "def test_division(): assert 10 / 2 == 5",
                        "file_path": "test_calculator.py"
                    }
                ],
                "integration": [
                    {
                        "name": "test_sequence_operations",
                        "test_code": "def test_sequence_operations(): pass",
                        "file_path": "test_integration.py"
                    }
                ],
                "e2e": [
                    {
                        "name": "test_user_scenario",
                        "test_code": "def test_user_scenario(): pass",
                        "file_path": "test_e2e.py"
                    }
                ]
            },
            "coverage_estimate": {
                "unit": 0.85,
                "integration": 0.60,
                "e2e": 0.40,
                "overall": 0.62
            }
        }


def log_agent_action(agent_name: str, action: str, details: Dict[str, Any]):
    """
    记录 Agent 操作审计日志
    
    Args:
        agent_name: Agent 名称
        action: 操作类型
        details: 详细信息
    """
    if not AUDIT_AVAILABLE:
        return
    
    try:
        # 映射到审计动作类型（使用 audit.py 中定义的类型）
        from audit import AuditActionType
        
        action_mapping = {
            "start": AuditActionType.WORKFLOW_START,  # Agent 开始执行
            "complete": AuditActionType.WORKFLOW_COMPLETE,  # Agent 完成
            "call": AuditActionType.LLM_CALL,  # LLM 调用
            "error": AuditActionType.WORKFLOW_FAIL,  # Agent 错误
            "delete": AuditActionType.ARTIFACT_DELETE  # 删除操作
        }
        
        audit_action = action_mapping.get(action, AuditActionType.WORKFLOW_START)
        
        # 确定严重级别
        from audit import AuditSeverity
        severity = AuditSeverity.INFO
        if action == "error":
            severity = AuditSeverity.ERROR
        
        manager = get_audit_manager()
        manager.log(
            action_type=audit_action,
            message=f"{agent_name} - {action}",
            severity=severity,
            details=details
        )
    except Exception as e:
        print(f"⚠️ 审计日志记录失败: {e}")
        import traceback
        traceback.print_exc()


# ============================================================
# LLM 配置 API
# ============================================================

class LLMConfigRequest(BaseModel):
    """LLM 配置请求"""
    provider: str
    apiKey: Optional[str] = None
    model: Optional[str] = None
    baseUrl: Optional[str] = None


class LLMTestRequest(BaseModel):
    """LLM 测试请求"""
    provider: str
    apiKey: Optional[str] = None
    model: Optional[str] = None
    baseUrl: Optional[str] = None
    prompt: Optional[str] = "你好，请介绍一下自己"


# Provider 配置映射
PROVIDER_ENV_MAPPING = {
    "glm": {
        "api_key": "GLM_API_KEY",
        "model": "GLM_MODEL",
        "base_url": "GLM_BASE_URL",
        "default_model": "glm-4-flash",
        "default_base_url": "https://open.bigmodel.cn/api/paas/v4"
    },
    "openai": {
        "api_key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
        "base_url": "OPENAI_BASE_URL",
        "default_model": "gpt-4o",
        "default_base_url": "https://api.openai.com/v1"
    },
    "anthropic": {
        "api_key": "ANTHROPIC_API_KEY",
        "model": "ANTHROPIC_MODEL",
        "base_url": "ANTHROPIC_BASE_URL",
        "default_model": "claude-3-5-sonnet-20241022",
        "default_base_url": "https://api.anthropic.com"
    },
    "mock": {
        "api_key": "",
        "model": "",
        "base_url": "",
        "default_model": "mock-default",
        "default_base_url": ""
    }
}


@app.get("/api/llm/config")
async def get_llm_config():
    """
    获取当前 LLM 配置
    
    返回当前 .env 文件中的 LLM 配置
    """
    try:
        provider = os.getenv("LLM_PROVIDER", "mock")
        config_mapping = PROVIDER_ENV_MAPPING.get(provider, PROVIDER_ENV_MAPPING["mock"])
        
        return {
            "success": True,
            "provider": provider,
            "apiKey": os.getenv(config_mapping["api_key"], "") if config_mapping["api_key"] else "",
            "model": os.getenv(config_mapping["model"], config_mapping["default_model"]),
            "baseUrl": os.getenv(config_mapping["base_url"], config_mapping["default_base_url"])
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "provider": "mock",
            "apiKey": "",
            "model": "",
            "baseUrl": ""
        }


@app.post("/api/llm/config")
async def save_llm_config(request: LLMConfigRequest):
    """
    保存 LLM 配置到 .env 文件
    
    将配置持久化保存，重启服务后自动加载
    """
    try:
        env_path = Path(__file__).parent.parent / ".env"
        
        # 读取现有配置
        env_content = ""
        if env_path.exists():
            with open(env_path, 'r', encoding='utf-8') as f:
                env_content = f.read()
        
        # 解析配置
        env_lines = env_content.strip().split('\n') if env_content else []
        env_dict = {}
        
        for line in env_lines:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                env_dict[key.strip()] = value.strip()
        
        # 更新 Provider
        env_dict["LLM_PROVIDER"] = request.provider
        
        # 更新 Provider 特定配置
        config_mapping = PROVIDER_ENV_MAPPING.get(request.provider, {})
        
        if config_mapping.get("api_key") and request.apiKey:
            env_dict[config_mapping["api_key"]] = request.apiKey
        
        if config_mapping.get("model") and request.model:
            env_dict[config_mapping["model"]] = request.model
        
        if config_mapping.get("base_url") and request.baseUrl:
            env_dict[config_mapping["base_url"]] = request.baseUrl
        
        # 写回 .env 文件
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write("# AI Native Workflow MVP - Environment Configuration\n")
            f.write("# Auto-generated by LLM Config API\n\n")
            
            # 按类别组织配置
            f.write("# LLM Provider Configuration\n")
            f.write(f"LLM_PROVIDER={env_dict.get('LLM_PROVIDER', 'mock')}\n")
            
            # OpenAI
            f.write("\n# OpenAI Configuration\n")
            f.write(f"OPENAI_API_KEY={env_dict.get('OPENAI_API_KEY', '')}\n")
            f.write(f"OPENAI_MODEL={env_dict.get('OPENAI_MODEL', 'gpt-4o')}\n")
            f.write(f"OPENAI_BASE_URL={env_dict.get('OPENAI_BASE_URL', 'https://api.openai.com/v1')}\n")
            
            # Anthropic
            f.write("\n# Anthropic Configuration\n")
            f.write(f"ANTHROPIC_API_KEY={env_dict.get('ANTHROPIC_API_KEY', '')}\n")
            f.write(f"ANTHROPIC_MODEL={env_dict.get('ANTHROPIC_MODEL', 'claude-3-5-sonnet-20241022')}\n")
            f.write(f"ANTHROPIC_BASE_URL={env_dict.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com')}\n")
            
            # GLM
            f.write("\n# GLM (智谱 AI) Configuration\n")
            f.write(f"GLM_API_KEY={env_dict.get('GLM_API_KEY', '')}\n")
            f.write(f"GLM_MODEL={env_dict.get('GLM_MODEL', 'glm-4-flash')}\n")
            f.write(f"GLM_BASE_URL={env_dict.get('GLM_BASE_URL', 'https://open.bigmodel.cn/api/paas/v4')}\n")
            
            # 其他配置
            f.write("\n# Web Server Configuration\n")
            f.write(f"HOST={env_dict.get('HOST', '0.0.0.0')}\n")
            f.write(f"PORT={env_dict.get('PORT', '8765')}\n")
        
        # 重新加载环境变量
        load_dotenv(env_path, override=True)
        
        return {
            "success": True,
            "message": "配置已保存到 .env 文件",
            "config": {
                "provider": request.provider,
                "model": request.model,
                "hasApiKey": bool(request.apiKey)
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/api/llm/test")
async def test_llm_connection(request: LLMTestRequest):
    """
    测试 LLM 连接
    
    使用提供的配置测试与 LLM Provider 的连接
    """
    try:
        provider = request.provider
        
        if provider == "mock":
            return {
                "success": True,
                "message": "Mock 模式，无需连接测试",
                "response": "这是一个 Mock 响应。配置 Mock 模式时，系统将使用预设的测试数据。"
            }
        
        # 动态测试 LLM 连接
        model = request.model or PROVIDER_ENV_MAPPING.get(provider, {}).get("default_model", "")
        api_key = request.apiKey
        base_url = request.baseUrl or PROVIDER_ENV_MAPPING.get(provider, {}).get("default_base_url", "")
        prompt = request.prompt or "你好，请介绍一下自己"
        
        if not api_key:
            return {
                "success": False,
                "error": "请输入 API Key"
            }
        
        # 根据不同 Provider 进行测试
        if provider == "openai":
            try:
                import openai
                client = openai.OpenAI(
                    api_key=api_key,
                    base_url=base_url if base_url else None
                )
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=100
                )
                return {
                    "success": True,
                    "response": response.choices[0].message.content,
                    "model": model,
                    "provider": "OpenAI"
                }
            except Exception as e:
                return {
                    "success": False,
                    "error": f"OpenAI API 错误: {str(e)}"
                }
        
        elif provider == "anthropic":
            try:
                import anthropic
                client = anthropic.Anthropic(api_key=api_key)
                response = client.messages.create(
                    model=model,
                    max_tokens=100,
                    messages=[{"role": "user", "content": prompt}]
                )
                return {
                    "success": True,
                    "response": response.content[0].text,
                    "model": model,
                    "provider": "Anthropic"
                }
            except Exception as e:
                return {
                    "success": False,
                    "error": f"Anthropic API 错误: {str(e)}"
                }
        
        elif provider == "glm":
            try:
                import requests
                
                if not base_url:
                    base_url = "https://open.bigmodel.cn/api/paas/v4"
                
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                
                data = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 100
                }
                
                response = requests.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json=data,
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    return {
                        "success": True,
                        "response": content,
                        "model": model,
                        "provider": "GLM"
                    }
                else:
                    return {
                        "success": False,
                        "error": f"GLM API 错误 ({response.status_code}): {response.text}"
                    }
            except Exception as e:
                return {
                    "success": False,
                    "error": f"GLM API 错误: {str(e)}"
                }
        
        else:
            return {
                "success": False,
                "error": f"不支持的 Provider: {provider}"
            }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接"""
    await engine.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # 可以处理客户端发来的消息
    except WebSocketDisconnect:
        engine.disconnect(websocket)

# 静态文件
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)

# 挂载静态文件
app.mount("/static", StaticFiles(directory=static_dir), name="static")

if __name__ == "__main__":
    import uvicorn
    # 支持环境变量配置端口，默认 40399
    port = int(os.getenv("APP_PORT", "40399"))
    uvicorn.run(app, host="0.0.0.0", port=port)
