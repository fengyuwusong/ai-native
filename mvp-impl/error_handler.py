#!/usr/bin/env python3
"""
AI Native 工作流 - 统一错误处理框架
提供细粒度错误分类、重试策略和监控
"""

import time
import functools
from typing import Callable, Optional, Any, Dict, List
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json


# ============================================================
# 错误类型定义
# ============================================================

class ErrorCategory(Enum):
    """错误分类"""
    NETWORK = "network"           # 网络错误（可重试）
    API_LIMIT = "api_limit"       # API 限流（需等待后重试）
    AUTH = "auth"                 # 认证错误（不可重试）
    VALIDATION = "validation"     # 输入验证错误（不可重试）
    PARSE = "parse"               # 解析错误（可能需要重试）
    TIMEOUT = "timeout"           # 超时错误（可重试）
    INTERNAL = "internal"         # 内部错误（不可重试）
    UNKNOWN = "unknown"           # 未知错误


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"           # 可忽略，不影响流程
    MEDIUM = "medium"     # 需要处理，但可降级
    HIGH = "high"         # 严重错误，需人工介入
    CRITICAL = "critical" # 致命错误，系统不可用


@dataclass
class WorkflowError:
    """工作流错误"""
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    details: Optional[str] = None
    retryable: bool = False
    retry_after: Optional[int] = None  # 建议等待秒数
    context: Dict = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> dict:
        return {
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "details": self.details,
            "retryable": self.retryable,
            "retry_after": self.retry_after,
            "context": self.context,
            "timestamp": self.timestamp
        }
    
    def to_user_message(self) -> str:
        """转换为用户友好的错误消息"""
        messages = {
            ErrorCategory.NETWORK: "网络连接异常，请检查网络后重试",
            ErrorCategory.API_LIMIT: "API 调用频率受限，请稍后再试",
            ErrorCategory.AUTH: "API 认证失败，请检查密钥配置",
            ErrorCategory.VALIDATION: "输入内容格式不正确，请检查后重试",
            ErrorCategory.PARSE: "响应解析失败，正在重试...",
            ErrorCategory.TIMEOUT: "请求超时，请稍后重试",
            ErrorCategory.INTERNAL: "系统内部错误，请联系管理员",
            ErrorCategory.UNKNOWN: "发生未知错误，请稍后重试"
        }
        base_msg = messages.get(self.category, "发生错误")
        if self.retryable:
            base_msg += "（系统将自动重试）"
        return base_msg


# ============================================================
# 重试策略
# ============================================================

@dataclass
class RetryPolicy:
    """重试策略"""
    max_retries: int = 3
    base_delay: float = 1.0        # 基础延迟（秒）
    max_delay: float = 60.0        # 最大延迟（秒）
    exponential_base: float = 2.0   # 指数退避基数
    jitter: bool = True            # 是否添加随机抖动
    
    def get_delay(self, attempt: int) -> float:
        """计算重试延迟"""
        delay = self.base_delay * (self.exponential_base ** attempt)
        delay = min(delay, self.max_delay)
        if self.jitter:
            import random
            delay = delay * (0.5 + random.random())
        return delay


# 预定义的重试策略
RETRY_POLICIES = {
    "default": RetryPolicy(max_retries=3, base_delay=1.0),
    "aggressive": RetryPolicy(max_retries=5, base_delay=0.5),
    "conservative": RetryPolicy(max_retries=2, base_delay=2.0),
    "llm": RetryPolicy(max_retries=3, base_delay=2.0, max_delay=30.0),
}


# ============================================================
# 错误分类器
# ============================================================

