#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 审计日志记录系统
记录所有工作流执行、产物生成、审核操作、LLM 调用等
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import uuid


class AuditActionType(Enum):
    """审计操作类型"""
    # 工作流相关
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_FAIL = "workflow_fail"
    
    # 产物相关
    ARTIFACT_CREATE = "artifact_create"
    ARTIFACT_UPDATE = "artifact_update"
    ARTIFACT_DELETE = "artifact_delete"
    ARTIFACT_VERSION_ADD = "artifact_version_add"
    
    # 审核相关
    REVIEW_CREATE = "review_create"
    REVIEW_START = "review_start"
    REVIEW_COMPLETE = "review_complete"
    REVIEW_COMMENT = "review_comment"
    
    # LLM 相关
    LLM_CALL = "llm_call"
    LLM_SUCCESS = "llm_success"
    LLM_FAIL = "llm_fail"
    LLM_FALLBACK = "llm_fallback"
    
    # 系统相关
    SYSTEM_START = "system_start"
    SYSTEM_STOP = "system_stop"
    SYSTEM_ERROR = "system_error"


class AuditSeverity(Enum):
    """审计日志严重级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AuditLog:
    """审计日志"""
    id: str
    action_type: AuditActionType
    severity: AuditSeverity
    message: str
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'action_type': self.action_type.value,
            'severity': self.severity.value,
            'message': self.message,
            'project_id': self.project_id,
            'user_id': self.user_id,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'details': self.details,
            'metadata': self.metadata,
            'created_at': self.created_at
        }


@dataclass
class AuditStats:
    """审计统计数据"""
    period_start: str
    period_end: str
    total_logs: int = 0
    by_action_type: Dict[str, int] = field(default_factory=dict)
    by_severity: Dict[str, int] = field(default_factory=dict)
    by_project: Dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'period_start': self.period_start,
            'period_end': self.period_end,
            'total_logs': self.total_logs,
            'by_action_type': self.by_action_type,
            'by_severity': self.by_severity,
            'by_project': self.by_project
        }


class AuditManager:
    """审计管理器"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_dir = Path(__file__).parent / "data"
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(db_dir / "audit.db")
        
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
        return self.conn
    
    def _init_database(self):
        """初始化数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 审计日志表
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            action_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            project_id TEXT,
            user_id TEXT,
            resource_type TEXT,
            resource_id TEXT,
            details TEXT,
            metadata TEXT,
            created_at TEXT NOT NULL
        )
        """)
        
        # 审计统计表（按天汇总）
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            action_type TEXT NOT NULL,
            count INTEGER DEFAULT 1,
            updated_at TEXT NOT NULL,
            UNIQUE(date, action_type)
        )
        """)
        
        # 创建索引
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at 
        ON audit_logs(created_at)
        """)
        
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_logs_action_type 
        ON audit_logs(action_type)
        """)
        
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_logs_project_id 
        ON audit_logs(project_id)
        """)
        
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_audit_logs_severity 
        ON audit_logs(severity)
        """)
        
        conn.commit()
    
    def log(
        self,
        action_type: AuditActionType,
        message: str,
        severity: AuditSeverity = AuditSeverity.INFO,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        记录审计日志
        
        Args:
            action_type: 操作类型
            message: 日志消息
            severity: 严重级别
            project_id: 项目 ID
            user_id: 用户 ID
            resource_type: 资源类型（artifact, workflow, review 等）
            resource_id: 资源 ID
            details: 详细信息
            metadata: 元数据
        
        Returns:
            审计日志对象
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        log_id = f"audit_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
        now = datetime.now().isoformat()
        
        audit_log = AuditLog(
            id=log_id,
            action_type=action_type,
            severity=severity,
            message=message,
            project_id=project_id,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            metadata=metadata or {},
            created_at=now
        )
        
        cursor.execute("""
        INSERT INTO audit_logs (
            id, action_type, severity, message, project_id, user_id,
            resource_type, resource_id, details, metadata, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            audit_log.id,
            audit_log.action_type.value,
            audit_log.severity.value,
            audit_log.message,
            audit_log.project_id,
            audit_log.user_id,
            audit_log.resource_type,
            audit_log.resource_id,
            json.dumps(audit_log.details, ensure_ascii=False),
            json.dumps(audit_log.metadata, ensure_ascii=False),
            audit_log.created_at
        ))
        
        # 更新统计
        self._update_stats(action_type)
        
        conn.commit()
        
        return audit_log
    
    def _update_stats(self, action_type: AuditActionType):
        """更新统计数据"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        now = datetime.now().isoformat()
        
        # 尝试插入或更新
        cursor.execute("""
        INSERT INTO audit_stats (date, action_type, count, updated_at)
        VALUES (?, ?, 1, ?)
        ON CONFLICT(date, action_type) 
        DO UPDATE SET count = count + 1, updated_at = ?
        """, (today, action_type.value, now, now))
        
        conn.commit()
    
    def get_log(self, log_id: str) -> Optional[Dict[str, Any]]:
        """获取单条审计日志"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (log_id,))
        row = cursor.fetchone()
        
        if row:
            return self._row_to_dict(row)
        return None
    
    def list_logs(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        project_id: Optional[str] = None,
        action_type: Optional[str] = None,
        severity: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        查询审计日志
        
        Args:
            start_time: 开始时间 (ISO 格式)
            end_time: 结束时间 (ISO 格式)
            project_id: 项目 ID
            action_type: 操作类型
            severity: 严重级别
            resource_type: 资源类型
            resource_id: 资源 ID
            limit: 返回数量限制
            offset: 偏移量
        
        Returns:
            审计日志列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM audit_logs WHERE 1=1"
        params = []
        
        if start_time:
            query += " AND created_at >= ?"
            params.append(start_time)
        
        if end_time:
            query += " AND created_at <= ?"
            params.append(end_time)
        
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        
        if action_type:
            query += " AND action_type = ?"
            params.append(action_type)
        
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        
        if resource_type:
            query += " AND resource_type = ?"
            params.append(resource_type)
        
        if resource_id:
            query += " AND resource_id = ?"
            params.append(resource_id)
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [self._row_to_dict(row) for row in rows]
    
    def get_stats(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        project_id: Optional[str] = None
    ) -> AuditStats:
        """
        获取审计统计
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            project_id: 项目 ID
        
        Returns:
            审计统计数据
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 默认统计最近 7 天
        if not start_date:
            start_date = (datetime.now() - __import__('datetime').timedelta(days=7)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        # 基础查询条件
        base_query = "SELECT * FROM audit_logs WHERE DATE(created_at) >= ? AND DATE(created_at) <= ?"
        base_params = [start_date, end_date]
        
        if project_id:
            base_query += " AND project_id = ?"
            base_params.append(project_id)
        
        # 统计总数
        cursor.execute(f"SELECT COUNT(*) as count FROM ({base_query})", base_params)
        total_logs = cursor.fetchone()['count']
        
        # 按操作类型统计
        cursor.execute(
            f"SELECT action_type, COUNT(*) as count FROM ({base_query}) GROUP BY action_type",
            base_params
        )
        by_action_type = {row['action_type']: row['count'] for row in cursor.fetchall()}
        
        # 按严重级别统计
        cursor.execute(
            f"SELECT severity, COUNT(*) as count FROM ({base_query}) GROUP BY severity",
            base_params
        )
        by_severity = {row['severity']: row['count'] for row in cursor.fetchall()}
        
        # 按项目统计
        cursor.execute(
            f"SELECT project_id, COUNT(*) as count FROM ({base_query}) WHERE project_id IS NOT NULL GROUP BY project_id",
            base_params
        )
        by_project = {row['project_id']: row['count'] for row in cursor.fetchall()}
        
        return AuditStats(
            period_start=start_date,
            period_end=end_date,
            total_logs=total_logs,
            by_action_type=by_action_type,
            by_severity=by_severity,
            by_project=by_project
        )
    
    def export_logs(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        project_id: Optional[str] = None,
        action_type: Optional[str] = None,
        format: str = "json"
    ) -> str:
        """
        导出审计日志
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            project_id: 项目 ID
            action_type: 操作类型
            format: 导出格式 (json, csv)
        
        Returns:
            导出的内容字符串
        """
        logs = self.list_logs(
            start_time=start_time,
            end_time=end_time,
            project_id=project_id,
            action_type=action_type,
            limit=10000  # 导出时放宽限制
        )
        
        if format == "json":
            return json.dumps(logs, ensure_ascii=False, indent=2)
        elif format == "csv":
            import io
            import csv
            
            output = io.StringIO()
            if logs:
                writer = csv.DictWriter(output, fieldnames=logs[0].keys())
                writer.writeheader()
                writer.writerows(logs)
            
            return output.getvalue()
        else:
            raise ValueError(f"不支持的导出格式: {format}")
    
    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """将数据库行转换为字典"""
        return {
            'id': row['id'],
            'action_type': row['action_type'],
            'severity': row['severity'],
            'message': row['message'],
            'project_id': row['project_id'],
            'user_id': row['user_id'],
            'resource_type': row['resource_type'],
            'resource_id': row['resource_id'],
            'details': json.loads(row['details']) if row['details'] else {},
            'metadata': json.loads(row['metadata']) if row['metadata'] else {},
            'created_at': row['created_at']
        }
    
    def cleanup_old_logs(self, days: int = 90) -> int:
        """
        清理旧日志
        
        Args:
            days: 保留天数
        
        Returns:
            删除的记录数
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - __import__('datetime').timedelta(days=days)).isoformat()
        
        cursor.execute(
            "DELETE FROM audit_logs WHERE created_at < ?",
            (cutoff_date,)
        )
        
        deleted_count = cursor.rowcount
        conn.commit()
        
        return deleted_count
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def __del__(self):
        """析构时关闭连接"""
        self.close()


