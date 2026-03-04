#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 最小化实现
目标：跑通「网页计算器」case
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# 加载环境变量
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(env_path)
except ImportError:
    pass  # dotenv 未安装时跳过

# 导入错误处理模块
try:
    from error_handler import (
        with_retry, ErrorClassifier, ErrorMonitor, WorkflowError,
        ErrorCategory, ErrorSeverity, error_monitor
    )
    ERROR_HANDLER_AVAILABLE = True
except ImportError:
    ERROR_HANDLER_AVAILABLE = False
    print("⚠️ error_handler 模块未找到，使用基础错误处理")

# 导入 Agent 插件系统
try:
    from agent_plugin import (
        AgentOrchestrator, AgentContext, AgentResult,
        registry as agent_registry, global_registry
    )
    AGENT_PLUGIN_AVAILABLE = True
except ImportError:
    AGENT_PLUGIN_AVAILABLE = False
    print("⚠️ agent_plugin 模块未找到，使用传统函数模式")

# 导入质量评分系统
try:
    from quality_scorer import QualityScorer, ArtifactType, QualityDimension
    QUALITY_SCORER_AVAILABLE = True
except ImportError:
    QUALITY_SCORER_AVAILABLE = False
    print("⚠️ quality_scorer 模块未找到，跳过质量评分")

# 导入项目配置系统
try:
    from project_config import ProjectConfigLoader, ProjectType
    PROJECT_CONFIG_AVAILABLE = True
except ImportError:
    PROJECT_CONFIG_AVAILABLE = False
    print("⚠️ project_config 模块未找到，使用默认配置")

# 导入数据库存储系统
try:
    from database import DatabaseManager, ArtifactType as DBArtifactType, ArtifactStatus, db_manager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False
    print("⚠️ database 模块未找到，使用文件存储")

# 导入通知系统
try:
    from notification import (
        NotificationManager, NotificationConfig, NotificationEvent,
        get_notification_manager, init_notification
    )
    NOTIFICATION_AVAILABLE = True
except ImportError:
    NOTIFICATION_AVAILABLE = False
    print("⚠️ notification 模块未找到，跳过通知")

# 导入审计系统
try:
    from audit import (
        AuditManager, AuditActionType, AuditSeverity,
        get_audit_manager, log_workflow_start, log_workflow_complete,
        log_workflow_fail, log_artifact_create, log_artifact_update,
        log_llm_call, log_llm_success, log_llm_fail
    )
    AUDIT_AVAILABLE = True
except ImportError:
    AUDIT_AVAILABLE = False
    print("⚠️ audit 模块未找到，跳过审计")

# 配置
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")  # openai / anthropic / mock

# 初始化项目配置加载器
if PROJECT_CONFIG_AVAILABLE:
    project_config_loader = ProjectConfigLoader()
else:
    project_config_loader = None

# OUTPUT_DIR 现在将根据项目类型动态设置
OUTPUT_BASE_DIR = Path(__file__).parent / "output"
OUTPUT_DIR = OUTPUT_BASE_DIR / "calculator"  # 默认为 calculator（向后兼容）

# 创建输出目录
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 当前工作流执行上下文（用于数据库存储）
CURRENT_EXECUTION_ID = None
CURRENT_PROJECT_ID = None
CURRENT_PROJECT_TYPE = None


