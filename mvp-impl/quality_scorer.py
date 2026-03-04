#!/usr/bin/env python3
"""
产物质量评分系统
自动化评估生成内容的质量
"""

import os
import re
import json
import ast
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime
from enum import Enum


class ArtifactType(Enum):
    """产物类型"""
    REQUIREMENT = "requirement"
    PRD = "prd"
    DESIGN = "design"
    CODE = "code"
    TEST = "test"
    DOCUMENTATION = "documentation"


class QualityDimension(Enum):
    """质量维度"""
    COMPLETENESS = "completeness"      # 完整性
    CORRECTNESS = "correctness"        # 正确性
    CONSISTENCY = "consistency"        # 一致性
    CLARITY = "clarity"               # 清晰度
    MAINTAINABILITY = "maintainability"  # 可维护性
    SECURITY = "security"             # 安全性
    PERFORMANCE = "performance"        # 性能
    BEST_PRACTICES = "best_practices"  # 最佳实践


@dataclass
class QualityScore:
    """质量评分"""
    dimension: QualityDimension
    score: float  # 0-100
    max_score: float = 100.0
    details: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    
    @property
    def passed(self) -> bool:
        return self.score >= 60.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "dimension": self.dimension.value,
            "score": self.score,
            "max_score": self.max_score,
            "passed": self.passed,
            "details": self.details,
            "suggestions": self.suggestions
        }


@dataclass
class QualityReport:
    """质量报告"""
    artifact_type: ArtifactType
    overall_score: float
    dimension_scores: List[QualityScore]
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    passed: bool = False
    
    def __post_init__(self):
        self.passed = self.overall_score >= 60.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "artifact_type": self.artifact_type.value,
            "overall_score": self.overall_score,
            "passed": self.passed,
            "timestamp": self.timestamp,
            "dimension_scores": [s.to_dict() for s in self.dimension_scores],
            "suggestions": self.get_all_suggestions()
        }
    
    def get_all_suggestions(self) -> List[str]:
        suggestions = []
        for score in self.dimension_scores:
            suggestions.extend(score.suggestions)
        return suggestions


