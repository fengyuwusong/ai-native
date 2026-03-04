"""
quality_scorer.py 单元测试
"""
import pytest
from quality_scorer import (
    QualityScorer,
    QualityDimension,
    ArtifactType,
    QualityReport,
    DimensionScore
)


class TestDimensionScore:
    """DimensionScore 类测试"""
    
    def test_score_creation(self):
        """测试评分创建"""
        score = DimensionScore(
            dimension=QualityDimension.COMPLETENESS,
            score=85,
            max_score=100,
            feedback="完整性良好"
        )
        assert score.dimension == QualityDimension.COMPLETENESS
        assert score.score == 85
        assert score.max_score == 100
    
    def test_score_percentage(self):
        """测试百分比计算"""
        score = DimensionScore(
            dimension=QualityDimension.COMPLETENESS,
            score=85,
            max_score=100
        )
        assert score.percentage == 85.0
    
    def test_score_grade(self):
        """测试等级评定"""
        score_a = DimensionScore(
            dimension=QualityDimension.COMPLETENESS,
            score=95,
            max_score=100
        )
        assert score_a.grade == "A"
        
        score_b = DimensionScore(
            dimension=QualityDimension.COMPLETENESS,
            score=85,
            max_score=100
        )
        assert score_b.grade == "B"
        
        score_c = DimensionScore(
            dimension=QualityDimension.COMPLETENESS,
            score=75,
            max_score=100
        )
        assert score_c.grade == "C"


class TestQualityReport:
    """QualityReport 类测试"""
    
    def test_report_creation(self):
        """测试报告创建"""
        scores = [
            DimensionScore(QualityDimension.COMPLETENESS, 85, 100),
            DimensionScore(QualityDimension.CORRECTNESS, 90, 100)
        ]
        report = QualityReport(
            artifact_type=ArtifactType.CODE,
            dimension_scores=scores,
            overall_score=87.5
        )
        assert report.artifact_type == ArtifactType.CODE
        assert len(report.dimension_scores) == 2
    
    def test_overall_grade(self):
        """测试总体等级"""
        scores = [
            DimensionScore(QualityDimension.COMPLETENESS, 90, 100),
            DimensionScore(QualityDimension.CORRECTNESS, 95, 100)
        ]
        report = QualityReport(
            artifact_type=ArtifactType.CODE,
            dimension_scores=scores,
            overall_score=92.5
        )
        assert report.overall_grade == "A"
    
    def test_to_dict(self):
        """测试转换为字典"""
        scores = [
            DimensionScore(QualityDimension.COMPLETENESS, 85, 100)
        ]
        report = QualityReport(
            artifact_type=ArtifactType.CODE,
            dimension_scores=scores,
            overall_score=85.0
        )
        data = report.to_dict()
        assert isinstance(data, dict)
        assert "artifact_type" in data
        assert "overall_score" in data
    
    def test_to_markdown(self):
        """测试转换为 Markdown"""
        scores = [
            DimensionScore(QualityDimension.COMPLETENESS, 85, 100, "完整性良好")
        ]
        report = QualityReport(
            artifact_type=ArtifactType.CODE,
            dimension_scores=scores,
            overall_score=85.0
        )
        md = report.to_markdown()
        assert isinstance(md, str)
        assert "## 质量评分报告" in md
        assert "完整性" in md


