#!/usr/bin/env python3
"""
Agent 插件化架构
支持动态加载、注册和编排 Agent
"""

import os
import json
import importlib
import inspect
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AgentType(Enum):
    """Agent 类型"""
    GENERATOR = "generator"    # 生成型 Agent
    VALIDATOR = "validator"    # 校验型 Agent
    EXECUTOR = "executor"      # 执行型 Agent
    ORCHESTRATOR = "orchestrator"  # 编排型 Agent


class AgentStatus(Enum):
    """Agent 状态"""
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentContext:
    """Agent 执行上下文"""
    workflow_id: str
    input_data: Dict[str, Any]
    artifacts: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_artifact(self, name: str) -> Optional[Any]:
        """获取产物"""
        return self.artifacts.get(name)
    
    def set_artifact(self, name: str, value: Any):
        """设置产物"""
        self.artifacts[name] = value


@dataclass
class AgentResult:
    """Agent 执行结果"""
    success: bool
    output: Any = None
    error: str = None
    score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    status: AgentStatus = AgentStatus.SUCCESS


class BaseAgent(ABC):
    """Agent 基类"""
    
    name: str = "base_agent"
    description: str = "基础 Agent"
    agent_type: AgentType = AgentType.GENERATOR
    version: str = "1.0.0"
    
    # 依赖的产物名称
    input_artifacts: List[str] = []
    output_artifact: str = ""
    
    # 配置
    config: Dict[str, Any] = {}
    
    def __init__(self, llm_client=None, config: Dict[str, Any] = None):
        self.llm_client = llm_client
        self.config = {**self.config, **(config or {})}
    
    @abstractmethod
    def execute(self, context: AgentContext) -> AgentResult:
        """执行 Agent 逻辑"""
        pass
    
    def validate_input(self, context: AgentContext) -> bool:
        """验证输入是否完整"""
        for artifact_name in self.input_artifacts:
            if artifact_name not in context.artifacts:
                return False
        return True
    
    def get_info(self) -> Dict[str, Any]:
        """获取 Agent 信息"""
        return {
            "name": self.name,
            "description": self.description,
            "type": self.agent_type.value,
            "version": self.version,
            "input_artifacts": self.input_artifacts,
            "output_artifact": self.output_artifact
        }


class AgentPluginRegistry:
    """Agent 插件注册表"""
    
    def __init__(self):
        self._agents: Dict[str, type] = {}
        self._instances: Dict[str, BaseAgent] = {}
        self._hooks: Dict[str, List[Callable]] = {
            "before_execute": [],
            "after_execute": [],
            "on_error": []
        }
    
    def register(self, agent_class: type) -> type:
        """注册 Agent 类（装饰器模式）"""
        if not issubclass(agent_class, BaseAgent):
            raise ValueError(f"{agent_class} 必须继承 BaseAgent")
        
        name = agent_class.name
        self._agents[name] = agent_class
        print(f"✅ 已注册 Agent: {name} (v{agent_class.version})")
        return agent_class
    
    def register_class(self, agent_class: type):
        """直接注册 Agent 类"""
        return self.register(agent_class)
    
    def get(self, name: str, llm_client=None, config: Dict[str, Any] = None) -> BaseAgent:
        """获取 Agent 实例"""
        if name not in self._agents:
            raise KeyError(f"未找到 Agent: {name}")
        
        # 创建新实例
        agent_class = self._agents[name]
        return agent_class(llm_client=llm_client, config=config)
    
    def list_agents(self) -> List[Dict[str, Any]]:
        """列出所有已注册的 Agent"""
        return [
            {
                "name": agent_class.name,
                "description": agent_class.description,
                "type": agent_class.agent_type.value,
                "version": agent_class.version,
                "input_artifacts": agent_class.input_artifacts,
                "output_artifact": agent_class.output_artifact
            }
            for agent_class in self._agents.values()
        ]
    
    def add_hook(self, hook_type: str, callback: Callable):
        """添加钩子函数"""
        if hook_type in self._hooks:
            self._hooks[hook_type].append(callback)
    
    def execute_hooks(self, hook_type: str, *args, **kwargs):
        """执行钩子函数"""
        for callback in self._hooks.get(hook_type, []):
            try:
                callback(*args, **kwargs)
            except Exception as e:
                print(f"⚠️ 钩子执行失败: {e}")


# 全局注册表
registry = AgentPluginRegistry()