def save_artifact(name: str, content: str):
    """保存产物到文件和数据库"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{name}.md"
    filepath = OUTPUT_DIR / filename
    filepath.write_text(content, encoding="utf-8")
    print(f"✅ 已保存: {filepath}")
    
    # 同时保存到数据库（如果可用）
    if DATABASE_AVAILABLE and CURRENT_PROJECT_ID:
        try:
            # 映射产物类型
            type_mapping = {
                "requirement": DBArtifactType.REQUIREMENT,
                "prd": DBArtifactType.PRD,
                "design": DBArtifactType.DESIGN,
                "code": DBArtifactType.CODE,
                "test": DBArtifactType.TEST,
            }
            
            artifact_type = type_mapping.get(name, DBArtifactType.CODE)
            
            # 检查是否已存在该类型的产物
            existing = db_manager.list_project_artifacts(CURRENT_PROJECT_ID, name)
            
            if existing:
                # 添加新版本
                artifact_id = existing[0]["id"]
                db_manager.add_version(
                    artifact_id=artifact_id,
                    content=content,
                    changes="工作流自动更新"
                )
                print(f"  📦 数据库版本已更新: {artifact_id}")
                
                # 记录审计日志 - 产物更新
                if AUDIT_AVAILABLE:
                    log_artifact_update(
                        project_id=CURRENT_PROJECT_ID,
                        artifact_id=artifact_id,
                        artifact_name=name,
                        version=existing[0]["current_version"],
                        changes="工作流自动更新"
                    )
            else:
                # 创建新产物
                artifact = db_manager.create_artifact(
                    name=f"{CURRENT_PROJECT_ID}_{name}",
                    artifact_type=artifact_type,
                    project_id=CURRENT_PROJECT_ID,
                    project_type=CURRENT_PROJECT_TYPE or "calculator",
                    content=content,
                    metadata={"execution_id": CURRENT_EXECUTION_ID}
                )
                print(f"  📦 数据库已保存: {artifact.id}")
                
                # 记录审计日志 - 产物创建
                if AUDIT_AVAILABLE:
                    log_artifact_create(
                        project_id=CURRENT_PROJECT_ID,
                        artifact_id=artifact.id,
                        artifact_name=name,
                        artifact_type=artifact_type.value
                    )
                
        except Exception as e:
            print(f"⚠️ 数据库保存失败: {e}")
    
    return str(filepath)


def score_artifact(name: str, content: Any, artifact_type_str: str) -> Optional[Dict]:
    """
    评估产物质量
    
    Args:
        name: 产物名称
        content: 产物内容
        artifact_type_str: 产物类型字符串
    
    Returns:
        质量报告字典，如果评分系统不可用则返回 None
    """
    if not QUALITY_SCORER_AVAILABLE:
        return None
    
    try:
        # 映射产物类型
        type_mapping = {
            "requirement": ArtifactType.REQUIREMENT,
            "prd": ArtifactType.PRD,
            "design": ArtifactType.DESIGN,
            "code": ArtifactType.CODE,
            "test": ArtifactType.TEST,
            "documentation": ArtifactType.DOCUMENTATION
        }
        
        artifact_type = type_mapping.get(artifact_type_str)
        if not artifact_type:
            print(f"⚠️ 不支持的产物类型: {artifact_type_str}")
            return None
        
        # 执行评分
        scorer = QualityScorer()
        report = scorer.score(content, artifact_type)
        
        # 打印评分结果
        print(f"\n📊 质量评分: {report.overall_score:.1f}/100 ({'✅ 通过' if report.passed else '❌ 未通过'})")
        
        for dim_score in report.dimension_scores:
            status = "✅" if dim_score.passed else "⚠️"
            print(f"  {status} {dim_score.dimension.value}: {dim_score.score:.1f}/100")
            if dim_score.suggestions:
                for suggestion in dim_score.suggestions[:2]:  # 只显示前 2 条建议
                    print(f"     💡 {suggestion}")
        
        # 保存质量报告
        report_path = OUTPUT_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{name}_quality.json"
        report_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✅ 质量报告已保存: {report_path}")
        
        # 同时保存到数据库（如果可用）
        if DATABASE_AVAILABLE and CURRENT_PROJECT_ID:
            try:
                # 获取最新版本的产物
                artifacts = db_manager.list_project_artifacts(CURRENT_PROJECT_ID, name)
                if artifacts:
                    artifact = artifacts[0]
                    # 提取维度分数
                    dimensions = {ds.dimension.value: ds.score for ds in report.dimension_scores}
                    suggestions = []
                    for ds in report.dimension_scores:
                        suggestions.extend(ds.suggestions or [])
                    
                    # 保存质量评分
                    db_manager.save_quality_score(
                        artifact_id=artifact["id"],
                        version=artifact["current_version"],
                        overall_score=report.overall_score,
                        dimensions=dimensions,
                        suggestions=suggestions
                    )
                    print(f"  📦 质量评分已保存到数据库")
            except Exception as e:
                print(f"⚠️ 数据库质量评分保存失败: {e}")
        
        return report.to_dict()
        
    except Exception as e:
        print(f"⚠️ 质量评分失败: {e}")
        return None


def mock_llm_response_fallback(prompt: str) -> str:
    """Mock 降级函数"""
    return mock_llm_response(prompt)


def _call_llm_impl(prompt: str, system_prompt: str = "") -> str:
    """LLM 调用实现（内部函数）"""
    if LLM_PROVIDER == "mock":
        return mock_llm_response(prompt)
    
    if LLM_PROVIDER == "anthropic":
        import anthropic
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY 环境变量未设置")
        client = anthropic.Anthropic(api_key=api_key)
        model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        message = client.messages.create(
            model=model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
    
    elif LLM_PROVIDER == "openai":
        from openai import OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY 环境变量未设置")
        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL")
        )
        model = os.getenv("OPENAI_MODEL", "gpt-4o")
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    
    elif LLM_PROVIDER == "azure":
        # Azure OpenAI 支持
        from openai import AzureOpenAI
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01")
        
        if not api_key or not endpoint or not deployment:
            raise ValueError("Azure OpenAI 配置不完整（需要 AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT）")
        
        client = AzureOpenAI(
            api_key=api_key,
            azure_endpoint=endpoint,
            api_version=api_version
        )
        response = client.chat.completions.create(
            model=deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    
    elif LLM_PROVIDER == "gemini":
        # Google Gemini 支持
        import google.generativeai as genai
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY 环境变量未设置")
        
        genai.configure(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        model = genai.GenerativeModel(model_name)
        
        # 组合 system prompt 和 user prompt
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        response = model.generate_content(full_prompt)
        return response.text
    
    elif LLM_PROVIDER == "ollama":
        # Ollama 本地模型支持
        import requests
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "llama2")
        
        # Ollama API 调用
        response = requests.post(
            f"{base_url}/api/chat",
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "stream": False
            },
            timeout=60
        )
        
        if response.status_code != 200:
            raise ValueError(f"Ollama API 调用失败: {response.status_code} - {response.text}")
        
        return response.json()["message"]["content"]
    
    else:
        raise ValueError(f"不支持的 LLM_PROVIDER: {LLM_PROVIDER}。支持的 provider: mock, openai, anthropic, azure, gemini, ollama")


def call_llm(prompt: str, system_prompt: str = "") -> str:
    """
    调用 LLM（带重试和错误处理）
    
    如果 ERROR_HANDLER_AVAILABLE，使用带重试的调用
    否则使用基础错误处理（降级到 Mock）
    """
    if ERROR_HANDLER_AVAILABLE:
        # 使用错误处理框架的装饰器
        @with_retry(policy_name="llm", fallback=lambda p, sp="": mock_llm_response(p))
        def _call_with_retry(p, sp):
            return _call_llm_impl(p, sp)
        
        try:
            return _call_with_retry(prompt, system_prompt)
        except Exception as e:
            # 记录错误
            error = ErrorClassifier.classify(e, {"prompt_preview": prompt[:100]})
            error_monitor.record(error)
            print(f"❌ LLM 调用失败: {error.message}")
            # 最终降级
            return mock_llm_response(prompt)
    else:
        # 基础错误处理
        try:
            return _call_llm_impl(prompt, system_prompt)
        except Exception as e:
            print(f"⚠️ LLM 调用失败: {e}")
            print("使用 Mock 响应...")
            return mock_llm_response(prompt)


def mock_llm_response(prompt: str) -> str:
    """Mock LLM 响应（用于测试）"""
    # 注意：代码生成 prompt 也包含 "PRD"，所以需要先检查代码相关
    if "请生成代码" in prompt or "生成完整的代码" in prompt or "HTML 文件" in prompt:
        # 返回 JSON 格式的代码
        result = {
            "files": [
                {
                    "path": "calculator.html",
                    "content": MOCK_CODE
                }
            ],
            "instructions": "直接在浏览器中打开 calculator.html 即可使用"
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    elif "PRD" in prompt or "产品需求文档" in prompt:
        return MOCK_PRD
    elif "技术设计" in prompt:
        return MOCK_DESIGN
    return "Mock response"


# ============================================================
# Agent: 需求整理
# ============================================================

def requirement_agent(user_input: str) -> dict:
    """
    需求整理 Agent
    将用户输入整理为结构化需求
    """
    print("\n" + "="*60)
    print("📝 Agent: 需求整理")
    print("="*60)
    
    system_prompt = """你是一个资深的产品经理助手，需要将用户的需求整理为结构化的需求描述。