class ErrorClassifier:
    """错误分类器 - 将异常映射为 WorkflowError"""
    
    # API 错误码映射
    API_ERROR_MAP = {
        # OpenAI 错误码
        "rate_limit_exceeded": (ErrorCategory.API_LIMIT, True, 60),
        "insufficient_quota": (ErrorCategory.API_LIMIT, False, None),
        "invalid_api_key": (ErrorCategory.AUTH, False, None),
        "context_length_exceeded": (ErrorCategory.VALIDATION, False, None),
        
        # Anthropic 错误码
        "overloaded": (ErrorCategory.API_LIMIT, True, 30),
        "rate_limited": (ErrorCategory.API_LIMIT, True, 60),
        "invalid_request": (ErrorCategory.VALIDATION, False, None),
        "authentication_error": (ErrorCategory.AUTH, False, None),
    }
    
    @classmethod
    def classify(cls, error: Exception, context: Dict = None) -> WorkflowError:
        """分类异常"""
        error_str = str(error).lower()
        error_type = type(error).__name__
        context = context or {}
        
        # 1. 检查网络相关错误
        if any(x in error_str for x in ["connection", "network", "dns", "socket", "timeout"]):
            return WorkflowError(
                category=ErrorCategory.NETWORK,
                severity=ErrorSeverity.MEDIUM,
                message="网络连接异常",
                details=str(error),
                retryable=True,
                context=context
            )
        
        # 2. 检查超时错误
        if "timeout" in error_str or error_type == "TimeoutError":
            return WorkflowError(
                category=ErrorCategory.TIMEOUT,
                severity=ErrorSeverity.MEDIUM,
                message="请求超时",
                details=str(error),
                retryable=True,
                context=context
            )
        
        # 3. 检查 API 限流
        if any(x in error_str for x in ["rate limit", "429", "too many", "overloaded"]):
            retry_after = cls._extract_retry_after(error_str)
            return WorkflowError(
                category=ErrorCategory.API_LIMIT,
                severity=ErrorSeverity.MEDIUM,
                message="API 调用频率受限",
                details=str(error),
                retryable=True,
                retry_after=retry_after,
                context=context
            )
        
        # 4. 检查认证错误
        if any(x in error_str for x in ["auth", "401", "403", "unauthorized", "forbidden", "invalid_api_key"]):
            return WorkflowError(
                category=ErrorCategory.AUTH,
                severity=ErrorSeverity.HIGH,
                message="API 认证失败",
                details=str(error),
                retryable=False,
                context=context
            )
        
        # 5. 检查 JSON 解析错误
        if error_type in ["JSONDecodeError", "json.decoder.JSONDecodeError"]:
            return WorkflowError(
                category=ErrorCategory.PARSE,
                severity=ErrorSeverity.MEDIUM,
                message="JSON 解析失败",
                details=str(error),
                retryable=True,
                context=context
            )
        
        # 6. 检查验证错误
        if any(x in error_str for x in ["validation", "invalid", "valueerror"]):
            return WorkflowError(
                category=ErrorCategory.VALIDATION,
                severity=ErrorSeverity.MEDIUM,
                message="输入验证失败",
                details=str(error),
                retryable=False,
                context=context
            )
        
        # 7. 默认：未知错误
        return WorkflowError(
            category=ErrorCategory.UNKNOWN,
            severity=ErrorSeverity.HIGH,
            message="发生未知错误",
            details=str(error),
            retryable=False,
            context=context
        )
    
    @classmethod
    def _extract_retry_after(cls, error_str: str) -> Optional[int]:
        """从错误信息中提取建议等待时间"""
        import re
        # 尝试匹配 "retry after X seconds" 或类似模式
        match = re.search(r"retry\s*(?:after|in)\s*(\d+)\s*s", error_str, re.I)
        if match:
            return int(match.group(1))
        match = re.search(r"wait\s*(\d+)\s*s", error_str, re.I)
        if match:
            return int(match.group(1))
        return None


# ============================================================
# 重试装饰器
# ============================================================

