#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 人工审核系统
支持产物预览、审核操作、审核历史
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path

# 导入审计系统
try:
    from audit import (
        AuditActionType, AuditSeverity,
        get_audit_manager, log_review_complete
    )
    AUDIT_AVAILABLE = True
except ImportError:
    AUDIT_AVAILABLE = False
    print("⚠️ audit 模块未找到，跳过审核日志")


class ReviewStatus(Enum):
    """审核状态"""
    PENDING = "pending"          # 待审核
    APPROVED = "approved"        # 已通过
    REJECTED = "rejected"        # 已拒绝
    NEEDS_REVISION = "needs_revision"  # 需要修改
    IN_REVIEW = "in_review"      # 审核中


class ReviewDecision(Enum):
    """审核决定"""
    APPROVE = "approve"          # 通过
    REJECT = "reject"            # 拒绝
    REQUEST_CHANGES = "request_changes"  # 要求修改
    ESCALATE = "escalate"        # 升级审核


@dataclass
class ReviewComment:
    """审核评论"""
    id: str
    reviewer: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    position: Optional[Dict[str, int]] = None  # 行号、位置等
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'reviewer': self.reviewer,
            'content': self.content,
            'timestamp': self.timestamp,
            'position': self.position
        }


@dataclass
class ReviewRecord:
    """审核记录"""
    id: str
    artifact_id: str
    artifact_name: str
    artifact_type: str
    status: ReviewStatus
    decision: Optional[ReviewDecision] = None
    reviewer: Optional[str] = None
    comments: List[ReviewComment] = field(default_factory=list)
    review_started_at: Optional[str] = None
    review_completed_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'artifact_id': self.artifact_id,
            'artifact_name': self.artifact_name,
            'artifact_type': self.artifact_type,
            'status': self.status.value,
            'decision': self.decision.value if self.decision else None,
            'reviewer': self.reviewer,
            'comments': [c.to_dict() for c in self.comments],
            'review_started_at': self.review_started_at,
            'review_completed_at': self.review_completed_at,
            'metadata': self.metadata
        }