# ========== 全局审计管理器 ==========

_audit_manager: Optional[AuditManager] = None


def get_audit_manager() -> AuditManager:
    """获取全局审计管理器"""
    global _audit_manager
    if _audit_manager is None:
        _audit_manager = AuditManager()
    return _audit_manager


# ========== 便捷记录函数 ==========

def log_workflow_start(
    project_id: str,
    workflow_id: str,
    requirement: str,
    project_type: str = None,
    user_id: str = None
) -> AuditLog:
    """记录工作流开始"""
    return get_audit_manager().log(
        action_type=AuditActionType.WORKFLOW_START,
        message=f"工作流开始: {workflow_id}",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        user_id=user_id,
        resource_type="workflow",
        resource_id=workflow_id,
        details={
            "requirement": requirement[:500],  # 限制长度
            "project_type": project_type
        }
    )


def log_workflow_complete(
    project_id: str,
    workflow_id: str,
    artifacts: List[str] = None,
    metrics: Dict[str, Any] = None,
    user_id: str = None
) -> AuditLog:
    """记录工作流完成"""
    return get_audit_manager().log(
        action_type=AuditActionType.WORKFLOW_COMPLETE,
        message=f"工作流完成: {workflow_id}",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        user_id=user_id,
        resource_type="workflow",
        resource_id=workflow_id,
        details={
            "artifacts": artifacts or [],
            "metrics": metrics or {}
        }
    )


