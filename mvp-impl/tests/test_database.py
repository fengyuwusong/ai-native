"""
database.py 单元测试
"""
import pytest
import tempfile
import shutil
from pathlib import Path
from database import (
    DatabaseManager,
    Artifact,
    ArtifactVersion,
    WorkflowExecution,
    QualityScore
)


class TestDatabaseManager:
    """DatabaseManager 类测试"""
    
    @pytest.fixture
    def db_manager(self, temp_dir):
        """创建数据库管理器"""
        db_path = Path(temp_dir) / "test.db"
        return DatabaseManager(db_path=str(db_path))
    
    def test_initialization(self, temp_dir):
        """测试初始化"""
        db_path = Path(temp_dir) / "test.db"
        manager = DatabaseManager(db_path=str(db_path))
        assert manager is not None
        assert Path(db_path).exists()
    
    def test_create_artifact(self, db_manager):
        """测试创建产物"""
        artifact_id = db_manager.create_artifact(
            name="test_artifact",
            artifact_type="requirement",
            project_id="test_project",
            project_type="calculator"
        )
        
        assert artifact_id is not None
        assert len(artifact_id) > 0
    
    def test_get_artifact(self, db_manager):
        """测试获取产物"""
        # 创建产物
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        # 获取产物
        artifact = db_manager.get_artifact(artifact_id)
        assert artifact is not None
        assert artifact.name == "test"
    
    def test_list_project_artifacts(self, db_manager):
        """测试列出项目产物"""
        project_id = "test_project"
        
        # 创建多个产物
        db_manager.create_artifact("req1", "requirement", project_id)
        db_manager.create_artifact("code1", "code", project_id)
        db_manager.create_artifact("req2", "requirement", project_id)
        
        # 列出产物
        artifacts = db_manager.list_project_artifacts(project_id)
        assert len(artifacts) == 3
    
    def test_save_version(self, db_manager):
        """测试保存版本"""
        # 创建产物
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        # 保存版本
        version_id = db_manager.save_version(
            artifact_id=artifact_id,
            version="1.0.0",
            content="v1 content"
        )
        
        assert version_id is not None
    
    def test_get_version_content(self, db_manager):
        """测试获取版本内容"""
        # 创建产物和版本
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        db_manager.save_version(
            artifact_id=artifact_id,
            version="1.0.0",
            content="test content"
        )
        
        # 获取内容
        content = db_manager.get_version_content(artifact_id, "1.0.0")
        assert content == "test content"
    
    def test_create_execution(self, db_manager):
        """测试创建执行记录"""
        execution_id = db_manager.create_execution(
            project_id="project1",
            project_type="calculator",
            requirement="实现计算器"
        )
        
        assert execution_id is not None
    
    def test_update_execution(self, db_manager):
        """测试更新执行记录"""
        # 创建执行记录
        execution_id = db_manager.create_execution(
            project_id="project1",
            project_type="calculator",
            requirement="实现计算器"
        )
        
        # 更新状态
        db_manager.update_execution(
            execution_id=execution_id,
            status="completed",
            metrics={"duration": 60}
        )
        
        # 验证更新
        executions = db_manager.list_executions("project1")
        assert len(executions) > 0
        assert executions[0]["status"] == "completed"
    
    def test_list_executions(self, db_manager):
        """测试列出执行记录"""
        project_id = "project1"
        
        # 创建多个执行记录
        db_manager.create_execution(project_id, "calculator", "需求1")
        db_manager.create_execution(project_id, "calculator", "需求2")
        
        # 列出记录
        executions = db_manager.list_executions(project_id)
        assert len(executions) >= 2
    
    def test_save_quality_score(self, db_manager):
        """测试保存质量评分"""
        # 创建产物和版本
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        version_id = db_manager.save_version(
            artifact_id=artifact_id,
            version="1.0.0",
            content="test"
        )
        
        # 保存质量评分
        score_id = db_manager.save_quality_score(
            artifact_version_id=version_id,
            overall_score=85.0,
            dimensions={
                "completeness": 90,
                "correctness": 85,
                "clarity": 80
            }
        )
        
        assert score_id is not None
    
    def test_get_quality_score(self, db_manager):
        """测试获取质量评分"""
        # 创建产物、版本和评分
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        version_id = db_manager.save_version(
            artifact_id=artifact_id,
            version="1.0.0",
            content="test"
        )
        
        db_manager.save_quality_score(
            artifact_version_id=version_id,
            overall_score=85.0,
            dimensions={"completeness": 90}
        )
        
        # 获取评分
        score = db_manager.get_quality_score(artifact_id)
        assert score is not None
        assert score["overall_score"] == 85.0
    
    def test_get_statistics(self, db_manager):
        """测试获取统计数据"""
        project_id = "project1"
        
        # 创建一些数据
        db_manager.create_artifact("req1", "requirement", project_id)
        db_manager.create_artifact("code1", "code", project_id)
        db_manager.create_execution(project_id, "calculator", "需求1")
        
        # 获取统计
        stats = db_manager.get_statistics(project_id)
        
        assert stats is not None
        assert "total_artifacts" in stats
        assert "total_executions" in stats
    
    def test_delete_artifact(self, db_manager):
        """测试删除产物"""
        # 创建产物
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        # 删除产物
        result = db_manager.delete_artifact(artifact_id)
        assert result is True
        
        # 验证已删除
        artifact = db_manager.get_artifact(artifact_id)
        assert artifact is None
    
    def test_artifact_versions(self, db_manager):
        """测试产物版本管理"""
        # 创建产物
        artifact_id = db_manager.create_artifact(
            name="test",
            artifact_type="code",
            project_id="project1"
        )
        
        # 创建多个版本
        db_manager.save_version(artifact_id, "1.0.0", "v1")
        db_manager.save_version(artifact_id, "1.1.0", "v2")
        db_manager.save_version(artifact_id, "2.0.0", "v3")
        
        # 获取版本列表
        artifact = db_manager.get_artifact(artifact_id)
        assert artifact.current_version == "2.0.0"
    
    def test_concurrent_access(self, db_manager):
        """测试并发访问（基本测试）"""
        # 创建多个产物
        for i in range(10):
            db_manager.create_artifact(
                name=f"artifact_{i}",
                artifact_type="code",
                project_id="project1"
            )
        
        # 验证所有产物都已创建
        artifacts = db_manager.list_project_artifacts("project1")
        assert len(artifacts) >= 10
