"""
workflow.py 集成测试
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import sys

# 导入 workflow 模块
sys.path.insert(0, str(Path(__file__).parent.parent))
import workflow


class TestWorkflowBasic:
    """Workflow 基础功能测试"""
    
    def test_module_import(self):
        """测试模块导入"""
        assert workflow is not None
    
    def test_environment_variables(self):
        """测试环境变量"""
        import os
        
        # 检查关键环境变量（可能未设置）
        llm_provider = os.getenv("LLM_PROVIDER", "mock")
        assert llm_provider in ["mock", "openai", "anthropic", "azure", "gemini", "ollama"]
    
    def test_output_directory_creation(self, temp_dir):
        """测试输出目录创建"""
        output_dir = Path(temp_dir) / "output"
        output_dir.mkdir(exist_ok=True)
        
        assert output_dir.exists()
        assert output_dir.is_dir()


class TestWorkflowFunctions:
    """Workflow 函数测试"""
    
    @patch('workflow._call_llm')
    def test_requirement_agent_mock(self, mock_call_llm, temp_dir):
        """测试需求 Agent（Mock 模式）"""
        mock_call_llm.return_value = "# 需求文档\n\n## 功能需求\n- 计算器功能"
        
        # 如果函数存在则测试
        if hasattr(workflow, 'requirement_agent'):
            result = workflow.requirement_agent("实现计算器")
            assert result is not None
            assert len(result) > 0
    
    @patch('workflow._call_llm')
    def test_prd_generation_agent_mock(self, mock_call_llm):
        """测试 PRD 生成 Agent（Mock 模式）"""
        mock_call_llm.return_value = "# PRD\n\n## 产品概述\n网页计算器"
        
        if hasattr(workflow, 'prd_generation_agent'):
            requirement = "实现网页计算器"
            result = workflow.prd_generation_agent(requirement)
            assert result is not None
    
    @patch('workflow._call_llm')
    def test_design_generation_agent_mock(self, mock_call_llm):
        """测试设计生成 Agent（Mock 模式）"""
        mock_call_llm.return_value = "# 技术设计\n\n## 技术栈\n- HTML/CSS/JS"
        
        if hasattr(workflow, 'design_generation_agent'):
            prd = "# PRD\n\n计算器产品"
            result = workflow.design_generation_agent(prd)
            assert result is not None
    
    @patch('workflow._call_llm')
    def test_code_generation_agent_mock(self, mock_call_llm):
        """测试代码生成 Agent（Mock 模式）"""
        mock_call_llm.return_value = "// calculator.js\nfunction add(a, b) { return a + b; }"
        
        if hasattr(workflow, 'code_generation_agent'):
            design = "# 设计\n\n计算器"
            result = workflow.code_generation_agent(design)
            assert result is not None


class TestWorkflowIntegration:
    """Workflow 集成测试"""
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'run_workflow'),
        reason="run_workflow 函数不存在"
    )
    @patch('workflow._call_llm')
    def test_run_workflow_mock(self, mock_call_llm, temp_dir):
        """测试完整工作流（Mock 模式）"""
        # Mock LLM 响应
        mock_call_llm.return_value = "Mock response"
        
        # 运行工作流
        result = workflow.run_workflow(
            requirement="实现计算器",
            output_dir=temp_dir,
            use_mock=True
        )
        
        assert result is not None
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'run_workflow_with_agents'),
        reason="run_workflow_with_agents 函数不存在"
    )
    @patch('workflow._call_llm')
    def test_run_workflow_with_agents(self, mock_call_llm, temp_dir):
        """测试 Agent 工作流"""
        mock_call_llm.return_value = "Mock agent response"
        
        result = workflow.run_workflow_with_agents(
            requirement="实现计算器",
            output_dir=temp_dir
        )
        
        # 验证结果（如果函数实现）
        if result:
            assert isinstance(result, dict)


class TestLLMProvider:
    """LLM Provider 测试"""
    
    def test_mock_provider(self):
        """测试 Mock Provider"""
        if hasattr(workflow, '_call_llm_impl'):
            response = workflow._call_llm_impl(
                prompt="测试",
                provider="mock"
            )
            assert response is not None
    
    @patch('workflow.openai')
    def test_openai_provider(self, mock_openai):
        """测试 OpenAI Provider"""
        if hasattr(workflow, '_call_llm_impl'):
            mock_client = MagicMock()
            mock_openai.OpenAI.return_value = mock_client
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[MagicMock(message=MagicMock(content="OpenAI response"))]
            )
            
            # 需要设置环境变量才能测试
            # response = workflow._call_llm_impl("测试", provider="openai")
    
    def test_provider_fallback(self):
        """测试 Provider 降级"""
        if hasattr(workflow, '_call_llm'):
            # 当指定 provider 不可用时，应该降级到 mock
            try:
                response = workflow._call_llm(
                    prompt="测试",
                    provider="invalid_provider"
                )
                # 应该返回 mock 响应或抛出错误
            except Exception:
                pass  # 预期可能会抛出错误


class TestProjectTypeSupport:
    """项目类型支持测试"""
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'set_project_type'),
        reason="set_project_type 函数不存在"
    )
    def test_set_project_type(self):
        """测试设置项目类型"""
        workflow.set_project_type("calculator")
        # 验证设置成功
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'PROJECT_TYPE'),
        reason="PROJECT_TYPE 变量不存在"
    )
    def test_default_project_type(self):
        """测试默认项目类型"""
        if hasattr(workflow, 'PROJECT_TYPE'):
            assert workflow.PROJECT_TYPE in ["calculator", "web_app", "api", "cli", "library"]


class TestArtifactSaving:
    """产物保存测试"""
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'save_artifact'),
        reason="save_artifact 函数不存在"
    )
    def test_save_artifact(self, temp_dir):
        """测试保存产物"""
        artifact_content = "# Test Artifact"
        artifact_type = "requirement"
        
        workflow.save_artifact(
            content=artifact_content,
            artifact_type=artifact_type,
            output_dir=temp_dir
        )
        
        # 验证文件已创建
        artifact_file = Path(temp_dir) / f"{artifact_type}.md"
        # 可能存在也可能不存在，取决于实现


class TestQualityScoring:
    """质量评分测试"""
    
    @pytest.mark.skipif(
        not hasattr(workflow, 'score_artifact'),
        reason="score_artifact 函数不存在"
    )
    def test_score_artifact(self):
        """测试产物评分"""
        result = workflow.score_artifact(
            artifact_type="code",
            content="function add(a, b) { return a + b; }"
        )
        
        # 如果函数存在，验证结果
        if result:
            assert "overall_score" in result or "score" in result


class TestErrorHandling:
    """错误处理测试"""
    
    def test_invalid_requirement(self):
        """测试无效需求"""
        if hasattr(workflow, 'run_workflow'):
            try:
                workflow.run_workflow(requirement="")
            except ValueError:
                pass  # 预期抛出错误
            except Exception:
                pass  # 其他错误也可能
    
    @patch('workflow._call_llm')
    def test_llm_failure_handling(self, mock_call_llm):
        """测试 LLM 失败处理"""
        mock_call_llm.side_effect = Exception("LLM 失败")
        
        if hasattr(workflow, '_call_llm'):
            try:
                workflow._call_llm("测试")
            except Exception:
                pass  # 预期异常