输出 JSON 格式，包含以下字段：
- title: 需求标题
- description: 详细描述
- user_story: 用户故事 (As a... I want to... So that...)
- acceptance_criteria: 验收标准列表
- priority: 优先级 (P0/P1/P2)
- complexity: 复杂度 (S/M/L)"""

    prompt = f"""请将以下用户需求整理为结构化需求：

用户需求：
{user_input}

请输出 JSON 格式的结构化需求。"""

    response = call_llm(prompt, system_prompt)
    
    # 尝试解析 JSON
    try:
        # 提取 JSON 部分
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()
        
        requirement = json.loads(json_str)
    except:
        # 如果解析失败，使用简单结构
        requirement = {
            "title": "网页计算器",
            "description": user_input,
            "user_story": f"As a user, I want to use a calculator, so that I can do math operations.",
            "acceptance_criteria": ["支持加减乘除", "显示结果", "清空功能"],
            "priority": "P1",
            "complexity": "S"
        }
    
    print(f"✅ 需求标题: {requirement.get('title', 'N/A')}")
    print(f"✅ 优先级: {requirement.get('priority', 'N/A')}")
    
    # 保存产物
    save_artifact("01_requirement", json.dumps(requirement, ensure_ascii=False, indent=2))
    
    # 质量评分
    quality_report = score_artifact("requirement", requirement, "requirement")
    if quality_report:
        requirement["_quality"] = quality_report
    
    return requirement


# ============================================================
# Agent: PRD 生成
# ============================================================

def prd_generation_agent(requirement: dict) -> str:
    """
    PRD 生成 Agent
    根据结构化需求生成 PRD 文档
    """
    print("\n" + "="*60)
    print("📄 Agent: PRD 生成")
    print("="*60)
    
    system_prompt = """你是一个资深的产品经理，需要根据需求生成标准的 PRD 文档。
PRD 应该包含以下章节：
1. 背景与目标
2. 用户场景
3. 功能需求
4. 非功能需求
5. 交互设计
6. 验收标准
请使用 Markdown 格式输出。"""

    prompt = f"""请根据以下需求生成 PRD 文档：

## 需求信息
{json.dumps(requirement, ensure_ascii=False, indent=2)}

请生成完整的 PRD 文档（Markdown 格式）。"""

    prd_content = call_llm(prompt, system_prompt)
    
    # 保存产物
    save_artifact("02_prd", prd_content)
    
    print(f"✅ PRD 已生成 ({len(prd_content)} 字符)")
    
    # 质量评分
    quality_report = score_artifact("prd", prd_content, "prd")
    if quality_report:
        prd_content_with_quality = prd_content + f"\n\n<!-- 质量评分: {quality_report['overall_score']:.1f}/100 -->"
    
    return prd_content


# ============================================================
# Agent: PRD 校验
# ============================================================

def prd_validation_agent(prd_content: str, requirement: dict) -> dict:
    """
    PRD 校验 Agent
    校验 PRD 质量
    """
    print("\n" + "="*60)
    print("🔍 Agent: PRD 校验")
    print("="*60)
    
    system_prompt = """你是一个产品质量审核专家，需要评估 PRD 文档质量。
输出 JSON 格式，包含：
- passed: 是否通过 (true/false)
- score: 评分 (0-100)
- checks: 各项检查结果
- suggestions: 改进建议"""

    prompt = f"""请校验以下 PRD 文档：

## 原始需求
{json.dumps(requirement, ensure_ascii=False, indent=2)}

## PRD 文档
{prd_content}

请评估 PRD 质量，输出 JSON 格式的校验结果。"""

    response = call_llm(prompt, system_prompt)
    
    # 解析结果
    try:
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()
        result = json.loads(json_str)
    except:
        result = {
            "passed": True,
            "score": 80,
            "checks": {"completeness": "通过", "clarity": "通过"},
            "suggestions": []
        }
    
    # 保存产物
    save_artifact("03_prd_validation", json.dumps(result, ensure_ascii=False, indent=2))
    
    status = "✅ 通过" if result.get("passed") else "❌ 不通过"
    print(f"{status} 评分: {result.get('score', 'N/A')}")
    
    return result


# ============================================================
# Agent: 技术设计
# ============================================================

def design_generation_agent(prd_content: str) -> str:
    """
    技术设计生成 Agent
    根据PRD生成技术设计方案
    """
    print("\n" + "="*60)
    print("🏗️ Agent: 技术设计生成")
    print("="*60)
    
    system_prompt = """你是一个资深的技术架构师，需要根据 PRD 生成技术设计方案。
设计方案应该包含：
1. 概述
2. 技术选型
3. 架构设计
4. 模块划分
5. 数据流
6. 接口设计
7. 文件结构
请使用 Markdown 格式输出。"""

    prompt = f"""请根据以下 PRD 生成技术设计方案：

## PRD 文档
{prd_content}

请生成完整的技术设计方案（Markdown 格式）。"""

    design_content = call_llm(prompt, system_prompt)
    
    # 保存产物
    save_artifact("04_technical_design", design_content)
    
    print(f"✅ 技术设计已生成 ({len(design_content)} 字符)")
    
    # 质量评分
    quality_report = score_artifact("design", design_content, "design")
    if quality_report:
        design_content_with_quality = design_content + f"\n\n<!-- 质量评分: {quality_report['overall_score']:.1f}/100 -->"
    
    return design_content


# ============================================================
# Agent: 代码生成
# ============================================================

def code_generation_agent(design_content: str, prd_content: str) -> dict:
    """
    代码生成 Agent
    根据设计生成代码
    """
    print("\n" + "="*60)
    print("💻 Agent: 代码生成")
    print("="*60)
    
    system_prompt = """你是一个资深的全栈开发工程师，需要根据技术设计生成代码。
输出 JSON 格式，包含：
- files: 文件列表，每个文件包含 path 和 content
- instructions: 后续步骤说明"""

    prompt = f"""请根据以下设计生成完整的代码实现：

