#!/usr/bin/env python3
"""
AI Native 工作流 - 产物持久化存储系统（SQLite）
提供产物存储、版本追踪、历史查询等功能
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib


# ============================================================
# 枚举定义（与 artifact_manager.py 保持一致）
# ============================================================

class ArtifactStatus(Enum):
    """产物状态"""
    DRAFT = "draft"
    GENERATED = "generated"
    VALIDATED = "validated"
    APPROVED = "approved"
    RELEASED = "released"
    DEPRECATED = "deprecated"


class ArtifactType(Enum):
    """产物类型"""
    REQUIREMENT = "requirement"
    PRD = "prd"
    DESIGN = "design"
    CODE = "code"
    TEST = "test"
    RELEASE = "release"


# ============================================================
# 数据类定义
# ============================================================

@dataclass
class ArtifactVersion:
    """产物版本"""
    version: str
    created_at: str
    content_hash: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: str = ArtifactStatus.GENERATED.value
    changes: str = ""
    author: str = "AI Agent"


@dataclass
class Artifact:
    """产物"""
    id: str
    name: str
    type: str
    project_id: str
    project_type: str
    current_version: str = "0.0.0"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class WorkflowExecution:
    """工作流执行记录"""
    id: str
    project_id: str
    project_type: str
    requirement: str
    started_at: str
    completed_at: Optional[str] = None
    status: str = "running"
    error: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)


# ============================================================
# 数据库管理器
# ============================================================

class DatabaseManager:
    """SQLite 数据库管理器"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_dir = Path(__file__).parent / "data"
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(db_dir / "artifacts.db")
        
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            # 启用外键约束
            self.conn.execute("PRAGMA foreign_keys = ON")
        return self.conn
    
    def _init_database(self):
        """初始化数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 产物表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS artifacts (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            project_id TEXT NOT NULL,
            project_type TEXT NOT NULL,
            current_version TEXT DEFAULT '0.0.0',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """)
        
        # 产物版本表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS artifact_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            artifact_id TEXT NOT NULL,
            version TEXT NOT NULL,
            content TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            status TEXT DEFAULT 'generated',
            changes TEXT,
            author TEXT DEFAULT 'AI Agent',
            metadata TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (artifact_id) REFERENCES artifacts(id) ON DELETE CASCADE,
            UNIQUE(artifact_id, version)
        )
        """)
        
        # 工作流执行记录表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS workflow_executions (
            id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            project_type TEXT NOT NULL,
            requirement TEXT NOT NULL,
            started_at TEXT NOT NULL,
            completed_at TEXT,
            status TEXT DEFAULT 'running',
            error TEXT,
            metrics TEXT
        )
        """)
        
        # 质量评分表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS quality_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            artifact_version_id INTEGER NOT NULL,
            overall_score REAL NOT NULL,
            dimensions TEXT NOT NULL,
            suggestions TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (artifact_version_id) REFERENCES artifact_versions(id) ON DELETE CASCADE
        )
        """)
        
        # 创建索引
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_artifacts_project 
        ON artifacts(project_id)
        """)
        
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_artifact_versions_artifact 
        ON artifact_versions(artifact_id)
        """)
        
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_workflow_executions_project 
        ON workflow_executions(project_id)
        """)
        
        conn.commit()
    
    # ============================================================
    # 产物操作
    # ============================================================
    
    def create_artifact(
        self,
        name: str,
        artifact_type: ArtifactType,
        project_id: str,
        project_type: str,
        content: str,
        metadata: Dict = None,
        changes: str = "初始版本"
    ) -> Artifact:
        """创建新产物"""
        import uuid
        conn = self._get_connection()
        cursor = conn.cursor()
        
        artifact_id = f"{project_id}_{artifact_type.value}_{uuid.uuid4().hex[:8]}"
        content_hash = self._compute_hash(content)
        now = datetime.now().isoformat()
        
        # 插入产物记录
        cursor.execute("""
        INSERT INTO artifacts (id, name, type, project_id, project_type, current_version, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (artifact_id, name, artifact_type.value, project_id, project_type, "1.0.0", now, now))
        
        # 插入版本记录
        cursor.execute("""
        INSERT INTO artifact_versions (artifact_id, version, content, content_hash, status, changes, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (artifact_id, "1.0.0", content, content_hash, ArtifactStatus.GENERATED.value, 
              changes, json.dumps(metadata or {}, ensure_ascii=False), now))
        
        conn.commit()
        
        return Artifact(
            id=artifact_id,
            name=name,
            type=artifact_type.value,
            project_id=project_id,
            project_type=project_type,
            current_version="1.0.0",
            created_at=now,
            updated_at=now
        )
    
    def add_version(
        self,
        artifact_id: str,
        content: str,
        changes: str = "",
        is_major: bool = False,
        metadata: Dict = None
    ) -> Optional[Dict]:
        """添加新版本"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 获取当前产物
        cursor.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,))
        row = cursor.fetchone()
        if not row:
            return None
        
        current_version = row["current_version"]
        content_hash = self._compute_hash(content)
        
        # 检查最新版本内容是否相同
        cursor.execute("""
        SELECT content_hash FROM artifact_versions 
        WHERE artifact_id = ? 
        ORDER BY created_at DESC LIMIT 1
        """, (artifact_id,))
        last_version = cursor.fetchone()
        
        if last_version and last_version["content_hash"] == content_hash:
            return None  # 内容未变化
        
        # 计算新版本号
        new_version = self._bump_version(current_version, is_major)
        now = datetime.now().isoformat()
        
        # 插入新版本
        cursor.execute("""
        INSERT INTO artifact_versions (artifact_id, version, content, content_hash, status, changes, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (artifact_id, new_version, content, content_hash, ArtifactStatus.GENERATED.value,
              changes, json.dumps(metadata or {}, ensure_ascii=False), now))
        
        # 更新产物当前版本
        cursor.execute("""
        UPDATE artifacts SET current_version = ?, updated_at = ? WHERE id = ?
        """, (new_version, now, artifact_id))
        
        conn.commit()
        
        return {
            "version": new_version,
            "created_at": now,
            "content_hash": content_hash,
            "changes": changes
        }
    
    def get_artifact(self, artifact_id: str) -> Optional[Dict]:
        """获取产物"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_version_content(self, artifact_id: str, version: str = None) -> Optional[str]:
        """获取指定版本的内容"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if version is None:
            # 获取最新版本
            cursor.execute("""
            SELECT content FROM artifact_versions 
            WHERE artifact_id = ? 
            ORDER BY created_at DESC LIMIT 1
            """, (artifact_id,))
        else:
            cursor.execute("""
            SELECT content FROM artifact_versions 
            WHERE artifact_id = ? AND version = ?
            """, (artifact_id, version))
        
        row = cursor.fetchone()
        return row["content"] if row else None
    
    def list_project_artifacts(self, project_id: str, artifact_type: str = None) -> List[Dict]:
        """列出项目的所有产物"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if artifact_type:
            cursor.execute("""
            SELECT * FROM artifacts 
            WHERE project_id = ? AND type = ?
            ORDER BY created_at DESC
            """, (project_id, artifact_type))
        else:
            cursor.execute("""
            SELECT * FROM artifacts 
            WHERE project_id = ?
            ORDER BY created_at DESC
            """, (project_id,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_version_history(self, artifact_id: str) -> List[Dict]:
        """获取版本历史"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
        SELECT version, created_at, status, changes, content_hash 
        FROM artifact_versions 
        WHERE artifact_id = ?
        ORDER BY created_at DESC
        """, (artifact_id,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def update_status(self, artifact_id: str, version: str, status: ArtifactStatus) -> bool:
        """更新版本状态"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
        UPDATE artifact_versions SET status = ? 
        WHERE artifact_id = ? AND version = ?
        """, (status.value, artifact_id, version))
        
        conn.commit()
        return cursor.rowcount > 0
    
    # ============================================================
    # 工作流执行记录操作
    # ============================================================
    
    def create_execution(
        self,
        project_id: str,
        project_type: str,
        requirement: str
    ) -> WorkflowExecution:
        """创建工作流执行记录"""
        import uuid
        conn = self._get_connection()
        cursor = conn.cursor()
        
        execution_id = f"exec_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()
        
        cursor.execute("""
        INSERT INTO workflow_executions (id, project_id, project_type, requirement, started_at, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (execution_id, project_id, project_type, requirement, now, "running"))
        
        conn.commit()
        
        return WorkflowExecution(
            id=execution_id,
            project_id=project_id,
            project_type=project_type,
            requirement=requirement,
            started_at=now,
            status="running"
        )
    
    def complete_execution(
        self,
        execution_id: str,
        status: str = "completed",
        error: str = None,
        metrics: Dict = None
    ):
        """完成工作流执行"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        
        cursor.execute("""
        UPDATE workflow_executions 
        SET completed_at = ?, status = ?, error = ?, metrics = ?
        WHERE id = ?
        """, (now, status, error, json.dumps(metrics or {}, ensure_ascii=False), execution_id))
        
        conn.commit()
    
    def list_executions(self, project_id: str = None, limit: int = 50) -> List[Dict]:
        """列出工作流执行记录"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if project_id:
            cursor.execute("""
            SELECT * FROM workflow_executions 
            WHERE project_id = ?
            ORDER BY started_at DESC
            LIMIT ?
            """, (project_id, limit))
        else:
            cursor.execute("""
            SELECT * FROM workflow_executions 
            ORDER BY started_at DESC
            LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    # ============================================================
    # 质量评分操作
    # ============================================================
    
    def save_quality_score(
        self,
        artifact_id: str,
        version: str,
        overall_score: float,
        dimensions: Dict[str, float],
        suggestions: List[str] = None
    ):
        """保存质量评分"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 获取版本 ID
        cursor.execute("""
        SELECT id FROM artifact_versions 
        WHERE artifact_id = ? AND version = ?
        """, (artifact_id, version))
        
        row = cursor.fetchone()
        if not row:
            return
        
        version_id = row["id"]
        now = datetime.now().isoformat()
        
        cursor.execute("""
        INSERT INTO quality_scores (artifact_version_id, overall_score, dimensions, suggestions, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, (version_id, overall_score, 
              json.dumps(dimensions, ensure_ascii=False),
              json.dumps(suggestions or [], ensure_ascii=False),
              now))
        
        conn.commit()
    
    def get_quality_score(self, artifact_id: str, version: str = None) -> Optional[Dict]:
        """获取质量评分"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if version is None:
            # 获取最新版本的质量评分
            cursor.execute("""
            SELECT qs.* FROM quality_scores qs
            JOIN artifact_versions av ON qs.artifact_version_id = av.id
            WHERE av.artifact_id = ?
            ORDER BY av.created_at DESC LIMIT 1
            """, (artifact_id,))
        else:
            cursor.execute("""
            SELECT qs.* FROM quality_scores qs
            JOIN artifact_versions av ON qs.artifact_version_id = av.id
            WHERE av.artifact_id = ? AND av.version = ?
            """, (artifact_id, version))
        
        row = cursor.fetchone()
        if row:
            return {
                "overall_score": row["overall_score"],
                "dimensions": json.loads(row["dimensions"]),
                "suggestions": json.loads(row["suggestions"]),
                "created_at": row["created_at"]
            }
        return None
    
    # ============================================================
    # 统计查询
    # ============================================================
    
    def get_statistics(self, project_id: str = None) -> Dict:
        """获取统计数据"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # 产物统计
        if project_id:
            cursor.execute("""
            SELECT type, COUNT(*) as count FROM artifacts 
            WHERE project_id = ?
            GROUP BY type
            """, (project_id,))
        else:
            cursor.execute("""
            SELECT type, COUNT(*) as count FROM artifacts 
            GROUP BY type
            """)
        
        stats["artifacts_by_type"] = {row["type"]: row["count"] for row in cursor.fetchall()}
        
        # 执行统计
        if project_id:
            cursor.execute("""
            SELECT status, COUNT(*) as count FROM workflow_executions 
            WHERE project_id = ?
            GROUP BY status
            """, (project_id,))
        else:
            cursor.execute("""
            SELECT status, COUNT(*) as count FROM workflow_executions 
            GROUP BY status
            """)
        
        stats["executions_by_status"] = {row["status"]: row["count"] for row in cursor.fetchall()}
        
        # 质量评分统计
        cursor.execute("""
        SELECT AVG(overall_score) as avg_score FROM quality_scores
        """)
        row = cursor.fetchone()
        stats["avg_quality_score"] = row["avg_score"] if row and row["avg_score"] else 0
        
        return stats
    
    # ============================================================
    # 工具方法
    # ============================================================
    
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
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def __del__(self):
        """析构时关闭连接"""
        self.close()


# ============================================================
# 全局实例
# ============================================================

db_manager = DatabaseManager()


# ============================================================
# 使用示例
# ============================================================

if __name__ == "__main__":
    # 创建数据库管理器
    db = DatabaseManager()
    
    print("🧪 测试产物持久化存储系统\n")
    
    # 测试创建产物
    print("1. 创建产物...")
    artifact = db.create_artifact(
        name="网页计算器 PRD",
        artifact_type=ArtifactType.PRD,
        project_id="calculator-demo",
        project_type="calculator",
        content="# PRD: 网页计算器\n\n## 背景\n实现一个计算器...",
        metadata={"author": "AI Agent"}
    )
    print(f"✅ 创建产物: {artifact.id}, 版本: {artifact.current_version}\n")
    
    # 测试添加版本
    print("2. 添加新版本...")
    new_version = db.add_version(
        artifact_id=artifact.id,
        content="# PRD: 网页计算器 v2\n\n## 背景\n实现一个计算器...\n\n## 新增功能\n- 科学计算",
        changes="新增科学计算功能"
    )
    print(f"✅ 新版本: {new_version['version']}\n")
    
    # 测试版本历史
    print("3. 版本历史:")
    history = db.get_version_history(artifact.id)
    for h in history:
        print(f"  - {h['version']}: {h['changes']} ({h['created_at']})")
    print()
    
    # 测试获取内容
    print("4. 获取最新内容:")
    content = db.get_version_content(artifact.id)
    print(f"  {content[:80]}...\n")
    
    # 测试质量评分
    print("5. 保存质量评分...")
    db.save_quality_score(
        artifact_id=artifact.id,
        version=new_version["version"],
        overall_score=85.5,
        dimensions={"completeness": 90, "correctness": 85, "clarity": 82},
        suggestions=["建议添加更多示例", "建议补充边界情况"]
    )
    print("✅ 质量评分已保存\n")
    
    # 测试获取质量评分
    print("6. 获取质量评分:")
    score = db.get_quality_score(artifact.id)
    print(f"  总分: {score['overall_score']}")
    print(f"  维度: {score['dimensions']}")
    print(f"  建议: {score['suggestions']}\n")
    
    # 测试统计数据
    print("7. 统计数据:")
    stats = db.get_statistics("calculator-demo")
    print(f"  产物统计: {stats['artifacts_by_type']}")
    print(f"  执行统计: {stats['executions_by_status']}")
    print(f"  平均质量: {stats['avg_quality_score']:.1f}\n")
    
    print("✅ 所有测试通过！")
    
    # 关闭连接
    db.close()
