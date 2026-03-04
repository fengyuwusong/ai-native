# 代码规范与模板

> [必填] 项目名称 - 代码规范文档

---

## 一、通用规范

### 1.1 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 文件名 | 小写 + 下划线 / 短横线 | `user_service.py` / `user-service.ts` |
| 类名 | 大驼峰 | `UserService` |
| 函数/方法 | 小驼峰或下划线 | `getUserById` / `get_user_by_id` |
| 常量 | 全大写下划线 | `MAX_RETRY_COUNT` |
| 变量 | 小驼峰或下划线 | `userName` / `user_name` |

### 1.2 注释规范

**文件头注释**：

```python
"""
用户服务模块

功能：处理用户相关的业务逻辑
作者：张三
日期：2024-01-01
"""
```

**函数注释**：

```python
def get_user_by_id(user_id: str) -> Optional[User]:
    """
    根据 ID 获取用户信息
    
    Args:
        user_id: 用户 ID，UUID 格式
    
    Returns:
        User 对象，如果不存在返回 None
    
    Raises:
        ValueError: user_id 格式不正确
    
    Example:
        >>> user = get_user_by_id("550e8400-e29b-41d4-a716-446655440000")
        >>> print(user.name)
        "张三"
    """
```

### 1.3 代码格式化

- 使用统一的格式化工具（如 Prettier、Black）
- 配置 EditorConfig 保持一致性
- 提交前自动格式化（Git Hooks）

---

## 二、模块模板

### 2.1 服务类模板

```python
# user_service.py
"""
用户服务模块
"""
from typing import Optional, List
from datetime import datetime
from models.user import User
from repositories.user_repository import UserRepository
from utils.logger import get_logger

logger = get_logger(__name__)


class UserService:
    """用户服务类"""
    
    def __init__(self, user_repository: UserRepository):
        """
        初始化用户服务
        
        Args:
            user_repository: 用户数据访问对象
        """
        self.user_repository = user_repository
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """
        根据 ID 获取用户
        
        Args:
            user_id: 用户 ID
        
        Returns:
            User 对象或 None
        """
        logger.info(f"Getting user by id: {user_id}")
        
        # 参数校验
        if not user_id:
            raise ValueError("user_id is required")
        
        # 查询用户
        user = self.user_repository.find_by_id(user_id)
        
        if user:
            logger.info(f"User found: {user.id}")
        else:
            logger.warning(f"User not found: {user_id}")
        
        return user
    
    def create_user(self, user_data: dict) -> User:
        """
        创建用户
        
        Args:
            user_data: 用户数据字典
        
        Returns:
            创建的 User 对象
        
        Raises:
            ValueError: 数据校验失败
        """
        # 必填字段校验
        required_fields = ["name", "email"]
        for field in required_fields:
            if field not in user_data:
                raise ValueError(f"Missing required field: {field}")
        
        # 邮箱唯一性校验
        existing = self.user_repository.find_by_email(user_data["email"])
        if existing:
            raise ValueError(f"Email already exists: {user_data['email']}")
        
        # 创建用户
        user = User(
            name=user_data["name"],
            email=user_data["email"],
            created_at=datetime.utcnow()
        )
        
        return self.user_repository.save(user)
```

### 2.2 API 控制器模板

```python
# user_controller.py
"""
用户 API 控制器
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from typing import Optional

router = APIRouter(prefix="/api/v1/users", tags=["users"])


class UserCreateRequest(BaseModel):
    """创建用户请求"""
    name: str
    email: EmailStr
    phone: Optional[str] = None


class UserResponse(BaseModel):
    """用户响应"""
    id: str
    name: str
    email: str
    phone: Optional[str]
    created_at: str


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """
    获取用户信息
    
    Args:
        user_id: 用户 ID
    
    Returns:
        用户信息
    
    Raises:
        404: 用户不存在
    """
    user = user_service.get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        created_at=user.created_at.isoformat()
    )


@router.post("", response_model=UserResponse, status_code=201)
async def create_user(request: UserCreateRequest):
    """
    创建用户
    
    Args:
        request: 创建用户请求
    
    Returns:
        创建的用户信息
    
    Raises:
        400: 参数错误
    """
    try:
        user = user_service.create_user(request.dict())
        return UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            phone=user.phone,
            created_at=user.created_at.isoformat()
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

### 2.3 数据模型模板

```python
# models/user.py
"""
用户数据模型
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """用户模型"""
    
    id: str
    name: str
    email: str
    phone: Optional[str] = None
    status: int = 1  # 1-正常, 0-禁用
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    def is_active(self) -> bool:
        """判断用户是否活跃"""
        return self.status == 1
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
```

---

## 三、错误处理

### 3.1 异常类定义

```python
# exceptions.py
"""
自定义异常类
"""


class BaseException(Exception):
    """基础异常类"""
    
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class ValidationError(BaseException):
    """参数校验错误"""
    
    def __init__(self, message: str):
        super().__init__(code=40001, message=message)


class NotFoundError(BaseException):
    """资源不存在"""
    
    def __init__(self, message: str = "Resource not found"):
        super().__init__(code=40401, message=message)


class UnauthorizedError(BaseException):
    """未授权"""
    
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(code=40101, message=message)
```

### 3.2 统一异常处理

```python
# error_handler.py
"""
统一异常处理
"""
from fastapi import Request
from fastapi.responses import JSONResponse
from exceptions import BaseException


async def exception_handler(request: Request, exc: BaseException):
    """自定义异常处理"""
    return JSONResponse(
        status_code=400,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": None
        }
    )
```

---

## 四、日志规范

### 4.1 日志级别

| 级别 | 用途 | 示例 |
|------|------|------|
| DEBUG | 调试信息 | 变量值、执行路径 |
| INFO | 正常业务信息 | 请求开始/结束、关键操作 |
| WARNING | 警告信息 | 参数缺失但有默认值 |
| ERROR | 错误信息 | 异常捕获、业务失败 |
| CRITICAL | 严重错误 | 系统崩溃、数据丢失 |

### 4.2 日志格式

```python
# 使用结构化日志
logger.info(
    "User login successful",
    extra={
        "user_id": user.id,
        "ip": request.client.host,
        "user_agent": request.headers.get("user-agent")
    }
)
```

---

## 五、安全规范

### 5.1 敏感信息处理

```python
# 不要记录敏感信息
logger.info(f"User login: {user.email}")  # ✅
logger.info(f"User password: {password}")  # ❌

# 敏感字段脱敏
def mask_email(email: str) -> str:
    """邮箱脱敏"""
    if "@" not in email:
        return email
    name, domain = email.split("@")
    return f"{name[:2]}***@{domain}"
```

### 5.2 SQL 注入防护

```python
# ✅ 使用参数化查询
cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))

# ❌ 字符串拼接
cursor.execute(f"SELECT * FROM users WHERE id = '{user_id}'")
```

---

## 变更记录

| 日期 | 版本 | 变更内容 | 变更人 |
|------|------|---------|-------|
| YYYY-MM-DD | v1.0 | 初始版本 | 姓名 |

---

<!-- 
模板使用说明：
1. 根据项目技术栈调整模板
2. 保持代码风格一致性
3. Code Review 时对照规范检查
-->