def log_workflow_fail(
    project_id: str,
    workflow_id: str,
    error_message: str,
    error_details: Dict[str, Any] = None,
    user_id: str = None
) -> AuditLog:
    """记录工作流失败"""
    return get_audit_manager().log(
        action_type=AuditActionType.WORKFLOW_FAIL,
        message=f"工作流失败: {workflow_id} - {error_message}",
        severity=AuditSeverity.ERROR,
        project_id=project_id,
        user_id=user_id,
        resource_type="workflow",
        resource_id=workflow_id,
        details={
            "error_message": error_message,
            "error_details": error_details or {}
        }
    )


def log_artifact_create(
    project_id: str,
    artifact_id: str,
    artifact_name: str,
    artifact_type: str,
    user_id: str = None
) -> AuditLog:
    """记录产物创建"""
    return get_audit_manager().log(
        action_type=AuditActionType.ARTIFACT_CREATE,
        message=f"产物创建: {artifact_name} ({artifact_type})",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        user_id=user_id,
        resource_type="artifact",
        resource_id=artifact_id,
        details={
            "artifact_name": artifact_name,
            "artifact_type": artifact_type
        }
    )


def log_artifact_update(
    project_id: str,
    artifact_id: str,
    artifact_name: str,
    version: str,
    changes: str = None,
    user_id: str = None
) -> AuditLog:
    """记录产物更新"""
    return get_audit_manager().log(
        action_type=AuditActionType.ARTIFACT_UPDATE,
        message=f"产物更新: {artifact_name} v{version}",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        user_id=user_id,
        resource_type="artifact",
        resource_id=artifact_id,
        details={
            "artifact_name": artifact_name,
            "version": version,
            "changes": changes
        }
    )


def log_review_complete(
    project_id: str,
    review_id: str,
    artifact_id: str,
    decision: str,
    reviewer: str,
    comments_count: int = 0
) -> AuditLog:
    """记录审核完成"""
    severity = AuditSeverity.INFO if decision == "approve" else AuditSeverity.WARNING
    
    return get_audit_manager().log(
        action_type=AuditActionType.REVIEW_COMPLETE,
        message=f"审核完成: {review_id} - {decision}",
        severity=severity,
        project_id=project_id,
        user_id=reviewer,
        resource_type="review",
        resource_id=review_id,
        details={
            "artifact_id": artifact_id,
            "decision": decision,
            "comments_count": comments_count
        }
    )