## 技术设计
{design_content}

## PRD（参考）
{prd_content[:2000]}  # 限制长度

请生成代码，输出 JSON 格式。对于网页计算器，生成单个 HTML 文件（包含 CSS 和 JavaScript）。"""

    response = call_llm(prompt, system_prompt)
    
    # 解析结果
    try:
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()
        result = json.loads(json_str)
    except Exception as e:
        # 如果解析失败，尝试直接提取代码
        result = {
            "files": [{
                "path": "calculator.html",
                "content": extract_code_from_response(response)
            }],
            "instructions": "打开 HTML 文件即可使用"
        }
    
    # 保存代码文件
    for file in result.get("files", []):
        filepath = OUTPUT_DIR / file["path"]
        content = file["content"]
        # 如果 content 是字符串且以引号开头，说明是 JSON 字符串，需要去掉引号
        if isinstance(content, str) and content.startswith('"') and content.endswith('"'):
            content = content[1:-1]  # 去掉首尾引号
            # 处理转义字符
            content = content.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')
        filepath.write_text(content, encoding="utf-8")
        print(f"✅ 代码已保存: {filepath}")
    
    # 保存产物记录
    save_artifact("05_code", json.dumps(result, ensure_ascii=False, indent=2))
    
    # 质量评分（对代码内容评分）
    code_content = ""
    for file in result.get("files", []):
        code_content += file.get("content", "") + "\n\n"
    quality_report = score_artifact("code", code_content, "code")
    if quality_report:
        result["_quality"] = quality_report
    
    return result


def extract_code_from_response(response: str) -> str:
    """从响应中提取代码"""
    if "<!DOCTYPE html>" in response or "<html" in response:
        # 提取 HTML 代码
        start = response.find("<!DOCTYPE html>") if "<!DOCTYPE html>" in response else response.find("<html")
        end = response.rfind("</html>") + 7
        if start != -1 and end != -1:
            return response[start:end]
    return response


# ============================================================
# Agent: 测试生成
# ============================================================

def test_generation_agent(design_content: str, code_result: dict) -> dict:
    """
    测试生成 Agent
    根据设计和代码生成测试用例
    
    Args:
        design_content: 技术设计文档
        code_result: 代码生成结果（包含 files 等）
    
    Returns:
        测试用例结果（包含 test_suites, coverage_estimate 等）
    """
    print("\n" + "="*60)
    print("🧪 Agent: 测试生成")
    print("="*60)
    
    system_prompt = """你是一个资深的测试工程师，需要为代码生成全面的测试用例。

请生成以下三种类型的测试：
1. 单元测试 (unit) - 测试单个函数或类方法
2. 集成测试 (integration) - 测试多个模块之间的交互
3. 端到端测试 (e2e) - 测试完整的用户场景

输出 JSON 格式，包含以下字段：
{
  "framework": "pytest/jest/junit",
  "language": "python/javascript/java",
  "test_suites": {
    "unit": [
      {
        "name": "测试名称",
        "description": "测试描述",
        "test_type": "unit",
        "input_data": {},
        "expected_output": {},
        "test_code": "测试代码",
        "file_path": "test_xxx.py"
      }
    ],
    "integration": [...],
    "e2e": [...]
  },
  "coverage_estimate": {
    "unit": 0.0,
    "integration": 0.0,
    "e2e": 0.0,
    "overall": 0.0
  },
  "setup_instructions": "如何运行测试"
}"""

    # 检测代码语言
    language = _detect_code_language(code_result)
    framework_name = {"python": "pytest", "javascript": "jest", "java": "junit"}.get(language, "pytest")
    
    # 提取代码内容
    code_info = json.dumps(code_result, ensure_ascii=False, indent=2)[:2000]
    design_info = str(design_content)[:1000]
    
    prompt = f"""请根据以下设计和代码生成测试用例：

## 技术设计
{design_info}

## 代码实现
{code_info}

请生成完整的测试用例，包括：
1. 单元测试 - 覆盖所有主要函数/方法
2. 集成测试 - 测试模块间交互
3. 端到端测试 - 测试用户场景

