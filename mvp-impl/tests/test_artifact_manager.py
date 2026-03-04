"""
artifact_manager.py 单元测试
"""
import pytest
import json
from pathlib import Path
from artifact_manager import (
    ArtifactManager,
    Artifact,
    ArtifactVersion,
    ArtifactStatus,
    VersionManager
)


class TestArtifact:
    """Artifact 类测试"""
    
    def test_artifact_creation(self):
        """测试产物创建"""
        artifact = Artifact(
            name="test_artifact",
            artifact_type="requirement",
            content="# Test Requirement"
        )
        assert artifact.name == "test_artifact"
        assert artifact.artifact_type == "requirement"
        assert artifact.status == ArtifactStatus.DRAFT
    
    def test_artifact_to_dict(self):
        """测试产物转换为字典"""
        artifact = Artifact(
            name="test",
            artifact_type="code",
            content="print('hello')"
        )
        data = artifact.to_dict()
        assert isinstance(data, dict)
        assert data["name"] == "test"
        assert data["artifact_type"] == "code"
    
    def test_artifact_from_dict(self):
        """测试从字典创建产物"""
        data = {
            "name": "test",
            "artifact_type": "prd",
            "content": "# PRD",
            "status": "generated"
        }
        artifact = Artifact.from_dict(data)
        assert artifact.name == "test"
        assert artifact.artifact_type == "prd"


class TestArtifactVersion:
    """ArtifactVersion 类测试"""
    
    def test_version_creation(self):
        """测试版本创建"""
        version = ArtifactVersion(
            version="1.0.0",
            content="# Content v1",
            changes=["初始版本"]
        )
        assert version.version == "1.0.0"
        assert version.content == "# Content v1"
    
    def test_version_comparison(self):
        """测试版本比较"""
        v1 = ArtifactVersion(version="1.0.0", content="")
        v2 = ArtifactVersion(version="2.0.0", content="")
        
        assert v2 > v1
        assert v1 < v2


class TestVersionManager:
    """VersionManager 类测试"""
    
    def test_initial_version(self):
        """测试初始版本号"""
        manager = VersionManager()
        version = manager.get_initial_version()
        assert version == "1.0.0"
    
    def test_increment_major(self):
        """测试主版本号递增"""
        manager = VersionManager()
        new_version = manager.increment_version("1.2.3", "major")
        assert new_version == "2.0.0"
    
    def test_increment_minor(self):
        """测试次版本号递增"""
        manager = VersionManager()
        new_version = manager.increment_version("1.2.3", "minor")
        assert new_version == "1.3.0"
    
    def test_increment_patch(self):
        """测试补丁版本号递增"""
        manager = VersionManager()
        new_version = manager.increment_version("1.2.3", "patch")
        assert new_version == "1.2.4"


class TestArtifactManager:
    """ArtifactManager 类测试"""
    
    def test_initialization(self, temp_dir):
        """测试初始化"""
        manager = ArtifactManager(storage_path=temp_dir)
        assert manager is not None
        assert manager.storage_path == Path(temp_dir)
    
    def test_create_artifact(self, temp_dir):
        """测试创建产物"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        artifact = manager.create_artifact(
            name="test_requirement",
            artifact_type="requirement",
            content="# Test Requirement"
        )
        
        assert artifact is not None
        assert artifact.name == "test_requirement"
        assert artifact.status == ArtifactStatus.DRAFT
    
    def test_get_artifact(self, temp_dir):
        """测试获取产物"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        created = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="print('hello')"
        )
        
        # 获取产物
        artifact = manager.get_artifact(created.id)
        assert artifact is not None
        assert artifact.name == "test"
    
    def test_update_artifact(self, temp_dir):
        """测试更新产物"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        artifact = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="v1"
        )
        
        # 更新产物
        updated = manager.update_artifact(
            artifact.id,
            content="v2",
            changes=["更新内容"]
        )
        
        assert updated is not None
        assert updated.content == "v2"
        assert len(updated.versions) > 1
    
    def test_delete_artifact(self, temp_dir):
        """测试删除产物"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        artifact = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="test"
        )
        
        # 删除产物
        result = manager.delete_artifact(artifact.id)
        assert result is True
        
        # 验证已删除
        deleted = manager.get_artifact(artifact.id)
        assert deleted is None
    
    def test_list_artifacts(self, temp_dir):
        """测试列出产物"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建多个产物
        manager.create_artifact("req1", "requirement", "req1")
        manager.create_artifact("req2", "requirement", "req2")
        manager.create_artifact("code1", "code", "code1")
        
        # 列出所有产物
        all_artifacts = manager.list_artifacts()
        assert len(all_artifacts) == 3
        
        # 按类型过滤
        requirements = manager.list_artifacts(artifact_type="requirement")
        assert len(requirements) == 2
    
    def test_artifact_status_transition(self, temp_dir):
        """测试产物状态转换"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        artifact = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="test"
        )
        
        # 更新状态
        manager.update_status(artifact.id, ArtifactStatus.GENERATED)
        
        # 验证状态
        updated = manager.get_artifact(artifact.id)
        assert updated.status == ArtifactStatus.GENERATED
    
    def test_artifact_version_history(self, temp_dir):
        """测试产物版本历史"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        artifact = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="v1"
        )
        
        # 多次更新
        manager.update_artifact(artifact.id, content="v2", changes=["v2"])
        manager.update_artifact(artifact.id, content="v3", changes=["v3"])
        
        # 获取版本历史
        versions = manager.get_version_history(artifact.id)
        assert len(versions) >= 3  # 初始版本 + 2次更新
    
    def test_content_hash(self, temp_dir):
        """测试内容哈希"""
        manager = ArtifactManager(storage_path=temp_dir)
        
        artifact = manager.create_artifact(
            name="test",
            artifact_type="code",
            content="unique content"
        )
        
        # 验证哈希存在
        assert artifact.content_hash is not None
        assert len(artifact.content_hash) > 0
    
    def test_artifact_persistence(self, temp_dir):
        """测试产物持久化"""
        manager1 = ArtifactManager(storage_path=temp_dir)
        
        # 创建产物
        artifact = manager1.create_artifact(
            name="test",
            artifact_type="code",
            content="persistent content"
        )
        
        # 创建新的 manager 实例（模拟重启）
        manager2 = ArtifactManager(storage_path=temp_dir)
        
        # 验证产物仍然存在
        loaded = manager2.get_artifact(artifact.id)
        assert loaded is not None
        assert loaded.content == "persistent content"