def log_llm_call(
    project_id: str,
    provider: str,
    model: str,
    stage: str,
    prompt_preview: str = None,
    user_id: str = None
) -> AuditLog:
    """记录 LLM 调用"""
    return get_audit_manager().log(
        action_type=AuditActionType.LLM_CALL,
        message=f"LLM 调用: {provider}/{model} - {stage}",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        user_id=user_id,
        resource_type="llm",
        resource_id=None,
        details={
            "provider": provider,
            "model": model,
            "stage": stage,
            "prompt_preview": prompt_preview[:200] if prompt_preview else None
        }
    )


def log_llm_success(
    project_id: str,
    provider: str,
    model: str,
    stage: str,
    response_time_ms: float = None,
    tokens_used: int = None
) -> AuditLog:
    """记录 LLM 调用成功"""
    return get_audit_manager().log(
        action_type=AuditActionType.LLM_SUCCESS,
        message=f"LLM 调用成功: {provider}/{model} - {stage}",
        severity=AuditSeverity.INFO,
        project_id=project_id,
        resource_type="llm",
        details={
            "provider": provider,
            "model": model,
            "stage": stage,
            "response_time_ms": response_time_ms,
            "tokens_used": tokens_used
        }
    )


def log_llm_fail(
    project_id: str,
    provider: str,
    model: str,
    stage: str,
    error_message: str,
    fallback_used: bool = False
) -> AuditLog:
    """记录 LLM 调用失败"""
    action_type = AuditActionType.LLM_FALLBACK if fallback_used else AuditActionType.LLM_FAIL
    severity = AuditSeverity.WARNING if fallback_used else AuditSeverity.ERROR
    
    return get_audit_manager().log(
        action_type=action_type,
        message=f"LLM 调用{'降级' if fallback_used else '失败'}: {provider}/{model} - {error_message}",
        severity=severity,
        project_id=project_id,
        resource_type="llm",
        details={
            "provider": provider,
            "model": model,
            "stage": stage,
            "error_message": error_message,
            "fallback_used": fallback_used
        }
    )


if __name__ == "__main__":
    # 测试审计系统
    print("🔍 测试审计系统...\n")
    
    manager = get_audit_manager()
    
    # 记录工作流开始
    log1 = log_workflow_start(
        project_id="test_project",
        workflow_id="wf_001",
        requirement="实现一个网页计算器",
        project_type="calculator"
    )
    print(f"✅ 记录工作流开始: {log1.id}")
    
    # 记录 LLM 调用
    log2 = log_llm_call(
        project_id="test_project",
        provider="anthropic",
        model="claude-sonnet-4-20250514",
        stage="requirement"
    )
    print(f"✅ 记录 LLM 调用: {log2.id}")
    
    # 记录产物创建
    log3 = log_artifact_create(
        project_id="test_project",
        artifact_id="artifact_001",
        artifact_name="需求文档",
        artifact_type="requirement"
    )
    print(f"✅ 记录产物创建: {log3.id}")
    
    # 记录审核完成
    log4 = log_review_complete(
        project_id="test_project",
        review_id="review_001",
        artifact_id="artifact_001",
        decision="approve",
        reviewer="reviewer_001"
    )
    print(f"✅ 记录审核完成: {log4.id}")
    
    # 记录工作流完成
    log5 = log_workflow_complete(
        project_id="test_project",
        workflow_id="wf_001",
        artifacts=["需求文档", "PRD", "设计文档", "代码"],
        metrics={"duration_ms": 5000}
    )
    print(f"✅ 记录工作流完成: {log5.id}")
    
    # 查询日志
    print("\n📋 查询日志:")
    logs = manager.list_logs(project_id="test_project", limit=10)
    for log in logs:
        print(f"  - [{log['created_at']}] {log['action_type']}: {log['message']}")
    
    # 获取统计
    print("\n📊 审计统计:")
    stats = manager.get_stats()
    print(f"  总数: {stats.total_logs}")
    print(f"  按操作类型: {stats.by_action_type}")
    print(f"  按严重级别: {stats.by_severity}")
    
    # 导出日志
    print("\n📤 导出日志 (JSON):")
    export = manager.export_logs(project_id="test_project", format="json")
    print(f"  {export[:200]}...")
    
    print("\n✅ 审计系统测试完成")