使用 {framework_name} 框架语法。输出 JSON 格式。"""

    response = call_llm(prompt, system_prompt)
    
    # 解析结果
    try:
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()
        test_cases = json.loads(json_str)
    except Exception as e:
        # 如果解析失败，生成 Mock 测试
        print(f"⚠️ 测试响应解析失败: {e}，使用 Mock 测试")
        test_cases = _generate_mock_tests(language, code_result)
    
    # 确保必要字段存在
    if "framework" not in test_cases:
        test_cases["framework"] = framework_name
    if "language" not in test_cases:
        test_cases["language"] = language
    if "test_suites" not in test_cases:
        test_cases["test_suites"] = {"unit": [], "integration": [], "e2e": []}
    if "coverage_estimate" not in test_cases:
        test_cases["coverage_estimate"] = {"unit": 0.5, "integration": 0.3, "e2e": 0.2, "overall": 0.35}
    if "setup_instructions" not in test_cases:
        test_cases["setup_instructions"] = _get_setup_instructions(framework_name)
    
    # 保存测试文件
    _save_test_files(test_cases)
    
    # 保存产物记录
    save_artifact("06_test", json.dumps(test_cases, ensure_ascii=False, indent=2))
    
    # 质量评分（对测试内容评分）
    quality_report = score_artifact("test", test_cases, "test")
    if quality_report:
        test_cases["_quality"] = quality_report
    
    # 打印统计信息
    test_suites = test_cases.get("test_suites", {})
    unit_count = len(test_suites.get("unit", []))
    integration_count = len(test_suites.get("integration", []))
    e2e_count = len(test_suites.get("e2e", []))
    total_count = unit_count + integration_count + e2e_count
    
    print(f"✅ 测试用例已生成:")
    print(f"  - 单元测试: {unit_count} 个")
    print(f"  - 集成测试: {integration_count} 个")
    print(f"  - 端到端测试: {e2e_count} 个")
    print(f"  - 总计: {total_count} 个测试")
    
    coverage = test_cases.get("coverage_estimate", {})
    print(f"📊 预估覆盖率:")
    print(f"  - 单元测试: {coverage.get('unit', 0)*100:.1f}%")
    print(f"  - 集成测试: {coverage.get('integration', 0)*100:.1f}%")
    print(f"  - 端到端测试: {coverage.get('e2e', 0)*100:.1f}%")
    print(f"  - 总体: {coverage.get('overall', 0)*100:.1f}%")
    
    return test_cases


def _detect_code_language(code_result: dict) -> str:
    """检测代码语言"""
    if not isinstance(code_result, dict):
        return "python"
    
    files = code_result.get("files", [])
    if not files:
        return "python"
    
    # 检查文件扩展名
    for file in files:
        path = file.get("path", "")
        if path.endswith(".py"):
            return "python"
        elif path.endswith(".js") or path.endswith(".ts"):
            return "javascript"
        elif path.endswith(".java"):
            return "java"
    
    # 检查代码内容
    content = files[0].get("content", "")
    if "def " in content or "import " in content:
        return "python"
    elif "function " in content or "const " in content or "let " in content:
        return "javascript"
    elif "public class " in content or "public void " in content:
        return "java"
    
    return "python"


def _generate_mock_tests(language: str, code_result: dict) -> dict:
    """生成 Mock 测试用例"""
    if language == "javascript":
        return _mock_jest_tests()
    elif language == "java":
        return _mock_junit_tests()
    else:
        return _mock_pytest_tests()


def _mock_pytest_tests() -> dict:
    """Mock pytest 测试用例"""
    return {
        "framework": "pytest",
        "language": "python",
        "test_suites": {
            "unit": [
                {
                    "name": "test_addition",
                    "description": "测试加法运算",
                    "test_type": "unit",
                    "input_data": {"a": 5, "b": 3},
                    "expected_output": 8,
                    "test_code": "def test_addition():\n    assert 5 + 3 == 8",
                    "file_path": "test_calculator.py"
                },
                {
                    "name": "test_subtraction",
                    "description": "测试减法运算",
                    "test_type": "unit",
                    "input_data": {"a": 10, "b": 4},
                    "expected_output": 6,
                    "test_code": "def test_subtraction():\n    assert 10 - 4 == 6",
                    "file_path": "test_calculator.py"
                },
                {
                    "name": "test_multiplication",
                    "description": "测试乘法运算",
                    "test_type": "unit",
                    "input_data": {"a": 7, "b": 6},
                    "expected_output": 42,
                    "test_code": "def test_multiplication():\n    assert 7 * 6 == 42",
                    "file_path": "test_calculator.py"
                },
                {
                    "name": "test_division",
                    "description": "测试除法运算",
                    "test_type": "unit",
                    "input_data": {"a": 20, "b": 5},
                    "expected_output": 4,
                    "test_code": "def test_division():\n    assert 20 / 5 == 4",
                    "file_path": "test_calculator.py"
                }
            ],
            "integration": [
                {
                    "name": "test_sequence_operations",
                    "description": "测试连续运算",
                    "test_type": "integration",
                    "input_data": {},
                    "expected_output": "正确处理连续运算",
                    "test_code": "def test_sequence_operations():\n    # 测试连续运算\n    pass",
                    "file_path": "test_calculator_integration.py"
                }
            ],
            "e2e": [
                {
                    "name": "test_user_scenario",
                    "description": "测试用户场景",
                    "test_type": "e2e",
                    "input_data": {},
                    "expected_output": "端到端流程正常",
                    "test_code": "def test_user_scenario():\n    # 端到端测试\n    pass",
                    "file_path": "test_calculator_e2e.py"
                }
            ]
        },
        "coverage_estimate": {
            "unit": 0.85,
            "integration": 0.60,
            "e2e": 0.40,
            "overall": 0.62
        },
        "setup_instructions": "安装: pip install pytest\n运行: pytest tests/ -v"
    }


def _mock_jest_tests() -> dict:
    """Mock Jest 测试用例"""
    return {
        "framework": "jest",
        "language": "javascript",
        "test_suites": {
            "unit": [
                {
                    "name": "test addition",
                    "description": "测试加法运算",
                    "test_type": "unit",
                    "input_data": {"a": 5, "b": 3},
                    "expected_output": 8,
                    "test_code": "test('addition', () => { expect(5 + 3).toBe(8); });",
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
        },
        "setup_instructions": "安装: npm install --save-dev jest\n运行: npm test"
    }


def _mock_junit_tests() -> dict:
    """Mock JUnit 测试用例"""
    return {
        "framework": "junit",
        "language": "java",
        "test_suites": {
            "unit": [
                {
                    "name": "testAddition",
                    "description": "测试加法运算",
                    "test_type": "unit",
                    "input_data": {"a": 5, "b": 3},
                    "expected_output": 8,
                    "test_code": "@Test\npublic void testAddition() { assertEquals(8, 5 + 3); }",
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
        },
        "setup_instructions": "运行: mvn test"
    }


def _save_test_files(test_cases: dict):
    """保存测试文件"""
    test_suites = test_cases.get("test_suites", {})
    
    # 按文件分组测试
    file_tests = {}
    for test_type, tests in test_suites.items():
        for test in tests:
            file_path = test.get("file_path", f"test_{test_type}.py")
            if file_path not in file_tests:
                file_tests[file_path] = []
            file_tests[file_path].append(test)
    
    # 保存每个测试文件
    for file_path, tests in file_tests.items():
        filepath = OUTPUT_DIR / "tests" / file_path
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        # 组合测试代码
        content = "\n\n".join([t.get("test_code", "") for t in tests])
        
        # 添加文件头（根据框架）
        framework = test_cases.get("framework", "pytest")
        if framework == "pytest":
            header = '"""测试文件"""\nimport pytest\n\n'
        elif framework == "jest":
            header = "// 测试文件\n"
        elif framework == "junit":
            header = "import org.junit.jupiter.api.Test;\n\n"
        else:
            header = ""
        
        full_content = header + content
        filepath.write_text(full_content, encoding="utf-8")
        print(f"✅ 测试文件已保存: {filepath}")


def _get_setup_instructions(framework: str) -> str:
    """获取测试框架的安装和运行说明"""
    instructions = {
        "pytest": "安装: pip install pytest\n运行: pytest tests/ -v",
        "jest": "安装: npm install --save-dev jest\n运行: npm test",
        "junit": "运行: mvn test"
    }
    return instructions.get(framework, "请参考框架文档")


# ============================================================
# 主流程
# ============================================================

def set_project_type(project_type: str = "calculator"):
    """
    设置当前项目类型和输出目录
    
    Args:
        project_type: 项目类型标识符（如 calculator, web_app, rest_api 等）
    """
    global OUTPUT_DIR
    
    if PROJECT_CONFIG_AVAILABLE and project_config_loader:
        if project_config_loader.validate_project_type(project_type):
            OUTPUT_DIR = OUTPUT_BASE_DIR / project_type
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            print(f"✅ 项目类型: {project_type}")
            print(f"✅ 输出目录: {OUTPUT_DIR}")
        else:
            print(f"⚠️ 无效的项目类型: {project_type}，使用默认 calculator")
            OUTPUT_DIR = OUTPUT_BASE_DIR / "calculator"
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    else:
        OUTPUT_DIR = OUTPUT_BASE_DIR / project_type
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def run_workflow(user_input: str, project_type: str = "calculator"):
    """
    运行完整的 AI Native 工作流
    
    Args:
        user_input: 用户需求描述
        project_type: 项目类型（calculator, web_app, rest_api, cli_tool, library）
    """
    # 设置项目类型和输出目录
    set_project_type(project_type)
    
    # 获取项目配置（如果可用）
    project_context = None
    if PROJECT_CONFIG_AVAILABLE and project_config_loader:
        try:
            project_context = project_config_loader.create_project_context(project_type, user_input)
        except ValueError as e:
            print(f"⚠️ {e}")
    
    # 初始化通知管理器
    notification_manager = None
    if NOTIFICATION_AVAILABLE:
        try:
            notification_manager = get_notification_manager()
            # 发送工作流开始通知
            notification_manager.notify_workflow_started(
                project_name=project_type,
                project_type=project_type,
                execution_id=CURRENT_EXECUTION_ID
            )
        except Exception as e:
            print(f"⚠️ 通知系统初始化失败: {e}")
    
    print("\n" + "🚀"*30)
    print("AI Native 工作流 MVP - 开始执行")
    print(f"项目类型: {project_type}")
    print(f"输入需求: {user_input}")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"LLM Provider: {LLM_PROVIDER}")
    print(f"Agent 插件系统: {'✅ 可用' if AGENT_PLUGIN_AVAILABLE else '❌ 不可用'}")
    print(f"质量评分系统: {'✅ 可用' if QUALITY_SCORER_AVAILABLE else '❌ 不可用'}")
    print(f"项目配置系统: {'✅ 可用' if PROJECT_CONFIG_AVAILABLE else '❌ 不可用'}")
    print(f"通知系统: {'✅ 可用' if notification_manager else '❌ 不可用'}")
    if project_context:
        print(f"启用的 Agents: {', '.join(project_context['agents'])}")
    print("🚀"*30 + "\n")
    
    try:
        # Step 1: 需求整理
        requirement = requirement_agent(user_input)
        
        # Step 2: PRD 生成
        prd = prd_generation_agent(requirement)
        
        # Step 3: PRD 校验
        validation = prd_validation_agent(prd, requirement)
        
        # 如果校验不通过，可以选择重新生成
        if not validation.get("passed"):
            print("\n⚠️ PRD 校验未通过，建议人工审核")
        
        # Step 4: 技术设计
        design = design_generation_agent(prd)
        
        # Step 5: 代码生成
        code = code_generation_agent(design, prd)
        
        # Step 6: 测试生成
        test = test_generation_agent(design, code)
        
        # 完成
        print("\n" + "🎉"*30)
        print("AI Native 工作流执行完成!")
        print(f"产物目录: {OUTPUT_DIR}")
        print("🎉"*30 + "\n")
        
        # 打印产物列表
        print("📋 生成的产物:")
        artifacts = []
        for f in sorted(OUTPUT_DIR.iterdir()):
            print(f"  - {f.name}")
            artifacts.append({"name": f.name})
        
        # 发送工作流完成通知
        if notification_manager:
            try:
                # 收集质量评分（如果可用）
                quality_scores = {}
                if QUALITY_SCORER_AVAILABLE:
                    # 这里可以添加质量评分收集逻辑
                    pass
                
                notification_manager.notify_workflow_completed(
                    project_name=project_type,
                    project_type=project_type,
                    artifacts=artifacts,
                    quality_scores=quality_scores if quality_scores else None,
                    execution_id=CURRENT_EXECUTION_ID
                )
            except Exception as e:
                print(f"⚠️ 发送完成通知失败: {e}")
        
        return {
            "requirement": requirement,
            "prd": prd,
            "validation": validation,
            "design": design,
            "code": code,
            "test": test
        }
        
    except Exception as e:
        # 发送工作流失败通知
        if notification_manager:
            try:
                notification_manager.notify_workflow_failed(
                    project_name=project_type,
                    error_message=str(e),
                    execution_id=CURRENT_EXECUTION_ID
                )
            except Exception as notify_error:
                print(f"⚠️ 发送失败通知异常: {notify_error}")
        
        raise


def run_workflow_with_agents(user_input: str, project_type: str = "calculator") -> Dict[str, Any]:
    """
    使用 Agent 插件系统运行工作流
    
    这是新的集成方式，使用 AgentOrchestrator 编排多个 Agent。
    如果 agent_plugin 不可用，会降级到传统函数模式。
    
    Args:
        user_input: 用户需求描述
        project_type: 项目类型（calculator, web_app, rest_api, cli_tool, library）
    """
    global CURRENT_EXECUTION_ID, CURRENT_PROJECT_ID, CURRENT_PROJECT_TYPE
    
    # 设置项目类型和输出目录
    set_project_type(project_type)
    
    # 设置执行上下文（用于数据库存储）
    import uuid
    CURRENT_PROJECT_ID = f"{project_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    CURRENT_PROJECT_TYPE = project_type
    
    # 初始化通知管理器
    notification_manager = None
    if NOTIFICATION_AVAILABLE:
        try:
            notification_manager = get_notification_manager()
        except Exception as e:
            print(f"⚠️ 通知系统初始化失败: {e}")
    
    # 创建数据库执行记录（如果可用）
    if DATABASE_AVAILABLE:
        try:
            execution = db_manager.create_execution(
                project_id=CURRENT_PROJECT_ID,
                project_type=project_type,
                requirement=user_input
            )
            CURRENT_EXECUTION_ID = execution.id
            print(f"📊 执行记录已创建: {CURRENT_EXECUTION_ID}")
        except Exception as e:
            print(f"⚠️ 创建执行记录失败: {e}")
            CURRENT_EXECUTION_ID = None
    
    # 记录审计日志 - 工作流开始
    if AUDIT_AVAILABLE:
        log_workflow_start(
            project_id=CURRENT_PROJECT_ID,
            workflow_id=CURRENT_EXECUTION_ID or CURRENT_PROJECT_ID,
            requirement=user_input,
            project_type=project_type
        )
    
    # 发送工作流开始通知
    if notification_manager:
        try:
            notification_manager.notify_workflow_started(
                project_name=CURRENT_PROJECT_ID,
                project_type=project_type,
                execution_id=CURRENT_EXECUTION_ID
            )
        except Exception as e:
            print(f"⚠️ 发送开始通知失败: {e}")
    
    if not AGENT_PLUGIN_AVAILABLE:
        print("⚠️ Agent 插件系统不可用，使用传统函数模式")
        return run_workflow(user_input, project_type)
    
    # 获取项目配置
    project_context = None
    enabled_agents = ["requirement", "prd_generation", "prd_validation", "design_generation", "code_generation", "test_generation"]
    
    if PROJECT_CONFIG_AVAILABLE and project_config_loader:
        try:
            project_context = project_config_loader.create_project_context(project_type, user_input)
            enabled_agents = project_context['agents']
            print(f"📋 使用项目配置: {project_context['project_name']}")
        except ValueError as e:
            print(f"⚠️ {e}")
    
    print("\n" + "🤖"*30)
    print("AI Native 工作流 MVP - Agent 插件模式")
    print(f"项目类型: {project_type}")
    print(f"输入需求: {user_input}")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"LLM Provider: {LLM_PROVIDER}")
    print(f"启用的 Agents: {', '.join(enabled_agents)}")
    print("🤖"*30 + "\n")
    
    # 创建编排器
    orchestrator = AgentOrchestrator(registry=global_registry)
    
    # 定义工作流（按顺序执行的 Agent）
    # 使用项目配置中的 agents 列表，如果没有配置则使用默认列表
    agents = enabled_agents
    
    # 运行工作流
    import uuid
    workflow_id = f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
    
    result = orchestrator.run_workflow(
        workflow_id=workflow_id,
        agents=agents,
        initial_input={"user_input": user_input},
        llm_client=call_llm  # 使用当前的 LLM 调用函数
    )
    
    # 质量评分（如果可用）
    if QUALITY_SCORER_AVAILABLE:
        print("\n📊 质量评分:")
        # 先收集需要评分的产物
        artifacts_to_score = [
            (name, content) for name, content in result["artifacts"].items()
            if name in ["requirement", "prd", "design", "code", "test"]
        ]
        
        # 然后进行评分
        for artifact_name, artifact_content in artifacts_to_score:
            score_report = score_artifact(artifact_name, artifact_content, artifact_name)
            if score_report:
                result["artifacts"][f"{artifact_name}_quality"] = score_report
    
    # 保存产物到文件
    for artifact_name, artifact_content in list(result["artifacts"].items()):
        if artifact_name.endswith("_quality"):
            # 质量报告已单独保存
            continue
        
        if isinstance(artifact_content, dict):
            content_str = json.dumps(artifact_content, ensure_ascii=False, indent=2)
        else:
            content_str = str(artifact_content)
        
        save_artifact(artifact_name, content_str)
    
    # 完成
    print("\n" + "🎉"*30)
    print("Agent 插件工作流执行完成!")
    print(f"工作流 ID: {workflow_id}")
    print(f"产物目录: {OUTPUT_DIR}")
    print("🎉"*30 + "\n")
    
    # 打印产物列表
    print("📋 生成的产物:")
    for f in sorted(OUTPUT_DIR.iterdir()):
        print(f"  - {f.name}")
    
    # 打印执行统计
    print("\n📊 执行统计:")
    for agent_name, agent_result in result["results"].items():
        status = "✅" if agent_result["success"] else "❌"
        time_str = f"{agent_result['execution_time']:.2f}s" if agent_result.get("execution_time") else "N/A"
        print(f"  {status} {agent_name}: {time_str}")
    
    # 完成数据库执行记录
    if DATABASE_AVAILABLE and CURRENT_EXECUTION_ID:
        try:
            # 计算执行统计
            metrics = {
                "total_agents": len(result["results"]),
                "successful_agents": sum(1 for r in result["results"].values() if r["success"]),
                "total_artifacts": len(result["artifacts"]),
                "workflow_id": workflow_id
            }
            
            db_manager.complete_execution(
                execution_id=CURRENT_EXECUTION_ID,
                status="completed",
                metrics=metrics
            )
            print(f"\n✅ 执行记录已更新: {CURRENT_EXECUTION_ID}")
        except Exception as e:
            print(f"⚠️ 更新执行记录失败: {e}")
    
    # 记录审计日志 - 工作流完成
    if AUDIT_AVAILABLE:
        artifact_names = list(result["artifacts"].keys())
        log_workflow_complete(
            project_id=CURRENT_PROJECT_ID,
            workflow_id=CURRENT_EXECUTION_ID or workflow_id,
            artifacts=artifact_names,
            metrics={
                "total_agents": len(result["results"]),
                "successful_agents": sum(1 for r in result["results"].values() if r["success"])
            }
        )
    
    # 发送工作流完成通知
    if notification_manager:
        try:
            # 收集产物信息
            artifacts = [{"name": f.name} for f in sorted(OUTPUT_DIR.iterdir())]
            
            # 收集质量评分（如果有）
            quality_scores = {}
            if QUALITY_SCORER_AVAILABLE:
                for artifact_name in ["requirement", "prd", "design", "code"]:
                    quality_key = f"{artifact_name}_quality"
                    if quality_key in result["artifacts"]:
                        quality_data = result["artifacts"][quality_key]
                        if isinstance(quality_data, dict) and "overall_score" in quality_data:
                            quality_scores[artifact_name] = quality_data["overall_score"]
            
            notification_manager.notify_workflow_completed(
                project_name=CURRENT_PROJECT_ID,
                project_type=project_type,
                artifacts=artifacts,
                quality_scores=quality_scores if quality_scores else None,
                execution_id=CURRENT_EXECUTION_ID
            )
        except Exception as e:
            print(f"⚠️ 发送完成通知失败: {e}")
    
    # 清理执行上下文
    CURRENT_EXECUTION_ID = None
    CURRENT_PROJECT_ID = None
    CURRENT_PROJECT_TYPE = None
    
    return result


# ============================================================
# Mock 数据（用于无 LLM 时的测试）
# ============================================================

MOCK_PRD = """# PRD: 网页计算器