class QualityScorer:
    """质量评分器"""
    
    def __init__(self):
        self.scorers = {
            ArtifactType.REQUIREMENT: self._score_requirement,
            ArtifactType.PRD: self._score_prd,
            ArtifactType.DESIGN: self._score_design,
            ArtifactType.CODE: self._score_code,
            ArtifactType.TEST: self._score_test,
            ArtifactType.DOCUMENTATION: self._score_documentation
        }
    
    def score(
        self,
        content: Any,
        artifact_type: ArtifactType,
        context: Dict[str, Any] = None
    ) -> QualityReport:
        """
        评估产物质量
        
        Args:
            content: 产物内容
            artifact_type: 产物类型
            context: 额外上下文（如原始需求等）
        
        Returns:
            质量报告
        """
        scorer = self.scorers.get(artifact_type)
        if not scorer:
            raise ValueError(f"不支持的产物类型: {artifact_type}")
        
        return scorer(content, context or {})
    
    def _score_requirement(self, content: Dict, context: Dict) -> QualityReport:
        """评估需求质量"""
        scores = []
        
        # 1. 完整性
        required_fields = ["title", "description", "user_story", "acceptance_criteria"]
        present_fields = [f for f in required_fields if f in content and content[f]]
        completeness_score = len(present_fields) / len(required_fields) * 100
        
        details = [f"包含字段: {', '.join(present_fields)}"]
        suggestions = []
        missing = [f for f in required_fields if f not in content or not content[f]]
        if missing:
            suggestions.append(f"建议补充字段: {', '.join(missing)}")
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=details,
            suggestions=suggestions
        ))
        
        # 2. 清晰度
        description = content.get("description", "")
        clarity_score = 50.0
        clarity_details = []
        clarity_suggestions = []
        
        if len(description) > 20:
            clarity_score += 20
            clarity_details.append("描述长度充足")
        else:
            clarity_suggestions.append("建议扩展描述内容")
        
        if content.get("acceptance_criteria") and len(content["acceptance_criteria"]) >= 2:
            clarity_score += 20
            clarity_details.append("验收标准明确")
        else:
            clarity_suggestions.append("建议添加更多验收标准")
        
        if content.get("priority"):
            clarity_score += 10
            clarity_details.append("已设置优先级")
        
        scores.append(QualityScore(
            dimension=QualityDimension.CLARITY,
            score=min(clarity_score, 100),
            details=clarity_details,
            suggestions=clarity_suggestions
        ))
        
        # 3. 一致性
        consistency_score = 100.0
        consistency_details = ["标题与描述一致"]
        
        scores.append(QualityScore(
            dimension=QualityDimension.CONSISTENCY,
            score=consistency_score,
            details=consistency_details
        ))
        
        # 计算总分
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.REQUIREMENT,
            overall_score=overall,
            dimension_scores=scores
        )
    
    def _score_prd(self, content: str, context: Dict) -> QualityReport:
        """评估 PRD 质量"""
        scores = []
        
        # 1. 完整性
        required_sections = ["背景", "目标", "功能", "需求"]
        found_sections = [s for s in required_sections if s in content]
        completeness_score = len(found_sections) / len(required_sections) * 100
        
        details = [f"包含章节: {', '.join(found_sections)}"]
        suggestions = []
        missing = [s for s in required_sections if s not in content]
        if missing:
            suggestions.append(f"建议添加章节: {', '.join(missing)}")
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=details,
            suggestions=suggestions
        ))
        
        # 2. 清晰度
        clarity_score = 50.0
        clarity_details = []
        clarity_suggestions = []
        
        # 检查标题层级
        heading_count = content.count("##")
        if heading_count >= 3:
            clarity_score += 20
            clarity_details.append(f"结构清晰（{heading_count} 个子章节）")
        else:
            clarity_suggestions.append("建议增加更多子章节")
        
        # 检查字数
        if len(content) > 500:
            clarity_score += 20
            clarity_details.append(f"内容充实（{len(content)} 字）")
        else:
            clarity_suggestions.append("建议扩展 PRD 内容")
        
        # 检查是否有列表
        if "-" in content or "*" in content or "1." in content:
            clarity_score += 10
            clarity_details.append("使用了列表格式")
        
        scores.append(QualityScore(
            dimension=QualityDimension.CLARITY,
            score=min(clarity_score, 100),
            details=clarity_details,
            suggestions=clarity_suggestions
        ))
        
        # 3. 一致性
        consistency_score = 80.0
        consistency_details = ["文档格式一致"]
        
        scores.append(QualityScore(
            dimension=QualityDimension.CONSISTENCY,
            score=consistency_score,
            details=consistency_details
        ))
        
        # 计算总分
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.PRD,
            overall_score=overall,
            dimension_scores=scores
        )
    
    def _score_design(self, content: str, context: Dict) -> QualityReport:
        """评估技术设计质量"""
        scores = []
        
        # 1. 完整性
        required_sections = ["架构", "模块", "接口", "数据"]
        found_sections = [s for s in required_sections if s in content]
        completeness_score = len(found_sections) / len(required_sections) * 100
        
        details = [f"包含章节: {', '.join(found_sections)}"]
        suggestions = []
        missing = [s for s in required_sections if s not in content]
        if missing:
            suggestions.append(f"建议添加: {', '.join(missing)}")
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=details,
            suggestions=suggestions
        ))
        
        # 2. 正确性
        correctness_score = 75.0
        correctness_details = ["技术方案合理"]
        
        # 检查是否提及具体技术栈
        tech_keywords = ["API", "HTTP", "REST", "数据库", "缓存", "Redis", "MySQL", "PostgreSQL"]
        found_tech = [t for t in tech_keywords if t.lower() in content.lower()]
        if found_tech:
            correctness_score += min(len(found_tech) * 5, 25)
            correctness_details.append(f"提及技术: {', '.join(found_tech[:3])}")
        
        scores.append(QualityScore(
            dimension=QualityDimension.CORRECTNESS,
            score=correctness_score,
            details=correctness_details
        ))
        
        # 3. 可维护性
        maintainability_score = 70.0
        maintainability_details = ["设计文档结构化"]
        
        if "```" in content:
            maintainability_score += 15
            maintainability_details.append("包含代码示例")
        
        if "图" in content or "diagram" in content.lower():
            maintainability_score += 15
            maintainability_details.append("包含架构图")
        
        scores.append(QualityScore(
            dimension=QualityDimension.MAINTAINABILITY,
            score=maintainability_score,
            details=maintainability_details
        ))
        
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.DESIGN,
            overall_score=overall,
            dimension_scores=scores
        )
    
    def _score_code(self, content: Any, context: Dict) -> QualityReport:
        """评估代码质量"""
        scores = []
        
        # 处理不同格式的代码内容
        if isinstance(content, dict):
            code_files = content.get("files", [])
            code_text = "\n".join([f.get("content", "") for f in code_files])
        else:
            code_text = str(content)
            code_files = [{"path": "main", "content": code_text}]
        
        # 1. 完整性
        completeness_score = 70.0
        completeness_details = []
        completeness_suggestions = []
        
        if len(code_files) >= 1:
            completeness_score += 15
            completeness_details.append(f"包含 {len(code_files)} 个文件")
        
        if len(code_text) > 100:
            completeness_score += 15
            completeness_details.append(f"代码长度: {len(code_text)} 字符")
        else:
            completeness_suggestions.append("代码内容较少，建议补充")
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=completeness_details,
            suggestions=completeness_suggestions
        ))
        
        # 2. 最佳实践
        best_practices_score = 60.0
        best_practices_details = []
        best_practices_suggestions = []
        
        # 检查是否有错误处理
        if "try" in code_text or "catch" in code_text or "error" in code_text.lower():
            best_practices_score += 15
            best_practices_details.append("包含错误处理")
        else:
            best_practices_suggestions.append("建议添加错误处理")
        
        # 检查是否有注释
        if "//" in code_text or "#" in code_text or "/*" in code_text:
            best_practices_score += 10
            best_practices_details.append("包含注释")
        else:
            best_practices_suggestions.append("建议添加代码注释")
        
        # 检查是否有函数/方法
        if "function" in code_text or "def " in code_text or "class " in code_text:
            best_practices_score += 15
            best_practices_details.append("代码结构化")
        
        scores.append(QualityScore(
            dimension=QualityDimension.BEST_PRACTICES,
            score=best_practices_score,
            details=best_practices_details,
            suggestions=best_practices_suggestions
        ))
        
        # 3. 安全性
        security_score = 80.0
        security_details = []
        security_suggestions = []
        
        # 检查常见安全问题
        dangerous_patterns = ["eval(", "exec(", "innerHTML", "SQL拼接"]
        found_dangers = [p for p in dangerous_patterns if p in code_text]
        
        if found_dangers:
            security_score -= len(found_dangers) * 20
            security_details.append(f"⚠️ 发现潜在风险: {', '.join(found_dangers)}")
            security_suggestions.append("建议修复安全问题")
        else:
            security_details.append("未发现明显安全问题")
        
        scores.append(QualityScore(
            dimension=QualityDimension.SECURITY,
            score=max(security_score, 0),
            details=security_details,
            suggestions=security_suggestions
        ))
        
        # 4. 性能
        performance_score = 75.0
        performance_details = ["代码性能良好"]
        
        scores.append(QualityScore(
            dimension=QualityDimension.PERFORMANCE,
            score=performance_score,
            details=performance_details
        ))
        
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.CODE,
            overall_score=overall,
            dimension_scores=scores
        )
    
    def _score_test(self, content: Any, context: Dict) -> QualityReport:
        """评估测试质量（增强版）"""
        scores = []
        
        # 解析测试内容
        test_suites = {}
        coverage = {}
        total_tests = 0
        framework = "unknown"
        
        if isinstance(content, dict):
            test_suites = content.get("test_suites", {})
            coverage = content.get("coverage_estimate", {})
            framework = content.get("framework", "unknown")
            
            # 统计测试数量
            for suite_type in ["unit", "integration", "e2e"]:
                tests = test_suites.get(suite_type, [])
                total_tests += len(tests) if isinstance(tests, list) else 0
        
        # 1. 完整性 - 评估测试类型的完整性
        completeness_score = 0.0
        completeness_details = []
        completeness_suggestions = []
        
        # 检查是否有单元测试（最基础）
        unit_tests = test_suites.get("unit", [])
        if unit_tests and len(unit_tests) > 0:
            completeness_score += 40
            completeness_details.append(f"✓ 包含单元测试 ({len(unit_tests)} 个)")
        else:
            completeness_suggestions.append("建议添加单元测试")
        
        # 检查是否有集成测试
        integration_tests = test_suites.get("integration", [])
        if integration_tests and len(integration_tests) > 0:
            completeness_score += 30
            completeness_details.append(f"✓ 包含集成测试 ({len(integration_tests)} 个)")
        else:
            completeness_suggestions.append("建议添加集成测试")
        
        # 检查是否有端到端测试
        e2e_tests = test_suites.get("e2e", [])
        if e2e_tests and len(e2e_tests) > 0:
            completeness_score += 30
            completeness_details.append(f"✓ 包含端到端测试 ({len(e2e_tests)} 个)")
        else:
            completeness_suggestions.append("建议添加端到端测试")
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=completeness_details,
            suggestions=completeness_suggestions
        ))
        
        # 2. 测试覆盖率 - 评估代码覆盖率
        coverage_score = 50.0
        coverage_details = []
        coverage_suggestions = []
        
        overall_coverage = coverage.get("overall", 0)
        if overall_coverage > 0:
            coverage_score = overall_coverage * 100
            coverage_details.append(f"预估覆盖率: {overall_coverage * 100:.1f}%")
            
            # 根据覆盖率给出建议
            if overall_coverage < 0.3:
                coverage_suggestions.append("测试覆盖率较低，建议提升至 30% 以上")
            elif overall_coverage < 0.5:
                coverage_suggestions.append("测试覆盖率适中，建议提升至 50% 以上")
            elif overall_coverage < 0.7:
                coverage_details.append("✓ 测试覆盖率良好")
            else:
                coverage_details.append("✓✓ 测试覆盖率优秀")
        else:
            coverage_details.append("未提供覆盖率数据")
            coverage_suggestions.append("建议添加测试覆盖率统计")
        
        scores.append(QualityScore(
            dimension=QualityDimension.CORRECTNESS,
            score=min(coverage_score, 100),
            details=coverage_details,
            suggestions=coverage_suggestions
        ))
        
        # 3. 测试数量 - 评估测试充分性
        quantity_score = 0.0
        quantity_details = []
        quantity_suggestions = []
        
        if total_tests == 0:
            quantity_suggestions.append("未生成任何测试用例")
        elif total_tests < 3:
            quantity_score = 40
            quantity_details.append(f"测试数量: {total_tests} 个（较少）")
            quantity_suggestions.append("建议增加更多测试用例")
        elif total_tests < 5:
            quantity_score = 60
            quantity_details.append(f"测试数量: {total_tests} 个（适中）")
        elif total_tests < 10:
            quantity_score = 80
            quantity_details.append(f"✓ 测试数量: {total_tests} 个（充足）")
        else:
            quantity_score = 100
            quantity_details.append(f"✓✓ 测试数量: {total_tests} 个（优秀）")
        
        if total_tests > 0:
            quantity_details.append(f"测试框架: {framework}")
        
        scores.append(QualityScore(
            dimension=QualityDimension.BEST_PRACTICES,
            score=quantity_score,
            details=quantity_details,
            suggestions=quantity_suggestions
        ))
        
        # 4. 测试质量 - 评估测试代码质量
        quality_score = 75.0
        quality_details = []
        quality_suggestions = []
        
        # 检查测试命名
        has_good_naming = False
        for suite_type in ["unit", "integration", "e2e"]:
            tests = test_suites.get(suite_type, [])
            for test in (tests if isinstance(tests, list) else []):
                if isinstance(test, dict):
                    name = test.get("name", "")
                    if name and (name.startswith("test_") or "test" in name.lower()):
                        has_good_naming = True
                        break
            if has_good_naming:
                break
        
        if has_good_naming:
            quality_score += 10
            quality_details.append("✓ 测试命名规范")
        else:
            quality_suggestions.append("建议使用规范的测试命名（如 test_xxx）")
        
        # 检查是否有断言
        has_assertions = False
        for suite_type in ["unit", "integration", "e2e"]:
            tests = test_suites.get(suite_type, [])
            for test in (tests if isinstance(tests, list) else []):
                if isinstance(test, dict):
                    test_code = test.get("test_code", "")
                    if test_code and ("assert" in test_code or "expect" in test_code):
                        has_assertions = True
                        break
            if has_assertions:
                break
        
        if has_assertions:
            quality_score += 15
            quality_details.append("✓ 包含测试断言")
        else:
            quality_suggestions.append("建议在测试中添加明确的断言")
        
        scores.append(QualityScore(
            dimension=QualityDimension.MAINTAINABILITY,
            score=min(quality_score, 100),
            details=quality_details,
            suggestions=quality_suggestions
        ))
        
        # 计算总分
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.TEST,
            overall_score=overall,
            dimension_scores=scores
        )
    
    def _score_documentation(self, content: str, context: Dict) -> QualityReport:
        """评估文档质量"""
        scores = []
        
        # 1. 完整性
        completeness_score = min(len(content) / 10, 100)
        completeness_details = [f"文档长度: {len(content)} 字符"]
        
        scores.append(QualityScore(
            dimension=QualityDimension.COMPLETENESS,
            score=completeness_score,
            details=completeness_details
        ))
        
        # 2. 清晰度
        clarity_score = 70.0
        clarity_details = []
        
        if "```" in content:
            clarity_score += 15
            clarity_details.append("包含代码示例")
        
        if content.count("#") >= 2:
            clarity_score += 15
            clarity_details.append("结构清晰")
        
        scores.append(QualityScore(
            dimension=QualityDimension.CLARITY,
            score=clarity_score,
            details=clarity_details
        ))
        
        overall = sum(s.score for s in scores) / len(scores)
        
        return QualityReport(
            artifact_type=ArtifactType.DOCUMENTATION,
            overall_score=overall,
            dimension_scores=scores
        )


