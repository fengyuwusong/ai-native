# 测试代码模板

> [必填] 项目名称 - 测试规范与模板

---

## 一、测试规范

### 1.1 测试命名

| 类型 | 命名规范 | 示例 |
|------|---------|------|
| 测试文件 | 原文件名 + `_test` 或 `test_` + 原文件名 | `user_service_test.py` / `test_user_service.py` |
| 测试类 | `Test` + 被测类名 | `TestUserService` |
| 测试方法 | `test_` + 方法名 + `_when_` + 条件 | `test_get_user_by_id_when_user_exists` |

### 1.2 测试覆盖要求

| 模块类型 | 最低覆盖率 | 备注 |
|---------|-----------|------|
| 核心业务逻辑 | 90% | 关键路径必须覆盖 |
| 一般业务逻辑 | 80% | |
| 工具类 | 70% | |
| API 控制器 | 60% | 重点测试业务逻辑 |

### 1.3 测试原则

1. **FAST**：测试要快速执行
2. **ISOLATED**：测试相互独立
3. **REPEATABLE**：测试可重复执行
4. **SELF-VERIFYING**：测试自动验证结果
5. **TIMELY**：及时编写测试

---

## 二、单元测试模板

### 2.1 服务类测试

```python
# tests/unit/test_user_service.py
"""
用户服务单元测试
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from services.user_service import UserService
from models.user import User
from exceptions import NotFoundError, ValidationError


class TestUserService:
    """用户服务测试类"""
    
    @pytest.fixture
    def user_repository(self):
        """创建 mock repository"""
        return Mock()
    
    @pytest.fixture
    def user_service(self, user_repository):
        """创建用户服务实例"""
        return UserService(user_repository)
    
    # ==================== get_user_by_id ====================
    
    def test_get_user_by_id_when_user_exists_should_return_user(
        self, user_service, user_repository
    ):
        """
        [正向] 用户存在时，应返回用户对象
        """
        # Arrange
        user_id = "550e8400-e29b-41d4-a716-446655440000"
        expected_user = User(
            id=user_id,
            name="张三",
            email="zhangsan@example.com",
            created_at=datetime.utcnow()
        )
        user_repository.find_by_id.return_value = expected_user
        
        # Act
        result = user_service.get_user_by_id(user_id)
        
        # Assert
        assert result == expected_user
        user_repository.find_by_id.assert_called_once_with(user_id)
    
    def test_get_user_by_id_when_user_not_exists_should_return_none(
        self, user_service, user_repository
    ):
        """
        [正向] 用户不存在时，应返回 None
        """
        # Arrange
        user_id = "550e8400-e29b-41d4-a716-446655440000"
        user_repository.find_by_id.return_value = None
        
        # Act
        result = user_service.get_user_by_id(user_id)
        
        # Assert
        assert result is None
    
    def test_get_user_by_id_when_id_is_empty_should_raise_error(
        self, user_service
    ):
        """
        [负向] ID 为空时，应抛出异常
        """
        # Arrange
        user_id = ""
        
        # Act & Assert
        with pytest.raises(ValueError, match="user_id is required"):
            user_service.get_user_by_id(user_id)
    
    def test_get_user_by_id_when_id_is_none_should_raise_error(
        self, user_service
    ):
        """
        [边界] ID 为 None 时，应抛出异常
        """
        # Act & Assert
        with pytest.raises(ValueError):
            user_service.get_user_by_id(None)
    
    # ==================== create_user ====================
    
    def test_create_user_with_valid_data_should_succeed(
        self, user_service, user_repository
    ):
        """
        [正向] 有效数据创建用户应成功
        """
        # Arrange
        user_data = {
            "name": "张三",
            "email": "zhangsan@example.com"
        }
        user_repository.find_by_email.return_value = None
        user_repository.save.return_value = User(
            id="new-user-id",
            **user_data,
            created_at=datetime.utcnow()
        )
        
        # Act
        result = user_service.create_user(user_data)
        
        # Assert
        assert result.name == user_data["name"]
        assert result.email == user_data["email"]
    
    def test_create_user_when_email_exists_should_raise_error(
        self, user_service, user_repository
    ):
        """
        [负向] 邮箱已存在时应抛出异常
        """
        # Arrange
        user_data = {
            "name": "张三",
            "email": "existing@example.com"
        }
        user_repository.find_by_email.return_value = User(
            id="existing-id",
            email=user_data["email"]
        )
        
        # Act & Assert
        with pytest.raises(ValueError, match="Email already exists"):
            user_service.create_user(user_data)
    
    @pytest.mark.parametrize("missing_field", ["name", "email"])
    def test_create_user_when_missing_required_field_should_raise_error(
        self, user_service, user_repository, missing_field
    ):
        """
        [参数化] 缺少必填字段时应抛出异常
        """
        # Arrange
        user_data = {
            "name": "张三",
            "email": "zhangsan@example.com"
        }
        del user_data[missing_field]
        
        # Act & Assert
        with pytest.raises(ValueError, match=f"Missing required field: {missing_field}"):
            user_service.create_user(user_data)
```