def with_retry(
    policy: RetryPolicy = None,
    policy_name: str = "default",
    on_retry: Optional[Callable] = None,
    fallback: Optional[Callable] = None
):
    """
    带重试的装饰器
    
    Args:
        policy: 重试策略
        policy_name: 预定义策略名称
        on_retry: 重试时的回调函数
        fallback: 所有重试失败后的降级函数
    """
    if policy is None:
        policy = RETRY_POLICIES.get(policy_name, RETRY_POLICIES["default"])
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_error = None
            
            for attempt in range(policy.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    workflow_error = ErrorClassifier.classify(e, {
                        "function": func.__name__,
                        "attempt": attempt + 1
                    })
                    
                    # 如果不可重试或已是最后一次尝试
                    if not workflow_error.retryable or attempt >= policy.max_retries:
                        break
                    
                    # 计算延迟
                    delay = workflow_error.retry_after or policy.get_delay(attempt)
                    
                    # 回调
                    if on_retry:
                        on_retry(workflow_error, attempt + 1, delay)
                    else:
                        print(f"⚠️ {workflow_error.message} (尝试 {attempt + 1}/{policy.max_retries})，{delay:.1f}秒后重试...")
                    
                    time.sleep(delay)
            
            # 所有重试失败
            if fallback:
                print(f"❌ 所有重试失败，执行降级策略")
                return fallback(*args, **kwargs)
            
            # 没有 fallback，抛出最后一个错误
            raise last_error
        
        return wrapper
    return decorator


def with_retry_async(
    policy: RetryPolicy = None,
    policy_name: str = "default",
    on_retry: Optional[Callable] = None,
    fallback: Optional[Callable] = None
):
    """
    异步版本的带重试装饰器
    """
    if policy is None:
        policy = RETRY_POLICIES.get(policy_name, RETRY_POLICIES["default"])
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            import asyncio
            last_error = None
            
            for attempt in range(policy.max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    workflow_error = ErrorClassifier.classify(e, {
                        "function": func.__name__,
                        "attempt": attempt + 1
                    })
                    
                    if not workflow_error.retryable or attempt >= policy.max_retries:
                        break
                    
                    delay = workflow_error.retry_after or policy.get_delay(attempt)
                    
                    if on_retry:
                        await on_retry(workflow_error, attempt + 1, delay)
                    else:
                        print(f"⚠️ {workflow_error.message} (尝试 {attempt + 1}/{policy.max_retries})，{delay:.1f}秒后重试...")
                    
                    await asyncio.sleep(delay)
            
            if fallback:
                print(f"❌ 所有重试失败，执行降级策略")
                return await fallback(*args, **kwargs)
            
            raise last_error
        
        return wrapper
    return decorator


# ============================================================
# 错误监控和日志
# ============================================================

class ErrorMonitor:
    """错误监控器"""
    
    def __init__(self):
        self.errors: List[WorkflowError] = []
        self.error_counts: Dict[str, int] = {}
    
    def record(self, error: WorkflowError):
        """记录错误"""
        self.errors.append(error)
        key = error.category.value
        self.error_counts[key] = self.error_counts.get(key, 0) + 1
    
    def get_stats(self) -> dict:
        """获取错误统计"""
        return {
            "total_errors": len(self.errors),
            "by_category": self.error_counts.copy(),
            "recent_errors": [e.to_dict() for e in self.errors[-10:]]
        }
    
    def has_critical_errors(self) -> bool:
        """是否有严重错误"""
        return any(e.severity == ErrorSeverity.CRITICAL for e in self.errors)
    
    def clear(self):
        """清除记录"""
        self.errors.clear()
        self.error_counts.clear()


# 全局错误监控器
error_monitor = ErrorMonitor()


# ============================================================
# API 错误响应
# ============================================================

@dataclass
class APIErrorResponse:
    """API 错误响应"""
    success: bool = False
    error: Optional[dict] = None
    data: Any = None
    
    @classmethod
    def from_workflow_error(cls, workflow_error: WorkflowError) -> "APIErrorResponse":
        return cls(
            success=False,
            error=workflow_error.to_dict()
        )
    
    @classmethod
    def success_response(cls, data: Any) -> "APIErrorResponse":
        return cls(
            success=True,
            data=data
        )
    
    def to_dict(self) -> dict:
        result = {"success": self.success}
        if self.error:
            result["error"] = self.error
        if self.data is not None:
            result["data"] = self.data
        return result


# ============================================================
# 使用示例
# ============================================================

if __name__ == "__main__":
    # 示例：使用重试装饰器
    @with_retry(policy_name="llm", fallback=lambda: {"fallback": True})
    def call_external_api():
        import random
        if random.random() < 0.7:
            raise ConnectionError("Network error")
        return {"status": "ok"}
    
    # 测试
    print("测试重试机制...")
    result = call_external_api()
    print(f"结果: {result}")
    
    # 测试错误分类
    print("\n测试错误分类...")
    errors = [
        ConnectionError("Failed to connect to server"),
        TimeoutError("Request timed out"),
        ValueError("Invalid input"),
        Exception("Rate limit exceeded, retry after 30 seconds"),
    ]
    
    for e in errors:
        workflow_error = ErrorClassifier.classify(e)
        print(f"  {type(e).__name__}: {workflow_error.category.value} (retryable: {workflow_error.retryable})")