class TestQualityScorer:
    """QualityScorer 类测试"""
    
    def test_initialization(self):
        """测试初始化"""
        scorer = QualityScorer()
        assert scorer is not None
    
    def test_score_requirement(self, sample_requirement):
        """测试需求评分"""
        scorer = QualityScorer()
        report = scorer.score(
            artifact_type=ArtifactType.REQUIREMENT,
            content=sample_requirement
        )
        
        assert report is not None
        assert report.artifact_type == ArtifactType.REQUIREMENT
        assert 0 <= report.overall_score <= 100
    
    def test_score_code(self):
        """测试代码评分"""
        scorer = QualityScorer()
        code = """
function add(a, b) {
    return a + b;
}

function subtract(a, b) {
    return a - b;
}
"""
        report = scorer.score(
            artifact_type=ArtifactType.CODE,
            content=code
        )
        
        assert report is not None
        assert report.artifact_type == ArtifactType.CODE
        assert len(report.dimension_scores) > 0
    
    def test_score_prd(self):
        """测试 PRD 评分"""
        scorer = QualityScorer()
        prd = """
# 产品需求文档

## 功能需求
- 支持加减乘除
- 清除功能

## 非功能需求
- 响应时间 < 100ms
"""
        report = scorer.score(
            artifact_type=ArtifactType.PRD,
            content=prd
        )
        
        assert report is not None
        assert report.artifact_type == ArtifactType.PRD
    
    def test_score_design(self):
        """测试技术设计评分"""
        scorer = QualityScorer()
        design = """
# 技术设计文档

## 技术栈
- 前端：React + TypeScript
- 后端：FastAPI

## 架构
- 单页应用
- RESTful API
"""
        report = scorer.score(
            artifact_type=ArtifactType.DESIGN,
            content=design
        )
        
        assert report is not None
    
    def test_dimension_scores_completeness(self, sample_requirement):
        """测试完整性维度评分"""
        scorer = QualityScorer()
        report = scorer.score(
            artifact_type=ArtifactType.REQUIREMENT,
            content=sample_requirement
        )
        
        completeness = next(
            (s for s in report.dimension_scores 
             if s.dimension == QualityDimension.COMPLETENESS),
            None
        )
        
        assert completeness is not None
        assert 0 <= completeness.score <= 100
    
    def test_dimension_scores_correctness(self, sample_requirement):
        """测试正确性维度评分"""
        scorer = QualityScorer()
        report = scorer.score(
            artifact_type=ArtifactType.REQUIREMENT,
            content=sample_requirement
        )
        
        correctness = next(
            (s for s in report.dimension_scores 
             if s.dimension == QualityDimension.CORRECTNESS),
            None
        )
        
        assert correctness is not None
    
    def test_empty_content(self):
        """测试空内容"""
        scorer = QualityScorer()
        report = scorer.score(
            artifact_type=ArtifactType.CODE,
            content=""
        )
        
        # 空内容应该有较低的分数
        assert report.overall_score < 50
    
    def test_high_quality_content(self):
        """测试高质量内容"""
        scorer = QualityScorer()
        high_quality = """
# 需求文档

## 1. 项目概述
实现一个网页计算器，支持基本四则运算。

## 2. 功能需求
### 2.1 核心功能
- 加法运算
- 减法运算
- 乘法运算
- 除法运算

### 2.2 辅助功能
- 清除按钮
- 小数点支持
- 负数支持

## 3. 非功能需求
### 3.1 性能要求
- 响应时间 < 100ms
- 支持连续运算

### 3.2 兼容性要求
- 支持 Chrome/Firefox/Safari
- 移动端适配

## 4. 界面设计
- 数字键盘 0-9
- 运算符按钮 +,-,*,/
- 显示屏
- 等于和清除按钮

## 5. 验收标准
- 所有运算正确
- 界面美观
- 响应迅速
"""
        report = scorer.score(
            artifact_type=ArtifactType.REQUIREMENT,
            content=high_quality
        )
        
        # 高质量内容应该有较高的分数
        assert report.overall_score > 70
    
    def test_suggestions_generation(self, sample_requirement):
        """测试改进建议生成"""
        scorer = QualityScorer()
        report = scorer.score(
            artifact_type=ArtifactType.REQUIREMENT,
            content=sample_requirement
        )
        
        # 应该生成改进建议
        assert report.suggestions is not None
        assert isinstance(report.suggestions, list)
    
    def test_artifact_type_validation(self):
        """测试产物类型验证"""
        scorer = QualityScorer()
        
        # 有效类型
        valid_types = [
            ArtifactType.REQUIREMENT,
            ArtifactType.PRD,
            ArtifactType.DESIGN,
            ArtifactType.CODE,
            ArtifactType.TEST,
            ArtifactType.DOCUMENTATION
        ]
        
        for artifact_type in valid_types:
            report = scorer.score(
                artifact_type=artifact_type,
                content="test content"
            )
            assert report is not None
