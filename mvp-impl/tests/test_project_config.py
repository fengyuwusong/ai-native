"""
project_config.py 单元测试
"""
import pytest
from pathlib import Path
from project_config import (
    ProjectConfigLoader,
    ProjectType,
    TechStack,
    QualityRequirements
)


class TestProjectConfigLoader:
    """ProjectConfigLoader 类测试"""
    
    @pytest.fixture
    def config_loader(self):
        """创建配置加载器"""
        return ProjectConfigLoader()
    
    def test_initialization(self, config_loader):
        """测试初始化"""
        assert config_loader is not None
    
    def test_load_project_types(self, config_loader):
        """测试加载项目类型"""
        project_types = config_loader.load_project_types()
        assert project_types is not None
        assert len(project_types) > 0
    
    def test_get_project_type(self, config_loader):
        """测试获取项目类型"""
        project_type = config_loader.get_project_type("calculator")
        assert project_type is not None
        assert project_type.name == "calculator"
    
    def test_get_invalid_project_type(self, config_loader):
        """测试获取无效项目类型"""
        project_type = config_loader.get_project_type("invalid_type")
        assert project_type is None
    
    def test_list_project_types(self, config_loader):
        """测试列出项目类型"""
        types = config_loader.list_project_types()
        assert isinstance(types, list)
        assert len(types) > 0
        
        # 验证包含预期的项目类型
        type_names = [t["name"] for t in types]
        assert "calculator" in type_names
    
    def test_project_type_structure(self, config_loader):
        """测试项目类型结构"""
        project_type = config_loader.get_project_type("calculator")
        
        assert project_type.name is not None
        assert project_type.description is not None
        assert project_type.tech_stack is not None
        assert project_type.quality_requirements is not None


class TestProjectType:
    """ProjectType 类测试"""
    
    def test_project_type_creation(self):
        """测试项目类型创建"""
        tech_stack = TechStack(
            languages=["JavaScript"],
            frameworks=["React"],
            tools=["npm"]
        )
        
        quality_req = QualityRequirements(
            code_coverage=80,
            documentation_coverage=90
        )
        
        project_type = ProjectType(
            name="test_project",
            description="Test project",
            tech_stack=tech_stack,
            quality_requirements=quality_req,
            agents=["requirement", "prd", "design", "code"]
        )
        
        assert project_type.name == "test_project"
        assert project_type.description == "Test project"
        assert len(project_type.agents) == 4
    
    def test_project_type_to_dict(self):
        """测试项目类型转换为字典"""
        tech_stack = TechStack(
            languages=["Python"],
            frameworks=["FastAPI"],
            tools=["pytest"]
        )
        
        quality_req = QualityRequirements(
            code_coverage=80,
            documentation_coverage=90
        )
        
        project_type = ProjectType(
            name="api",
            description="REST API",
            tech_stack=tech_stack,
            quality_requirements=quality_req,
            agents=["requirement", "code"]
        )
        
        data = project_type.to_dict()
        assert isinstance(data, dict)
        assert data["name"] == "api"
        assert "tech_stack" in data


class TestTechStack:
    """TechStack 类测试"""
    
    def test_tech_stack_creation(self):
        """测试技术栈创建"""
        tech_stack = TechStack(
            languages=["JavaScript", "TypeScript"],
            frameworks=["React", "Next.js"],
            tools=["npm", "webpack"]
        )
        
        assert len(tech_stack.languages) == 2
        assert len(tech_stack.frameworks) == 2
        assert len(tech_stack.tools) == 2
    
    def test_tech_stack_default_values(self):
        """测试技术栈默认值"""
        tech_stack = TechStack()
        
        assert tech_stack.languages == []
        assert tech_stack.frameworks == []
        assert tech_stack.tools == []


class TestQualityRequirements:
    """QualityRequirements 类测试"""
    
    def test_quality_requirements_creation(self):
        """测试质量要求创建"""
        quality_req = QualityRequirements(
            code_coverage=85,
            documentation_coverage=90,
            performance_threshold=100,
            security_level="high"
        )
        
        assert quality_req.code_coverage == 85
        assert quality_req.documentation_coverage == 90
        assert quality_req.performance_threshold == 100
        assert quality_req.security_level == "high"
    
    def test_quality_requirements_defaults(self):
        """测试质量要求默认值"""
        quality_req = QualityRequirements()
        
        assert quality_req.code_coverage == 0
        assert quality_req.documentation_coverage == 0
        assert quality_req.performance_threshold == 0
        assert quality_req.security_level == "standard"


class TestProjectTypeIntegration:
    """项目类型集成测试"""
    
    def test_calculator_project_type(self):
        """测试 calculator 项目类型"""
        loader = ProjectConfigLoader()
        project_type = loader.get_project_type("calculator")
        
        assert project_type is not None
        assert project_type.name == "calculator"
        assert "JavaScript" in project_type.tech_stack.languages
        assert len(project_type.agents) > 0
    
    def test_web_app_project_type(self):
        """测试 web_app 项目类型"""
        loader = ProjectConfigLoader()
        project_type = loader.get_project_type("web_app")
        
        if project_type:  # 如果存在
            assert project_type.name == "web_app"
            assert len(project_type.tech_stack.frameworks) > 0
    
    def test_all_project_types_valid(self):
        """测试所有项目类型有效性"""
        loader = ProjectConfigLoader()
        types = loader.list_project_types()
        
        for type_info in types:
            project_type = loader.get_project_type(type_info["name"])
            assert project_type is not None
            assert project_type.tech_stack is not None
            assert project_type.quality_requirements is not None
    
    def test_project_type_output_directory(self):
        """测试项目类型输出目录"""
        loader = ProjectConfigLoader()
        project_type = loader.get_project_type("calculator")
        
        if hasattr(project_type, 'output_directory'):
            assert project_type.output_directory == "calculator"
