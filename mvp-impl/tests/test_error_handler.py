"""
error_handler.py 单元测试
"""
import pytest
from unittest.mock import Mock, patch
from error_handler import (
    ErrorHandler,
    ErrorType,
    ErrorSeverity,
    ErrorContext,
    RetryStrategy
)


class TestErrorHandler:
    """ErrorHandler 类测试"""
    
    def test_initialization(self):
        """测试初始化"""
        handler = ErrorHandler()
        assert handler is not None
        assert handler.error_stats is not None
    
    def test_classify_network_error(self):
        """测试网络错误分类"""
        handler = ErrorHandler()
        error = ConnectionError("网络连接失败")
        error_type = handler.classify_error(error)
        assert error_type == ErrorType.NETWORK
    
    def test_classify_timeout_error(self):
        """测试超时错误分类"""
        handler = ErrorHandler()
        error = TimeoutError("请求超时")
        error_type = handler.classify_error(error)
        assert error_type == ErrorType.TIMEOUT
    
    def test_classify_value_error(self):
        """测试验证错误分类"""
        handler = ErrorHandler()
        error = ValueError("参数验证失败")
        error_type = handler.classify_error(error)
        assert error_type == ErrorType.VALIDATION
    
    def test_classify_unknown_error(self):
        """测试未知错误分类"""
        handler = ErrorHandler()
        error = RuntimeError("未知错误")
        error_type = handler.classify_error(error)
        assert error_type == ErrorType.UNKNOWN
    
    def test_get_severity_network_error(self):
        """测试网络错误严重程度"""
        handler = ErrorHandler()
        severity = handler.get_severity(ErrorType.NETWORK)
        assert severity == ErrorSeverity.MEDIUM
    
    def test_get_severity_auth_error(self):
        """测试认证错误严重程度"""
        handler = ErrorHandler()
        severity = handler.get_severity(ErrorType.AUTHENTICATION)
        assert severity == ErrorSeverity.HIGH
    
    def test_record_error(self):
        """测试错误记录"""
        handler = ErrorHandler()
        error = ValueError("测试错误")
        handler.record_error(error, context={"test": "value"})
        
        # 验证统计信息
        stats = handler.get_error_stats()
        assert stats["total_errors"] > 0
    
    def test_should_retry_retryable_error(self):
        """测试可重试错误"""
        handler = ErrorHandler()
        should_retry = handler.should_retry(ErrorType.NETWORK, retry_count=1)
        assert should_retry is True
    
    def test_should_retry_non_retryable_error(self):
        """测试不可重试错误"""
        handler = ErrorHandler()
        should_retry = handler.should_retry(ErrorType.VALIDATION, retry_count=1)
        assert should_retry is False
    
    def test_should_retry_max_retries_exceeded(self):
        """测试超过最大重试次数"""
        handler = ErrorHandler()
        should_retry = handler.should_retry(ErrorType.NETWORK, retry_count=10)
        assert should_retry is False
    
    def test_get_retry_delay_exponential(self):
        """测试指数退避策略"""
        handler = ErrorHandler()
        strategy = RetryStrategy.EXPONENTIAL
        
        delay1 = handler.get_retry_delay(retry_count=1, strategy=strategy)
        delay2 = handler.get_retry_delay(retry_count=2, strategy=strategy)
        
        # 第二次延迟应该更长
        assert delay2 > delay1
    
    def test_get_retry_delay_linear(self):
        """测试线性退避策略"""
        handler = ErrorHandler()
        strategy = RetryStrategy.LINEAR
        
        delay1 = handler.get_retry_delay(retry_count=1, strategy=strategy)
        delay2 = handler.get_retry_delay(retry_count=2, strategy=strategy)
        
        # 线性增长
        assert delay2 > delay1
    
    def test_error_context_creation(self):
        """测试错误上下文创建"""
        context = ErrorContext(
            error_type=ErrorType.NETWORK,
            message="连接失败",
            severity=ErrorSeverity.MEDIUM
        )
        assert context.error_type == ErrorType.NETWORK
        assert context.message == "连接失败"
        assert context.severity == ErrorSeverity.MEDIUM


class TestRetryDecorator:
    """重试装饰器测试"""
    
    def test_retry_on_success(self):
        """测试成功时不重试"""
        handler = ErrorHandler()
        
        @handler.retry_on_error(max_retries=3)
        def success_func():
            return "success"
        
        result = success_func()
        assert result == "success"
    
    def test_retry_on_retryable_error(self):
        """测试可重试错误时重试"""
        handler = ErrorHandler()
        call_count = [0]
        
        @handler.retry_on_error(max_retries=3)
        def failing_func():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ConnectionError("连接失败")
            return "success"
        
        result = failing_func()
        assert result == "success"
        assert call_count[0] == 3
    
    def test_retry_max_attempts_exceeded(self):
        """测试超过最大重试次数"""
        handler = ErrorHandler()
        
        @handler.retry_on_error(max_retries=2)
        def always_failing():
            raise ConnectionError("总是失败")
        
        with pytest.raises(ConnectionError):
            always_failing()


class TestErrorStats:
    """错误统计测试"""
    
    def test_error_stats_tracking(self):
        """测试错误统计追踪"""
        handler = ErrorHandler()
        
        # 记录多个错误
        handler.record_error(ValueError("错误1"))
        handler.record_error(ConnectionError("错误2"))
        handler.record_error(ValueError("错误3"))
        
        stats = handler.get_error_stats()
        assert stats["total_errors"] == 3
        assert ErrorType.VALIDATION in stats["error_types"]
        assert ErrorType.NETWORK in stats["error_types"]
    
    def test_error_stats_reset(self):
        """测试错误统计重置"""
        handler = ErrorHandler()
        
        # 记录错误
        handler.record_error(ValueError("错误"))
        
        # 重置
        handler.reset_stats()
        
        stats = handler.get_error_stats()
        assert stats["total_errors"] == 0