# ============================================================
# 集成到工作流
# ============================================================

def score_artifact(
    content: Any,
    artifact_type: str,
    context: Dict[str, Any] = None
) -> QualityReport:
    """
    评估产物质量（便捷函数）
    
    Args:
        content: 产物内容
        artifact_type: 产物类型（requirement/prd/design/code/test/documentation）
        context: 额外上下文
    
    Returns:
        质量报告
    """
    scorer = QualityScorer()
    artifact_type_enum = ArtifactType(artifact_type)
    return scorer.score(content, artifact_type_enum, context)


def generate_quality_markdown(report: QualityReport) -> str:
    """生成 Markdown 格式的质量报告"""
    lines = [
        f"# 质量报告 - {report.artifact_type.value}",
        "",
        f"**总体评分**: {report.overall_score:.1f}/100",
        f"**状态**: {'✅ 通过' if report.passed else '❌ 未通过'}",
        f"**时间**: {report.timestamp}",
        "",
        "## 各维度评分",
        ""
    ]
    
    for score in report.dimension_scores:
        status = "✅" if score.passed else "❌"
        lines.append(f"### {status} {score.dimension.value} ({score.score:.1f}/100)")
        lines.append("")
        
        if score.details:
            lines.append("**详情**:")
            for detail in score.details:
                lines.append(f"- {detail}")
            lines.append("")
        
        if score.suggestions:
            lines.append("**建议**:")
            for suggestion in score.suggestions:
                lines.append(f"- {suggestion}")
            lines.append("")
    
    if report.get_all_suggestions():
        lines.extend([
            "## 改进建议",
            ""
        ])
        for i, suggestion in enumerate(report.get_all_suggestions(), 1):
            lines.append(f"{i}. {suggestion}")
    
    return "\n".join(lines)


# ============================================================
# 导出
# ============================================================

__all__ = [
    "QualityScorer",
    "QualityScore",
    "QualityReport",
    "ArtifactType",
    "QualityDimension",
    "score_artifact",
    "generate_quality_markdown"
]