class ReviewManager:
    """审核管理器"""
    
    def __init__(self, storage_dir: Optional[Path] = None):
        self.storage_dir = storage_dir or Path(__file__).parent / "data" / "reviews"
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.reviews_file = self.storage_dir / "reviews.json"
        self._reviews: Dict[str, ReviewRecord] = {}
        self._load_reviews()
    
    def _load_reviews(self):
        """加载审核记录"""
        if self.reviews_file.exists():
            try:
                with open(self.reviews_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for review_id, review_data in data.items():
                        # 转换评论
                        comments = [
                            ReviewComment(**c) for c in review_data.get('comments', [])
                        ]
                        # 重建记录
                        self._reviews[review_id] = ReviewRecord(
                            id=review_data['id'],
                            artifact_id=review_data['artifact_id'],
                            artifact_name=review_data['artifact_name'],
                            artifact_type=review_data['artifact_type'],
                            status=ReviewStatus(review_data['status']),
                            decision=ReviewDecision(review_data['decision']) if review_data.get('decision') else None,
                            reviewer=review_data.get('reviewer'),
                            comments=comments,
                            review_started_at=review_data.get('review_started_at'),
                            review_completed_at=review_data.get('review_completed_at'),
                            metadata=review_data.get('metadata', {})
                        )
            except Exception as e:
                print(f"⚠️ 加载审核记录失败: {e}")
    
    def _save_reviews(self):
        """保存审核记录"""
        try:
            data = {rid: r.to_dict() for rid, r in self._reviews.items()}
            with open(self.reviews_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ 保存审核记录失败: {e}")
    
    def create_review(
        self,
        artifact_id: str,
        artifact_name: str,
        artifact_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ReviewRecord:
        """创建审核记录"""
        import uuid
        review_id = f"review_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
        
        review = ReviewRecord(
            id=review_id,
            artifact_id=artifact_id,
            artifact_name=artifact_name,
            artifact_type=artifact_type,
            status=ReviewStatus.PENDING,
            metadata=metadata or {}
        )
        
        self._reviews[review_id] = review
        self._save_reviews()
        
        print(f"✅ 创建审核记录: {review_id}")
        return review
    
    def start_review(self, review_id: str, reviewer: str) -> Optional[ReviewRecord]:
        """开始审核"""
        if review_id not in self._reviews:
            return None
        
        review = self._reviews[review_id]
        review.status = ReviewStatus.IN_REVIEW
        review.reviewer = reviewer
        review.review_started_at = datetime.now().isoformat()
        
        self._save_reviews()
        print(f"✅ 开始审核: {review_id} (审核人: {reviewer})")
        return review
    
    def complete_review(
        self,
        review_id: str,
        decision: ReviewDecision,
        comments: Optional[List[Dict[str, str]]] = None
    ) -> Optional[ReviewRecord]:
        """完成审核"""
        if review_id not in self._reviews:
            return None
        
        review = self._reviews[review_id]
        review.decision = decision
        review.review_completed_at = datetime.now().isoformat()
        
        # 根据决定设置状态
        if decision == ReviewDecision.APPROVE:
            review.status = ReviewStatus.APPROVED
        elif decision == ReviewDecision.REJECT:
            review.status = ReviewStatus.REJECTED
        elif decision == ReviewDecision.REQUEST_CHANGES:
            review.status = ReviewStatus.NEEDS_REVISION
        
        # 添加评论
        if comments:
            for comment_data in comments:
                comment = ReviewComment(
                    id=f"comment_{datetime.now().strftime('%Y%m%d%H%M%S')}_{len(review.comments)}",
                    reviewer=review.reviewer or "unknown",
                    content=comment_data.get('content', ''),
                    position=comment_data.get('position')
                )
                review.comments.append(comment)
        
        self._save_reviews()
        print(f"✅ 完成审核: {review_id} (决定: {decision.value})")
        
        # 记录审计日志
        if AUDIT_AVAILABLE:
            try:
                log_review_complete(
                    project_id=review.metadata.get("project_id"),
                    review_id=review_id,
                    artifact_id=review.artifact_id,
                    decision=decision.value,
                    reviewer=review.reviewer or "unknown",
                    comments_count=len(review.comments)
                )
            except Exception as e:
                print(f"⚠️ 记录审核审计日志失败: {e}")
        
        return review
    
    def add_comment(
        self,
        review_id: str,
        reviewer: str,
        content: str,
        position: Optional[Dict[str, int]] = None
    ) -> Optional[ReviewComment]:
        """添加评论"""
        if review_id not in self._reviews:
            return None
        
        review = self._reviews[review_id]
        comment = ReviewComment(
            id=f"comment_{datetime.now().strftime('%Y%m%d%H%M%S')}_{len(review.comments)}",
            reviewer=reviewer,
            content=content,
            position=position
        )
        
        review.comments.append(comment)
        self._save_reviews()
        
        print(f"✅ 添加评论到 {review_id}")
        return comment
    
    def get_review(self, review_id: str) -> Optional[ReviewRecord]:
        """获取审核记录"""
        return self._reviews.get(review_id)
    
    def get_reviews_by_artifact(self, artifact_id: str) -> List[ReviewRecord]:
        """获取产物的所有审核记录"""
        return [r for r in self._reviews.values() if r.artifact_id == artifact_id]
    
    def get_pending_reviews(self) -> List[ReviewRecord]:
        """获取待审核记录"""
        return [r for r in self._reviews.values() if r.status == ReviewStatus.PENDING]
    
    def get_reviews_by_status(self, status: ReviewStatus) -> List[ReviewRecord]:
        """按状态获取审核记录"""
        return [r for r in self._reviews.values() if r.status == status]
    
    def get_all_reviews(self, limit: int = 100) -> List[ReviewRecord]:
        """获取所有审核记录"""
        reviews = sorted(
            self._reviews.values(),
            key=lambda r: r.review_completed_at or r.review_started_at or "",
            reverse=True
        )
        return reviews[:limit]
    
    def get_review_stats(self) -> Dict[str, Any]:
        """获取审核统计"""
        reviews = list(self._reviews.values())
        
        return {
            'total': len(reviews),
            'pending': len([r for r in reviews if r.status == ReviewStatus.PENDING]),
            'in_review': len([r for r in reviews if r.status == ReviewStatus.IN_REVIEW]),
            'approved': len([r for r in reviews if r.status == ReviewStatus.APPROVED]),
            'rejected': len([r for r in reviews if r.status == ReviewStatus.REJECTED]),
            'needs_revision': len([r for r in reviews if r.status == ReviewStatus.NEEDS_REVISION])
        }
    
    def delete_review(self, review_id: str) -> bool:
        """删除审核记录"""
        if review_id not in self._reviews:
            return False
        
        del self._reviews[review_id]
        self._save_reviews()
        
        print(f"✅ 删除审核记录: {review_id}")
        return True


# ========== 全局审核管理器 ==========

_review_manager: Optional[ReviewManager] = None


def get_review_manager() -> ReviewManager:
    """获取全局审核管理器"""
    global _review_manager
    if _review_manager is None:
        _review_manager = ReviewManager()
    return _review_manager


# ========== 便捷函数 ==========

def create_review(*args, **kwargs):
    return get_review_manager().create_review(*args, **kwargs)


def start_review(*args, **kwargs):
    return get_review_manager().start_review(*args, **kwargs)


def complete_review(*args, **kwargs):
    return get_review_manager().complete_review(*args, **kwargs)


def add_comment(*args, **kwargs):
    return get_review_manager().add_comment(*args, **kwargs)


def get_review(*args, **kwargs):
    return get_review_manager().get_review(*args, **kwargs)


def get_pending_reviews(*args, **kwargs):
    return get_review_manager().get_pending_reviews(*args, **kwargs)


if __name__ == "__main__":
    # 测试审核系统
    print("🔍 测试审核系统...")
    
    manager = get_review_manager()
    
    # 创建审核
    review = manager.create_review(
        artifact_id="artifact_001",
        artifact_name="需求文档.md",
        artifact_type="requirement"
    )
    print(f"创建审核: {review.id}")
    
    # 开始审核
    manager.start_review(review.id, "reviewer_001")
    
    # 添加评论
    manager.add_comment(review.id, "reviewer_001", "需求描述清晰，但缺少边界条件")
    
    # 完成审核
    manager.complete_review(
        review.id,
        ReviewDecision.REQUEST_CHANGES,
        comments=[{"content": "请补充边界条件说明"}]
    )
    
    # 查看统计
    stats = manager.get_review_stats()
    print(f"审核统计: {stats}")
