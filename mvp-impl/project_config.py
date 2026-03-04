#!/usr/bin/env python3
"""
Project Configuration Module
Manages project types, configurations, and templates
"""

import os
import yaml
from typing import Dict, List, Optional, Any
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class TechStack:
    """Technology stack configuration"""
    language: str = "python"
    framework: str = "none"
    backend: Optional[str] = None
    database: Optional[str] = None
    test_framework: str = "pytest"
    package_manager: Optional[str] = None


@dataclass
class QualityRequirements:
    """Quality scoring requirements"""
    min_score: int = 80
    dimensions: Dict[str, int] = field(default_factory=lambda: {
        "completeness": 80,
        "correctness": 80,
        "clarity": 80,
        "maintainability": 80
    })


@dataclass
class ProjectType:
    """Project type configuration"""
    id: str
    name: str
    description: str
    category: str
    tech_stack: TechStack
    agents: List[str]
    quality_requirements: QualityRequirements
    templates: Dict[str, str]


class ProjectConfigLoader:
    """Loads and manages project type configurations"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize project config loader
        
        Args:
            config_path: Path to project_types.yaml (defaults to same directory as this file)
        """
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(__file__),
                "project_types.yaml"
            )
        
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.project_types: Dict[str, ProjectType] = {}
        
        self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            
            self._parse_project_types()
            print(f"✅ Loaded {len(self.project_types)} project types from {self.config_path}")
        except FileNotFoundError:
            print(f"⚠️ Project config file not found: {self.config_path}")
            self._create_default_config()
        except yaml.YAMLError as e:
            print(f"❌ Error parsing project config: {e}")
            self._create_default_config()
    
    def _create_default_config(self) -> None:
        """Create default configuration if file not found"""
        print("📝 Using default project configuration")
        
        # Create default calculator project type
        self.project_types["calculator"] = ProjectType(
            id="calculator",
            name="Calculator App",
            description="Simple calculator with basic arithmetic operations",
            category="demo",
            tech_stack=TechStack(
                language="javascript",
                framework="vanilla",
                test_framework="jest"
            ),
            agents=[
                "requirement",
                "prd_generation",
                "prd_validation",
                "design_generation",
                "code_generation"
            ],
            quality_requirements=QualityRequirements(
                min_score=80,
                dimensions={
                    "completeness": 90,
                    "correctness": 85,
                    "clarity": 80,
                    "maintainability": 75
                }
            ),
            templates={
                "prd": "prd_templates/calculator.md",
                "design": "design_templates/simple_web_app.md",
                "code": "code_templates/vanilla_js/"
            }
        )
    
    def _parse_project_types(self) -> None:
        """Parse project types from configuration"""
        types_config = self.config.get("project_types", {})
        
        for type_id, type_config in types_config.items():
            # Parse tech stack
            tech_stack_data = type_config.get("tech_stack", {})
            tech_stack = TechStack(
                language=tech_stack_data.get("language", "python"),
                framework=tech_stack_data.get("framework", "none"),
                backend=tech_stack_data.get("backend"),
                database=tech_stack_data.get("database"),
                test_framework=tech_stack_data.get("test_framework", "pytest"),
                package_manager=tech_stack_data.get("package_manager")
            )
            
            # Parse quality requirements
            quality_data = type_config.get("quality_requirements", {})
            quality_requirements = QualityRequirements(
                min_score=quality_data.get("min_score", 80),
                dimensions=quality_data.get("dimensions", {
                    "completeness": 80,
                    "correctness": 80,
                    "clarity": 80,
                    "maintainability": 80
                })
            )
            
            # Create project type
            project_type = ProjectType(
                id=type_id,
                name=type_config.get("name", type_id),
                description=type_config.get("description", ""),
                category=type_config.get("category", "general"),
                tech_stack=tech_stack,
                agents=type_config.get("agents", []),
                quality_requirements=quality_requirements,
                templates=type_config.get("templates", {})
            )
            
            self.project_types[type_id] = project_type
    
    def get_project_type(self, type_id: str) -> Optional[ProjectType]:
        """
        Get project type configuration by ID
        
        Args:
            type_id: Project type identifier (e.g., "calculator", "web_app")
        
        Returns:
            ProjectType object or None if not found
        """
        return self.project_types.get(type_id)
    
    def list_project_types(self) -> List[str]:
        """
        List all available project types
        
        Returns:
            List of project type IDs
        """
        return list(self.project_types.keys())
    
    def get_project_types_by_category(self, category: str) -> List[ProjectType]:
        """
        Get all project types in a category
        
        Args:
            category: Category name (e.g., "demo", "application", "backend")
        
        Returns:
            List of ProjectType objects
        """
        return [
            project_type
            for project_type in self.project_types.values()
            if project_type.category == category
        ]
    
    def validate_project_type(self, type_id: str) -> bool:
        """
        Check if a project type exists and is valid
        
        Args:
            type_id: Project type identifier
        
        Returns:
            True if valid, False otherwise
        """
        return type_id in self.project_types
    
    def get_enabled_agents(self, type_id: str) -> List[str]:
        """
        Get list of enabled agents for a project type
        
        Args:
            type_id: Project type identifier
        
        Returns:
            List of agent names
        """
        project_type = self.get_project_type(type_id)
        if project_type:
            agents_config = self.config.get("agents", {})
            enabled_agents = []
            
            for agent_name in project_type.agents:
                agent_config = agents_config.get(agent_name, {})
                if agent_config.get("enabled", True):
                    enabled_agents.append(agent_name)
            
            return enabled_agents
        
        return []
    
    def get_quality_threshold(self, type_id: str) -> int:
        """
        Get minimum quality score threshold for a project type
        
        Args:
            type_id: Project type identifier
        
        Returns:
            Minimum quality score (0-100)
        """
        project_type = self.get_project_type(type_id)
        if project_type:
            return project_type.quality_requirements.min_score
        return 80
    
    def get_template_path(self, type_id: str, template_type: str) -> Optional[str]:
        """
        Get template file path for a project type
        
        Args:
            type_id: Project type identifier
            template_type: Template type (e.g., "prd", "design", "code")
        
        Returns:
            Template file path or None
        """
        project_type = self.get_project_type(type_id)
        if project_type:
            return project_type.templates.get(template_type)
        return None
    
    def create_project_context(self, type_id: str, user_requirement: str) -> Dict[str, Any]:
        """
        Create execution context for a project
        
        Args:
            type_id: Project type identifier
            user_requirement: User's requirement text
        
        Returns:
            Dictionary with project context
        """
        project_type = self.get_project_type(type_id)
        
        if not project_type:
            raise ValueError(f"Invalid project type: {type_id}")
        
        return {
            "project_type": type_id,
            "project_name": project_type.name,
            "category": project_type.category,
            "tech_stack": {
                "language": project_type.tech_stack.language,
                "framework": project_type.tech_stack.framework,
                "backend": project_type.tech_stack.backend,
                "database": project_type.tech_stack.database,
                "test_framework": project_type.tech_stack.test_framework,
                "package_manager": project_type.tech_stack.package_manager
            },
            "agents": self.get_enabled_agents(type_id),
            "quality_requirements": {
                "min_score": project_type.quality_requirements.min_score,
                "dimensions": project_type.quality_requirements.dimensions
            },
            "templates": project_type.templates,
            "user_requirement": user_requirement
        }


def demo():
    """Demonstrate project config loader functionality"""
    print("🔧 Project Config Loader Demo\n")
    
    loader = ProjectConfigLoader()
    
    print("📋 Available Project Types:")
    for type_id in loader.list_project_types():
        project_type = loader.get_project_type(type_id)
        if project_type:
            print(f"  - {type_id}: {project_type.name}")
            print(f"    Category: {project_type.category}")
            print(f"    Tech Stack: {project_type.tech_stack.language}/{project_type.tech_stack.framework}")
            print(f"    Agents: {', '.join(project_type.agents)}")
            print(f"    Min Quality: {project_type.quality_requirements.min_score}/100")
            print()
    
    print("\n🎯 Creating Project Context for 'web_app':")
    context = loader.create_project_context(
        "web_app",
        "Build a task management application with user authentication"
    )
    
    import json
    print(json.dumps(context, indent=2))


if __name__ == "__main__":
    demo()