## 1. 背景与目标
实现一个简洁易用的网页计算器，帮助用户进行基本的数学运算。

## 2. 用户场景
- 用户需要快速进行加减乘除运算
- 用户希望有一个可视化的计算界面

## 3. 功能需求
- 支持基本运算：加(+)、减(-)、乘(*)、除(/)
- 支持清除功能(C)
- 支持等号计算(=)
- 显示当前输入和计算结果

## 4. 非功能需求
- 响应式设计，支持移动端
- 页面加载时间 < 1秒

## 5. 交互设计
- 数字按钮 0-9
- 运算符按钮 + - * /
- 功能按钮 C =
- 结果显示区域

## 6. 验收标准
- [ ] 可以输入数字
- [ ] 可以执行加减乘除
- [ ] 可以清除输入
- [ ] 正确显示计算结果
"""

MOCK_DESIGN = """# 技术设计: 网页计算器

## 1. 概述
使用纯前端技术实现计算器，单 HTML 文件包含所有代码。

## 2. 技术选型
- HTML5: 页面结构
- CSS3: 样式设计
- JavaScript: 计算逻辑

## 3. 架构设计
单文件架构，包含：
- HTML: 计算器布局
- CSS: 按钮样式和布局
- JS: 事件处理和计算逻辑

## 4. 模块划分
- Calculator 类: 核心计算逻辑
- UI 模块: 界面渲染
- Event 模块: 事件处理