class AgentOrchestrator:
    """Agent 编排器"""
    
    def __init__(self, registry: AgentPluginRegistry = None):
        self.registry = registry or global_registry
        self.execution_history: List[Dict[str, Any]] = []
    
    def run_workflow(
        self,
        workflow_id: str,
        agents: List[str],
        initial_input: Dict[str, Any],
        llm_client=None
    ) -> Dict[str, Any]:
        """
        运行 Agent 工作流
        
        Args:
            workflow_id: 工作流 ID
            agents: Agent 名称列表（按执行顺序）
            initial_input: 初始输入数据
            llm_client: LLM 客户端
        
        Returns:
            工作流执行结果
        """
        context = AgentContext(
            workflow_id=workflow_id,
            input_data=initial_input,
            artifacts={}
        )
        
        results = {}
        
        for agent_name in agents:
            print(f"\n{'='*60}")
            print(f"🤖 执行 Agent: {agent_name}")
            print('='*60)
            
            start_time = datetime.now()
            
            try:
                # 获取 Agent 实例
                agent = self.registry.get(agent_name, llm_client=llm_client)
                
                # 验证输入
                if not agent.validate_input(context):
                    print(f"⚠️ 输入验证失败，跳过 {agent_name}")
                    results[agent_name] = AgentResult(
                        success=False,
                        error="输入验证失败",
                        status=AgentStatus.SKIPPED
                    )
                    continue
                
                # 执行钩子
                self.registry.execute_hooks("before_execute", agent, context)
                
                # 执行 Agent
                result = agent.execute(context)
                
                # 保存产物
                if result.success and agent.output_artifact:
                    context.set_artifact(agent.output_artifact, result.output)
                
                # 执行钩子
                self.registry.execute_hooks("after_execute", agent, context, result)
                
                # 记录执行历史
                execution_time = (datetime.now() - start_time).total_seconds()
                result.execution_time = execution_time
                
                results[agent_name] = result
                
                # 记录历史
                self.execution_history.append({
                    "workflow_id": workflow_id,
                    "agent": agent_name,
                    "success": result.success,
                    "execution_time": execution_time,
                    "timestamp": start_time.isoformat()
                })
                
                # 如果是校验型 Agent 且校验失败，询问是否继续
                if not result.success and agent.agent_type == AgentType.VALIDATOR:
                    print(f"❌ Agent {agent_name} 执行失败: {result.error}")
                    # 可以添加人工干预逻辑
                
            except Exception as e:
                error_result = AgentResult(
                    success=False,
                    error=str(e),
                    status=AgentStatus.FAILED
                )
                results[agent_name] = error_result
                self.registry.execute_hooks("on_error", agent_name, e, context)
                
                print(f"❌ Agent {agent_name} 执行异常: {e}")
        
        # 返回最终结果
        return {
            "workflow_id": workflow_id,
            "artifacts": context.artifacts,
            "results": {name: {
                "success": r.success,
                "score": r.score,
                "error": r.error,
                "execution_time": r.execution_time
            } for name, r in results.items()},
            "execution_history": self.execution_history
        }


class PluginLoader:
    """插件加载器"""
    
    @staticmethod
    def load_from_directory(plugin_dir: str):
        """从目录加载插件"""
        plugin_path = Path(plugin_dir)
        if not plugin_path.exists():
            print(f"⚠️ 插件目录不存在: {plugin_dir}")
            return
        
        for file_path in plugin_path.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            
            try:
                # 动态导入模块
                module_name = file_path.stem
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 查找并注册 Agent 类
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and 
                        issubclass(obj, BaseAgent) and 
                        obj != BaseAgent):
                        registry.register_class(obj)
                        
            except Exception as e:
                print(f"⚠️ 加载插件失败 {file_path.name}: {e}")
    
    @staticmethod
    def load_from_config(config_path: str):
        """从配置文件加载插件"""
        config_file = Path(config_path)
        if not config_file.exists():
            return
        
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        for plugin_config in config.get("plugins", []):
            module_path = plugin_config.get("module")
            if module_path:
                try:
                    module = importlib.import_module(module_path)
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            issubclass(obj, BaseAgent) and 
                            obj != BaseAgent):
                            registry.register_class(obj)
                except Exception as e:
                    print(f"⚠️ 加载插件模块失败 {module_path}: {e}")


# ============================================================
# 内置 Agent 实现
# ============================================================

