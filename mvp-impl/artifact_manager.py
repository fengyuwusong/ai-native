#!/usr/bin/env python3
"""
AI Native 工作流 - 产物版本管理系统
提供产物存储、版本追踪、历史查询等功能
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib
import shutil


# ============================================================
# 产物定义
# ============================================================

class ArtifactStatus(Enum):
    """产物状态"""
    DRAFT = "draft"           # 草稿
    GENERATED = "generated"   # 已生成
    VALIDATED = "validated"   # 已验证
    APPROVED = "approved"     # 已批准
    RELEASED = "released"     # 已发布
    DEPRECATED = "deprecated" # 已废弃


class ArtifactType(Enum):
    """产物类型"""
    REQUIREMENT = "requirement"   # 结构化需求
    PRD = "prd"                   # 产品需求文档
    DESIGN = "design"             # 技术设计
    CODE = "code"                 # 源代码
    TEST = "test"                 # 测试报告
    RELEASE = "release"           # 发布说明


@dataclass
class ArtifactVersion:
    """产物版本"""
    version: str                           # 版本号 (e.g., "1.0.0")
    created_at: str                        # 创建时间
    content_hash: str                      # 内容哈希
    content_path: str                      # 内容文件路径
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: str = ArtifactStatus.GENERATED.value
    changes: str = ""                      # 变更说明
    author: str = "AI Agent"


@dataclass
class Artifact:
    """产物"""
    id: str                                # 产物唯一标识
    name: str                              # 产物名称
    type: ArtifactType                     # 产物类型
    project_id: str                        # 所属项目
    current_version: str = "0.0.0"         # 当前版本
    versions: List[ArtifactVersion] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "project_id": self.project_id,
            "current_version": self.current_version,
            "versions": [asdict(v) for v in self.versions],
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


# ============================================================
# 产物管理器
# ============================================================

class ArtifactManager:
    """产物管理器"""
    
    def __init__(self, base_dir: Path = None):
        if base_dir is None:
            base_dir = Path(__file__).parent / "artifacts"
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # 元数据存储
        self.metadata_file = self.base_dir / "metadata.json"
        self._load_metadata()
    
    def _load_metadata(self):
        """加载元数据"""
        if self.metadata_file.exists():
            with open(self.metadata_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.artifacts: Dict[str, Artifact] = {}
                for artifact_id, artifact_data in data.get("artifacts", {}).items():
                    versions = [
                        ArtifactVersion(**v) for v in artifact_data.get("versions", [])
                    ]
                    artifact_data["versions"] = versions
                    artifact_data["type"] = ArtifactType(artifact_data["type"])
                    self.artifacts[artifact_id] = Artifact(**artifact_data)
        else:
            self.artifacts = {}
    
    def _save_metadata(self):
        """保存元数据"""
        data = {
            "artifacts": {
                aid: artifact.to_dict() 
                for aid, artifact in self.artifacts.items()
            },
            "updated_at": datetime.now().isoformat()
        }
        with open(self.metadata_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _compute_hash(self, content: str) -> str:
        """计算内容哈希"""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
    
    def _bump_version(self, current: str, is_major: bool = False) -> str:
        """递增版本号"""
        parts = current.split(".")
        if len(parts) != 3:
            return "1.0.0"
        
        major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
        
        if is_major:
            major += 1
            minor = 0
            patch = 0
        else:
            patch += 1
        
        return f"{major}.{minor}.{patch}"
    
    def create_artifact(
        self,
        name: str,
        artifact_type: ArtifactType,
        project_id: str,
        content: str,
        metadata: Dict = None,
        changes: str = "初始版本"
    ) -> Artifact:
        """创建新产物"""
        import uuid
        artifact_id = f"{project_id}_{artifact_type.value}_{uuid.uuid4().hex[:8]}"
        
        # 计算哈希
        content_hash = self._compute_hash(content)
        
        # 保存内容文件
        content_dir = self.base_dir / project_id / artifact_type.value
        content_dir.mkdir(parents=True, exist_ok=True)
        content_path = content_dir / f"v1.0.0.{self._get_file_extension(artifact_type)}"
        
        with open(content_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        # 创建版本
        version = ArtifactVersion(
            version="1.0.0",
            created_at=datetime.now().isoformat(),
            content_hash=content_hash,
            content_path=str(content_path),
            metadata=metadata or {},
            status=ArtifactStatus.GENERATED.value,
            changes=changes
        )
        
        # 创建产物
        artifact = Artifact(
            id=artifact_id,
            name=name,
            type=artifact_type,
            project_id=project_id,
            current_version="1.0.0",
            versions=[version]
        )
        
        self.artifacts[artifact_id] = artifact
        self._save_metadata()
        
        return artifact
    
    def add_version(
        self,
        artifact_id: str,
        content: str,
        changes: str = "",
        is_major: bool = False,
        metadata: Dict = None
    ) -> Optional[ArtifactVersion]:
        """添加新版本"""
        if artifact_id not in self.artifacts:
            return None
        
        artifact = self.artifacts[artifact_id]
        content_hash = self._compute_hash(content)
        
        # 检查内容是否变化
        if artifact.versions and artifact.versions[-1].content_hash == content_hash:
            return None  # 内容未变化，不创建新版本
        
        # 计算新版本号
        new_version_str = self._bump_version(artifact.current_version, is_major)
        
        # 保存内容文件
        content_dir = self.base_dir / artifact.project_id / artifact.type.value
        content_dir.mkdir(parents=True, exist_ok=True)
        content_path = content_dir / f"v{new_version_str}.{self._get_file_extension(artifact.type)}"
        
        with open(content_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        # 创建版本记录
        version = ArtifactVersion(
            version=new_version_str,
            created_at=datetime.now().isoformat(),
            content_hash=content_hash,
            content_path=str(content_path),
            metadata=metadata or {},
            status=ArtifactStatus.GENERATED.value,
            changes=changes
        )
        
        artifact.versions.append(version)
        artifact.current_version = new_version_str
        artifact.updated_at = datetime.now().isoformat()
        
        self._save_metadata()
        
        return version
    
    def _get_file_extension(self, artifact_type: ArtifactType) -> str:
        """获取文件扩展名"""
        extensions = {
            ArtifactType.REQUIREMENT: "json",
            ArtifactType.PRD: "md",
            ArtifactType.DESIGN: "md",
            ArtifactType.CODE: "json",
            ArtifactType.TEST: "json",
            ArtifactType.RELEASE: "md"
        }
        return extensions.get(artifact_type, "txt")
    
    def get_artifact(self, artifact_id: str) -> Optional[Artifact]:
        """获取产物"""
        return self.artifacts.get(artifact_id)
    
    def get_version_content(self, artifact_id: str, version: str = None) -> Optional[str]:
        """获取指定版本的内容"""
        artifact = self.get_artifact(artifact_id)
        if not artifact:
            return None
        
        if version is None:
            version = artifact.current_version
        
        for v in artifact.versions:
            if v.version == version:
                path = Path(v.content_path)
                if path.exists():
                    with open(path, "r", encoding="utf-8") as f:
                        return f.read()
        
        return None
    
    def list_project_artifacts(self, project_id: str) -> List[Artifact]:
        """列出项目的所有产物"""
        return [
            a for a in self.artifacts.values() 
            if a.project_id == project_id
        ]
    
    def get_version_history(self, artifact_id: str) -> List[Dict]:
        """获取版本历史"""
        artifact = self.get_artifact(artifact_id)
        if not artifact:
            return []
        
        return [
            {
                "version": v.version,
                "created_at": v.created_at,
                "status": v.status,
                "changes": v.changes,
                "content_hash": v.content_hash
            }
            for v in artifact.versions
        ]
    
    def update_status(self, artifact_id: str, version: str, status: ArtifactStatus):
        """更新版本状态"""
        artifact = self.get_artifact(artifact_id)
        if not artifact:
            return False
        
        for v in artifact.versions:
            if v.version == version:
                v.status = status.value
                self._save_metadata()
                return True
        
        return False
    
    def compare_versions(
        self,
        artifact_id: str,
        version1: str,
        version2: str
    ) -> Optional[Dict]:
        """比较两个版本"""
        artifact = self.get_artifact(artifact_id)
        if not artifact:
            return None
        
        v1_data = v2_data = None
        for v in artifact.versions:
            if v.version == version1:
                v1_data = v
            elif v.version == version2:
                v2_data = v
        
        if not v1_data or not v2_data:
            return None
        
        content1 = self.get_version_content(artifact_id, version1)
        content2 = self.get_version_content(artifact_id, version2)
        
        return {
            "version1": {
                "version": version1,
                "hash": v1_data.content_hash,
                "created_at": v1_data.created_at,
                "changes": v1_data.changes
            },
            "version2": {
                "version": version2,
                "hash": v2_data.content_hash,
                "created_at": v2_data.created_at,
                "changes": v2_data.changes
            },
            "identical": v1_data.content_hash == v2_data.content_hash,
            "size_diff": len(content2 or "") - len(content1 or "") if content1 and content2 else None
        }
    
    def cleanup_old_versions(
        self,
        artifact_id: str,
        keep_count: int = 10
    ) -> int:
        """清理旧版本，保留最近的 N 个"""
        artifact = self.get_artifact(artifact_id)
        if not artifact or len(artifact.versions) <= keep_count:
            return 0
        
        # 按版本号排序，保留最新的
        versions_to_remove = artifact.versions[:-keep_count]
        removed_count = 0
        
        for v in versions_to_remove:
            # 删除内容文件
            path = Path(v.content_path)
            if path.exists():
                path.unlink()
                removed_count += 1
        
        # 更新版本列表
        artifact.versions = artifact.versions[-keep_count:]
        self._save_metadata()
        
        return removed_count


# ============================================================
# 全局实例
# ============================================================

artifact_manager = ArtifactManager()


# ============================================================
# 使用示例
# ============================================================

if __name__ == "__main__":
    # 创建产物管理器
    manager = ArtifactManager()
    
    # 示例：创建产物
    print("创建产物示例...")
    artifact = manager.create_artifact(
        name="网页计算器 PRD",
        artifact_type=ArtifactType.PRD,
        project_id="calculator-demo",
        content="# PRD: 网页计算器\n\n## 背景\n实现一个计算器...",
        metadata={"author": "AI Agent"},
        changes="初始版本"
    )
    print(f"创建产物: {artifact.id}, 版本: {artifact.current_version}")
    
    # 添加新版本
    print("\n添加新版本...")
    new_version = manager.add_version(
        artifact_id=artifact.id,
        content="# PRD: 网页计算器 v2\n\n## 背景\n实现一个计算器...\n\n## 新增功能\n- 科学计算",
        changes="新增科学计算功能"
    )
    print(f"新版本: {new_version.version}")
    
    # 获取版本历史
    print("\n版本历史:")
    history = manager.get_version_history(artifact.id)
    for h in history:
        print(f"  - {h['version']}: {h['changes']} ({h['created_at']})")
    
    # 获取内容
    print("\n获取最新内容:")
    content = manager.get_version_content(artifact.id)
    print(content[:100] + "..." if content else "无内容")
    
    print("\n✅ 产物版本管理测试完成")
