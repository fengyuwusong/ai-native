#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 审计系统测试
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from datetime import datetime, timedelta

# 添加父目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from audit import (
    AuditManager, AuditLog, AuditStats,
    AuditActionType, AuditSeverity,
    get_audit_manager,
    log_workflow_start, log_workflow_complete, log_workflow_fail,
    log_artifact_create, log_artifact_update,
    log_review_complete,
    log_llm_call, log_llm_success, log_llm_fail
)


class TestAuditManager:
    """审计管理器测试"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        yield db_path
        # 清理
        try:
            os.unlink(db_path)
        except:
            pass
    
    @pytest.fixture
    def manager(self, temp_db):
        """创建审计管理器"""
        return AuditManager(db_path=temp_db)
    
    def test_init_database(self, manager):
        """测试数据库初始化"""
        # 验证表已创建
        conn = manager._get_connection()
        cursor = conn.cursor()
        
        # 检查 audit_logs 表
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='audit_logs'
        """)
        assert cursor.fetchone() is not None
        
        # 检查 audit_stats 表
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='audit_stats'
        """)
        assert cursor.fetchone() is not None
    
    def test_log_basic(self, manager):
        """测试基本日志记录"""
        log = manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="测试工作流开始",
            severity=AuditSeverity.INFO,
            project_id="test_project"
        )
        
        assert log.id is not None
        assert log.action_type == AuditActionType.WORKFLOW_START
        assert log.message == "测试工作流开始"
        assert log.severity == AuditSeverity.INFO
        assert log.project_id == "test_project"
        assert log.created_at is not None
    
    def test_log_with_details(self, manager):
        """测试带详细信息的日志记录"""
        log = manager.log(
            action_type=AuditActionType.ARTIFACT_CREATE,
            message="创建产物",
            severity=AuditSeverity.INFO,
            project_id="test_project",
            resource_type="artifact",
            resource_id="artifact_001",
            details={
                "artifact_name": "需求文档",
                "artifact_type": "requirement"
            },
            metadata={
                "user": "test_user"
            }
        )
        
        assert log.resource_type == "artifact"
        assert log.resource_id == "artifact_001"
        assert log.details["artifact_name"] == "需求文档"
        assert log.metadata["user"] == "test_user"
    
    def test_get_log(self, manager):
        """测试获取日志"""
        # 创建日志
        log = manager.log(
            action_type=AuditActionType.LLM_CALL,
            message="LLM 调用",
            severity=AuditSeverity.INFO
        )
        
        # 获取日志
        retrieved = manager.get_log(log.id)
        
        assert retrieved is not None
        assert retrieved["id"] == log.id
        assert retrieved["action_type"] == "llm_call"
        assert retrieved["message"] == "LLM 调用"
    
    def test_get_log_not_found(self, manager):
        """测试获取不存在的日志"""
        retrieved = manager.get_log("nonexistent_id")
        assert retrieved is None
    
    def test_list_logs(self, manager):
        """测试列出日志"""
        # 创建多条日志
        for i in range(5):
            manager.log(
                action_type=AuditActionType.WORKFLOW_START,
                message=f"工作流 {i}",
                severity=AuditSeverity.INFO,
                project_id=f"project_{i % 2}"  # 两个项目
            )
        
        # 列出所有日志
        logs = manager.list_logs()
        assert len(logs) == 5
        
        # 按项目筛选
        logs = manager.list_logs(project_id="project_0")
        assert len(logs) == 3  # project_0: i=0,2,4
        
        # 按操作类型筛选
        logs = manager.list_logs(action_type="workflow_start")
        assert len(logs) == 5
    
    def test_list_logs_with_time_range(self, manager):
        """测试按时间范围列出日志"""
        # 创建日志
        log = manager.log(
            action_type=AuditActionType.ARTIFACT_CREATE,
            message="产物创建",
            severity=AuditSeverity.INFO
        )
        
        # 查询时间范围
        now = datetime.now()
        start = (now - timedelta(hours=1)).isoformat()
        end = (now + timedelta(hours=1)).isoformat()
        
        logs = manager.list_logs(start_time=start, end_time=end)
        assert len(logs) >= 1
        
        # 查询过去的时间范围（应该为空）
        start = (now - timedelta(days=2)).isoformat()
        end = (now - timedelta(days=1)).isoformat()
        
        logs = manager.list_logs(start_time=start, end_time=end)
        assert len(logs) == 0
    
    def test_list_logs_with_pagination(self, manager):
        """测试分页查询"""
        # 创建多条日志
        for i in range(10):
            manager.log(
                action_type=AuditActionType.WORKFLOW_START,
                message=f"工作流 {i}",
                severity=AuditSeverity.INFO
            )
        
        # 测试分页
        page1 = manager.list_logs(limit=5, offset=0)
        assert len(page1) == 5
        
        page2 = manager.list_logs(limit=5, offset=5)
        assert len(page2) == 5
        
        # 验证顺序（应该按时间倒序）
        assert page1[0]["created_at"] >= page1[-1]["created_at"]
    
    def test_get_stats(self, manager):
        """测试获取统计"""
        # 创建不同类型的日志
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="工作流开始",
            severity=AuditSeverity.INFO,
            project_id="project_a"
        )
        manager.log(
            action_type=AuditActionType.WORKFLOW_COMPLETE,
            message="工作流完成",
            severity=AuditSeverity.INFO,
            project_id="project_a"
        )
        manager.log(
            action_type=AuditActionType.LLM_FAIL,
            message="LLM 调用失败",
            severity=AuditSeverity.ERROR,
            project_id="project_b"
        )
        
        # 获取统计
        stats = manager.get_stats()
        
        assert stats.total_logs == 3
        assert "workflow_start" in stats.by_action_type
        assert "workflow_complete" in stats.by_action_type
        assert "llm_fail" in stats.by_action_type
        assert "error" in stats.by_severity
        assert "info" in stats.by_severity
    
    def test_get_stats_with_project_filter(self, manager):
        """测试按项目筛选统计"""
        # 创建日志
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="工作流 1",
            severity=AuditSeverity.INFO,
            project_id="project_a"
        )
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="工作流 2",
            severity=AuditSeverity.INFO,
            project_id="project_b"
        )
        
        # 按项目筛选
        stats = manager.get_stats(project_id="project_a")
        
        assert stats.total_logs == 1
        assert "project_a" in stats.by_project or stats.by_project.get("project_a") == 1
    
    def test_export_logs_json(self, manager):
        """测试导出 JSON 格式日志"""
        # 创建日志
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="测试日志",
            severity=AuditSeverity.INFO
        )
        
        # 导出
        export = manager.export_logs(format="json")
        
        # 验证
        logs = json.loads(export)
        assert isinstance(logs, list)
        assert len(logs) >= 1
        assert logs[0]["action_type"] == "workflow_start"
    
    def test_export_logs_csv(self, manager):
        """测试导出 CSV 格式日志"""
        # 创建日志
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="测试日志",
            severity=AuditSeverity.INFO
        )
        
        # 导出
        export = manager.export_logs(format="csv")
        
        # 验证
        assert "id" in export
        assert "action_type" in export
        assert "message" in export
    
    def test_cleanup_old_logs(self, manager):
        """测试清理旧日志"""
        # 创建日志
        manager.log(
            action_type=AuditActionType.WORKFLOW_START,
            message="测试日志",
            severity=AuditSeverity.INFO
        )
        
        # 清理（保留 0 天，会删除所有日志）
        deleted = manager.cleanup_old_logs(days=0)
        
        # 验证
        assert deleted >= 0  # 可能删除了日志
        
        # 验证日志已被删除
        logs = manager.list_logs(limit=100)
        assert len(logs) == 0 or all(
            datetime.fromisoformat(log["created_at"]) > 
            datetime.now() - timedelta(days=0)
            for log in logs
        )


class TestAuditConvenienceFunctions:
    """便捷函数测试"""
    
    @pytest.fixture
    def temp_db(self):
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        yield db_path
        try:
            os.unlink(db_path)
        except:
            pass
    
    @pytest.fixture
    def manager(self, temp_db):
        """创建审计管理器"""
        # 设置全局管理器
        import audit
        audit._audit_manager = AuditManager(db_path=temp_db)
        return audit._audit_manager
    
    def test_log_workflow_start(self, manager):
        """测试记录工作流开始"""
        log = log_workflow_start(
            project_id="test_project",
            workflow_id="wf_001",
            requirement="实现一个计算器",
            project_type="calculator"
        )
        
        assert log.action_type == AuditActionType.WORKFLOW_START
        assert log.project_id == "test_project"
        assert log.resource_type == "workflow"
        assert log.resource_id == "wf_001"
        assert "实现一个计算器" in log.details["requirement"]
    
    def test_log_workflow_complete(self, manager):
        """测试记录工作流完成"""
        log = log_workflow_complete(
            project_id="test_project",
            workflow_id="wf_001",
            artifacts=["需求文档", "PRD", "代码"],
            metrics={"duration_ms": 5000}
        )
        
        assert log.action_type == AuditActionType.WORKFLOW_COMPLETE
        assert log.details["artifacts"] == ["需求文档", "PRD", "代码"]
        assert log.details["metrics"]["duration_ms"] == 5000
    
    def test_log_workflow_fail(self, manager):
        """测试记录工作流失败"""
        log = log_workflow_fail(
            project_id="test_project",
            workflow_id="wf_001",
            error_message="LLM 调用失败",
            error_details={"provider": "anthropic"}
        )
        
        assert log.action_type == AuditActionType.WORKFLOW_FAIL
        assert log.severity == AuditSeverity.ERROR
        assert "LLM 调用失败" in log.message
    
    def test_log_artifact_create(self, manager):
        """测试记录产物创建"""
        log = log_artifact_create(
            project_id="test_project",
            artifact_id="artifact_001",
            artifact_name="需求文档",
            artifact_type="requirement"
        )
        
        assert log.action_type == AuditActionType.ARTIFACT_CREATE
        assert log.resource_type == "artifact"
        assert log.resource_id == "artifact_001"
        assert log.details["artifact_name"] == "需求文档"
    
    def test_log_artifact_update(self, manager):
        """测试记录产物更新"""
        log = log_artifact_update(
            project_id="test_project",
            artifact_id="artifact_001",
            artifact_name="需求文档",
            version="1.1.0",
            changes="添加了边界条件"
        )
        
        assert log.action_type == AuditActionType.ARTIFACT_UPDATE
        assert log.details["version"] == "1.1.0"
        assert log.details["changes"] == "添加了边界条件"
    
    def test_log_review_complete(self, manager):
        """测试记录审核完成"""
        log = log_review_complete(
            project_id="test_project",
            review_id="review_001",
            artifact_id="artifact_001",
            decision="approve",
            reviewer="reviewer_001",
            comments_count=2
        )
        
        assert log.action_type == AuditActionType.REVIEW_COMPLETE
        assert log.user_id == "reviewer_001"
        assert log.details["decision"] == "approve"
        assert log.severity == AuditSeverity.INFO  # approve 是 INFO
    
    def test_log_review_complete_reject(self, manager):
        """测试记录审核拒绝"""
        log = log_review_complete(
            project_id="test_project",
            review_id="review_001",
            artifact_id="artifact_001",
            decision="reject",
            reviewer="reviewer_001"
        )
        
        assert log.action_type == AuditActionType.REVIEW_COMPLETE
        assert log.details["decision"] == "reject"
        assert log.severity == AuditSeverity.WARNING  # reject 是 WARNING
    
    def test_log_llm_call(self, manager):
        """测试记录 LLM 调用"""
        log = log_llm_call(
            project_id="test_project",
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            stage="requirement",
            prompt_preview="请生成需求文档..."
        )
        
        assert log.action_type == AuditActionType.LLM_CALL
        assert log.details["provider"] == "anthropic"
        assert log.details["model"] == "claude-sonnet-4-20250514"
        assert log.details["stage"] == "requirement"
    
    def test_log_llm_success(self, manager):
        """测试记录 LLM 调用成功"""
        log = log_llm_success(
            project_id="test_project",
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            stage="requirement",
            response_time_ms=1500,
            tokens_used=500
        )
        
        assert log.action_type == AuditActionType.LLM_SUCCESS
        assert log.details["response_time_ms"] == 1500
        assert log.details["tokens_used"] == 500
    
    def test_log_llm_fail(self, manager):
        """测试记录 LLM 调用失败"""
        log = log_llm_fail(
            project_id="test_project",
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            stage="requirement",
            error_message="API 限流",
            fallback_used=True
        )
        
        assert log.action_type == AuditActionType.LLM_FALLBACK
        assert log.severity == AuditSeverity.WARNING  # fallback 是 WARNING
        assert log.details["fallback_used"] is True
    
    def test_log_llm_fail_no_fallback(self, manager):
        """测试记录 LLM 调用失败（无降级）"""
        log = log_llm_fail(
            project_id="test_project",
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            stage="requirement",
            error_message="API Key 无效",
            fallback_used=False
        )
        
        assert log.action_type == AuditActionType.LLM_FAIL
        assert log.severity == AuditSeverity.ERROR  # 无降级是 ERROR


class TestAuditActionType:
    """操作类型枚举测试"""
    
    def test_action_types_exist(self):
        """测试所有操作类型存在"""
        assert AuditActionType.WORKFLOW_START.value == "workflow_start"
        assert AuditActionType.WORKFLOW_COMPLETE.value == "workflow_complete"
        assert AuditActionType.WORKFLOW_FAIL.value == "workflow_fail"
        assert AuditActionType.ARTIFACT_CREATE.value == "artifact_create"
        assert AuditActionType.ARTIFACT_UPDATE.value == "artifact_update"
        assert AuditActionType.REVIEW_COMPLETE.value == "review_complete"
        assert AuditActionType.LLM_CALL.value == "llm_call"
        assert AuditActionType.LLM_SUCCESS.value == "llm_success"
        assert AuditActionType.LLM_FAIL.value == "llm_fail"


class TestAuditSeverity:
    """严重级别枚举测试"""
    
    def test_severities_exist(self):
        """测试所有严重级别存在"""
        assert AuditSeverity.INFO.value == "info"
        assert AuditSeverity.WARNING.value == "warning"
        assert AuditSeverity.ERROR.value == "error"
        assert AuditSeverity.CRITICAL.value == "critical"


class TestAuditLog:
    """审计日志数据类测试"""
    
    def test_to_dict(self):
        """测试转换为字典"""
        log = AuditLog(
            id="test_id",
            action_type=AuditActionType.WORKFLOW_START,
            severity=AuditSeverity.INFO,
            message="测试消息",
            project_id="test_project",
            details={"key": "value"}
        )
        
        result = log.to_dict()
        
        assert result["id"] == "test_id"
        assert result["action_type"] == "workflow_start"
        assert result["severity"] == "info"
        assert result["message"] == "测试消息"
        assert result["project_id"] == "test_project"
        assert result["details"] == {"key": "value"}


class TestAuditStats:
    """审计统计数据类测试"""
    
    def test_to_dict(self):
        """测试转换为字典"""
        stats = AuditStats(
            period_start="2024-01-01",
            period_end="2024-01-31",
            total_logs=100,
            by_action_type={"workflow_start": 50, "artifact_create": 50},
            by_severity={"info": 90, "error": 10}
        )
        
        result = stats.to_dict()
        
        assert result["period_start"] == "2024-01-01"
        assert result["period_end"] == "2024-01-31"
        assert result["total_logs"] == 100
        assert result["by_action_type"]["workflow_start"] == 50


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