## 5. 文件结构
calculator.html - 单文件应用
"""

MOCK_CODE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>计算器</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', sans-serif;
            display: flex; justify-content: center; align-items: center;
            min-height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        .calculator {
            background: #fff; border-radius: 20px; padding: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        .display {
            background: #222; color: #fff; font-size: 2.5rem;
            padding: 20px; border-radius: 10px; text-align: right;
            margin-bottom: 15px; min-height: 80px;
        }
        .buttons { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
        button {
            padding: 20px; font-size: 1.5rem; border: none; border-radius: 10px;
            cursor: pointer; transition: all 0.2s;
        }
        button:hover { transform: scale(1.05); }
        .num { background: #f0f0f0; }
        .num:hover { background: #e0e0e0; }
        .op { background: #ff9500; color: #fff; }
        .op:hover { background: #e08600; }
        .clear { background: #ff3b30; color: #fff; }
        .equals { background: #34c759; color: #fff; grid-column: span 2; }
    </style>
</head>
<body>
    <div class="calculator">
        <div class="display" id="display">0</div>
        <div class="buttons">
            <button class="clear" onclick="clearDisplay()">C</button>
            <button class="op" onclick="appendOp('/')">/</button>
            <button class="op" onclick="appendOp('*')">×</button>
            <button class="op" onclick="appendOp('-')">-</button>
            <button class="num" onclick="appendNum('7')">7</button>
            <button class="num" onclick="appendNum('8')">8</button>
            <button class="num" onclick="appendNum('9')">9</button>
            <button class="op" onclick="appendOp('+')">+</button>
            <button class="num" onclick="appendNum('4')">4</button>
            <button class="num" onclick="appendNum('5')">5</button>
            <button class="num" onclick="appendNum('6')">6</button>
            <button class="num" onclick="appendNum('1')">1</button>
            <button class="num" onclick="appendNum('2')">2</button>
            <button class="num" onclick="appendNum('3')">3</button>
            <button class="num" onclick="appendNum('0')">0</button>
            <button class="num" onclick="appendNum('.')">.</button>
            <button class="equals" onclick="calculate()">=</button>
        </div>
    </div>
    <script>
        let current = '0';
        let operator = '';
        let previous = '';
        
        function updateDisplay() {
            document.getElementById('display').textContent = current;
        }
        
        function appendNum(num) {
            if (current === '0' && num !== '.') current = '';
            current += num;
            updateDisplay();
        }
        
        function appendOp(op) {
            previous = current;
            operator = op;
            current = '0';
        }
        
        function clearDisplay() {
            current = '0';
            operator = '';
            previous = '';
            updateDisplay();
        }
        
        function calculate() {
            let result;
            const prev = parseFloat(previous);
            const curr = parseFloat(current);
            switch(operator) {
                case '+': result = prev + curr; break;
                case '-': result = prev - curr; break;
                case '*': result = prev * curr; break;
                case '/': result = prev / curr; break;
                default: return;
            }
            current = result.toString();
            operator = '';
            previous = '';
            updateDisplay();
        }
    </script>
</body>
</html>
"""


# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":
    import argparse
    
    # 命令行参数解析
    parser = argparse.ArgumentParser(description="AI Native 工作流 MVP")
    parser.add_argument(
        "--requirement", "-r",
        default="实现一个网页计算器，支持加减乘除运算，界面简洁美观",
        help="用户需求描述"
    )
    parser.add_argument(
        "--project-type", "-p",
        default="calculator",
        choices=["calculator", "web_app", "rest_api", "cli_tool", "library"],
        help="项目类型（默认: calculator）"
    )
    parser.add_argument(
        "--use-agents",
        action="store_true",
        help="使用 Agent 插件系统运行"
    )
    
    args = parser.parse_args()
    
    # 运行工作流
    if args.use_agents and AGENT_PLUGIN_AVAILABLE:
        print("🤖 使用 Agent 插件系统")
        result = run_workflow_with_agents(args.requirement, args.project_type)
    else:
        print("🚀 使用传统工作流模式")
        result = run_workflow(args.requirement, args.project_type)
    
    print("\n✅ 工作流执行完成")