@registry.register
class RequirementAgent(BaseAgent):
    """需求整理 Agent"""
    
    name = "requirement"
    description = "将用户需求整理为结构化格式"
    agent_type = AgentType.GENERATOR
    input_artifacts = []
    output_artifact = "requirement"
    
    def execute(self, context: AgentContext) -> AgentResult:
        user_input = context.input_data.get("user_input", "")
        
        if self.llm_client:
            # 调用 LLM
            system_prompt = "你是一个产品经理助手，整理用户需求为结构化格式。"
            prompt = f"整理以下需求为 JSON 格式：\n{user_input}"
            try:
                response = self.llm_client(prompt, system_prompt)
                # 解析 JSON
                if "```json" in response:
                    json_str = response.split("```json")[1].split("```")[0].strip()
                else:
                    json_str = response.strip()
                requirement = json.loads(json_str)
            except Exception as e:
                requirement = {"title": "需求", "description": user_input, "error": str(e)}
        else:
            # Mock 响应
            requirement = {
                "title": "网页计算器",
                "description": user_input,
                "user_story": "As a user, I want to use a calculator",
                "acceptance_criteria": ["支持加减乘除", "显示结果"],
                "priority": "P1"
            }
        
        return AgentResult(
            success=True,
            output=requirement,
            score=0.85,
            metadata={"source": "llm" if self.llm_client else "mock"}
        )


@registry.register
class PRDGenerationAgent(BaseAgent):
    """PRD 生成 Agent"""
    
    name = "prd_generation"
    description = "根据需求生成 PRD 文档"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["requirement"]
    output_artifact = "prd"
    
    def execute(self, context: AgentContext) -> AgentResult:
        requirement = context.get_artifact("requirement")
        
        if self.llm_client:
            system_prompt = "你是一个资深产品经理，生成标准 PRD 文档。"
            prompt = f"根据以下需求生成 PRD：\n{json.dumps(requirement, ensure_ascii=False)}"
            prd_content = self.llm_client(prompt, system_prompt)
        else:
            prd_content = f"# PRD: {requirement.get('title', '未命名')}\n\n## 描述\n{requirement.get('description', '')}"
        
        return AgentResult(
            success=True,
            output=prd_content,
            score=0.80,
            metadata={"char_count": len(prd_content)}
        )


@registry.register
class PRDValidationAgent(BaseAgent):
    """PRD 校验 Agent"""
    
    name = "prd_validation"
    description = "校验 PRD 文档质量"
    agent_type = AgentType.VALIDATOR
    input_artifacts = ["requirement", "prd"]
    output_artifact = "prd_validation"
    
    def execute(self, context: AgentContext) -> AgentResult:
        requirement = context.get_artifact("requirement")
        prd = context.get_artifact("prd")
        
        # 基础校验规则
        checks = {
            "completeness": len(prd) > 100,
            "has_sections": "##" in prd or "#" in prd,
            "has_requirements": "需求" in prd or "功能" in prd
        }
        
        score = sum(checks.values()) / len(checks) * 100
        passed = score >= 60
        
        return AgentResult(
            success=passed,
            output={
                "passed": passed,
                "score": score,
                "checks": checks,
                "suggestions": [] if passed else ["建议补充更多内容"]
            },
            score=score / 100,
            status=AgentStatus.SUCCESS if passed else AgentStatus.FAILED
        )


@registry.register
class DesignGenerationAgent(BaseAgent):
    """技术设计生成 Agent"""
    
    name = "design_generation"
    description = "根据 PRD 生成技术设计方案"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["prd"]
    output_artifact = "design"
    
    def execute(self, context: AgentContext) -> AgentResult:
        prd = context.get_artifact("prd")
        
        if self.llm_client:
            system_prompt = "你是一个技术架构师，生成技术设计方案。"
            prompt = f"根据以下 PRD 生成技术设计：\n{prd[:2000]}"
            design_content = self.llm_client(prompt, system_prompt)
        else:
            design_content = f"# 技术设计\n\n基于 PRD 的设计方案..."
        
        return AgentResult(
            success=True,
            output=design_content,
            score=0.75,
            metadata={"char_count": len(design_content)}
        )


@registry.register
class CodeGenerationAgent(BaseAgent):
    """代码生成 Agent"""
    
    name = "code_generation"
    description = "根据设计生成代码"
    agent_type = AgentType.GENERATOR
    input_artifacts = ["design", "prd"]
    output_artifact = "code"
    
    def execute(self, context: AgentContext) -> AgentResult:
        design = context.get_artifact("design")
        
        if self.llm_client:
            system_prompt = "你是一个全栈工程师，生成代码实现。"
            prompt = f"根据以下设计生成代码：\n{design}"
            code_response = self.llm_client(prompt, system_prompt)
        else:
            code_response = {
                "files": [{"path": "main.py", "content": "# 代码"}],
                "instructions": "运行 main.py"
            }
        
        return AgentResult(
            success=True,
            output=code_response,
            score=0.70,
            metadata={"files_count": 1}
        )


# ============================================================
# 导出
# ============================================================

__all__ = [
    "BaseAgent",
    "AgentContext",
    "AgentResult",
    "AgentType",
    "AgentStatus",
    "AgentPluginRegistry",
    "AgentOrchestrator",
    "PluginLoader",
    "registry",
    "global_registry"
]

global_registry = registry