### 2.2 API 测试

```python
# tests/api/test_user_api.py
"""
用户 API 集成测试
"""
import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


class TestUserAPI:
    """用户 API 测试"""
    
    def test_get_user_when_user_exists_should_return_200(
        self, client, mock_user_service
    ):
        """
        [正向] 用户存在时返回 200
        """
        # Arrange
        user_id = "550e8400-e29b-41d4-a716-446655440000"
        mock_user_service.get_user_by_id.return_value = User(
            id=user_id,
            name="张三",
            email="zhangsan@example.com"
        )
        
        # Act
        response = client.get(f"/api/v1/users/{user_id}")
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert data["data"]["id"] == user_id
    
    def test_get_user_when_user_not_exists_should_return_404(
        self, client, mock_user_service
    ):
        """
        [负向] 用户不存在时返回 404
        """
        # Arrange
        user_id = "non-existent-id"
        mock_user_service.get_user_by_id.return_value = None
        
        # Act
        response = client.get(f"/api/v1/users/{user_id}")
        
        # Assert
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_create_user_with_valid_data_should_return_201(
        self, client, mock_user_service
    ):
        """
        [正向] 有效数据创建用户返回 201
        """
        # Arrange
        user_data = {
            "name": "张三",
            "email": "zhangsan@example.com"
        }
        mock_user_service.create_user.return_value = User(
            id="new-user-id",
            **user_data
        )
        
        # Act
        response = client.post("/api/v1/users", json=user_data)
        
        # Assert
        assert response.status_code == 201
        data = response.json()
        assert data["data"]["name"] == user_data["name"]
```

---

## 三、集成测试模板

### 3.1 集成测试用例文档

```markdown
# 集成测试用例

## 测试用例：用户注册流程

| 字段 | 内容 |
|------|------|
| **用例 ID** | IT-001 |
| **优先级** | P0 |
| **前置条件** | 1. 数据库已清空<br>2. 邮件服务可用 |

### 测试步骤

| 步骤 | 操作 | 预期结果 |
|------|------|---------|
| 1 | 访问注册页面 | 显示注册表单 |
| 2 | 填写用户名、邮箱、密码 | 表单校验通过 |
| 3 | 点击注册按钮 | 提示"验证邮件已发送" |
| 4 | 访问邮件中的验证链接 | 账号激活成功 |
| 5 | 使用账号登录 | 登录成功，跳转首页 |

### 异常场景

| 场景 | 操作 | 预期结果 |
|------|------|---------|
| 邮箱已注册 | 使用已存在的邮箱注册 | 提示"邮箱已被注册" |
| 密码不符合规则 | 输入弱密码 | 提示密码规则要求 |
| 验证链接过期 | 点击过期的验证链接 | 提示"链接已过期，请重新发送" |
```

---

## 四、测试数据管理

### 4.1 测试数据工厂

```python
# tests/factories/user_factory.py
"""
用户测试数据工厂
"""
from factory import Factory, Faker, Sequence
from models.user import User


class UserFactory(Factory):
    """用户工厂类"""
    
    class Meta:
        model = User
    
    id = Sequence(lambda n: f"user-{n}")
    name = Faker("name")
    email = Faker("email")
    phone = Faker("phone_number")
    status = 1
    
    @classmethod
    def create_active_user(cls, **kwargs):
        """创建活跃用户"""
        return cls.create(status=1, **kwargs)
    
    @classmethod
    def create_inactive_user(cls, **kwargs):
        """创建禁用用户"""
        return cls.create(status=0, **kwargs)


# 使用示例
def test_with_factory():
    user = UserFactory.create(name="测试用户")
    assert user.name == "测试用户"
```

---

## 五、测试配置

### 5.1 pytest 配置

```ini
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    -v
    --tb=short
    --cov=src
    --cov-report=html
    --cov-fail-under=80
markers =
    unit: 单元测试
    integration: 集成测试
    slow: 慢测试
```

### 5.2 运行测试

```bash
# 运行所有测试
pytest

# 运行单元测试
pytest -m unit

# 运行指定文件
pytest tests/unit/test_user_service.py

# 运行指定用例
pytest tests/unit/test_user_service.py::TestUserService::test_get_user_by_id

# 生成覆盖率报告
pytest --cov=src --cov-report=html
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
2. 测试命名要清晰表达意图
3. 使用 AAA 模式组织测试代码
4. 覆盖正向、负向、边界场景
-->
