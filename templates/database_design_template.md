# 数据库设计文档模板

> [必填] 项目名称 - 数据库设计文档

---

## 文档信息

| 字段 | 内容 |
|------|------|
| **版本** | [必填] v1.0 |
| **数据库类型** | [必填] MySQL 8.0 / PostgreSQL 15 |
| **字符集** | [必填] utf8mb4 |
| **排序规则** | [必填] utf8mb4_unicode_ci |

---

## 一、ER 图

**[必填] 实体关系图**

```
┌─────────────┐       ┌─────────────┐
│   users     │       │   orders    │
├─────────────┤       ├─────────────┤
│ id (PK)     │───┐   │ id (PK)     │
│ name        │   │   │ user_id(FK) │◄──┘
│ email       │   └──►│ total       │
│ created_at  │       │ status      │
└─────────────┘       │ created_at  │
                      └─────────────┘
                            │
                            ▼
                      ┌─────────────┐
                      │order_items  │
                      ├─────────────┤
                      │ id (PK)     │
                      │ order_id(FK)│◄──┘
                      │ product_id  │
                      │ quantity    │
                      │ price       │
                      └─────────────┘
```

---

## 二、表结构定义

### 2.1 [表名：users]

**用途**：[必填] 用户信息表

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|-------|------|
| id | CHAR(36) | 是 | UUID() | 主键，UUID |
| name | VARCHAR(100) | 是 | - | 用户名 |
| email | VARCHAR(255) | 是 | - | 邮箱，唯一 |
| password_hash | VARCHAR(255) | 是 | - | 密码哈希 |
| phone | VARCHAR(20) | 否 | NULL | 手机号 |
| status | TINYINT | 是 | 1 | 状态：1-正常，0-禁用 |
| created_at | TIMESTAMP | 是 | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 是 | CURRENT_TIMESTAMP | 更新时间 |
| created_by | CHAR(36) | 否 | NULL | 创建人 |
| updated_by | CHAR(36) | 否 | NULL | 更新人 |
| deleted_at | TIMESTAMP | 否 | NULL | 软删除时间 |

**索引**：

| 索引名 | 字段 | 类型 | 说明 |
|-------|------|------|------|
| PRIMARY | id | 主键 | |
| uk_email | email | 唯一 | 邮箱唯一 |
| idx_status | status | 普通 | 按状态筛选 |
| idx_created_at | created_at | 普通 | 按时间排序 |

**DDL**：

```sql
CREATE TABLE users (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name VARCHAR(100) NOT NULL COMMENT '用户名',
    email VARCHAR(255) NOT NULL COMMENT '邮箱',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    phone VARCHAR(20) COMMENT '手机号',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-正常，0-禁用',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    created_by CHAR(36) COMMENT '创建人',
    updated_by CHAR(36) COMMENT '更新人',
    deleted_at TIMESTAMP NULL COMMENT '软删除时间',
    
    UNIQUE KEY uk_email (email),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户信息表';
```

---

### 2.2 [表名：orders]

**用途**：[必填] 订单表

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
|-------|------|------|-------|------|
| id | CHAR(36) | 是 | UUID() | 主键 |
| order_no | VARCHAR(32) | 是 | - | 订单号，唯一 |
| user_id | CHAR(36) | 是 | - | 用户 ID，外键 |
| total | DECIMAL(10,2) | 是 | 0.00 | 订单总金额 |
| status | TINYINT | 是 | 0 | 状态：0-待支付，1-已支付，2-已发货，3-已完成，4-已取消 |
| paid_at | TIMESTAMP | 否 | NULL | 支付时间 |
| created_at | TIMESTAMP | 是 | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 是 | CURRENT_TIMESTAMP | 更新时间 |

**索引**：

| 索引名 | 字段 | 类型 | 说明 |
|-------|------|------|------|
| PRIMARY | id | 主键 | |
| uk_order_no | order_no | 唯一 | 订单号唯一 |
| idx_user_id | user_id | 普通 | 按用户查询 |
| idx_status | status | 普通 | 按状态筛选 |

**DDL**：

```sql
CREATE TABLE orders (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    order_no VARCHAR(32) NOT NULL COMMENT '订单号',
    user_id CHAR(36) NOT NULL COMMENT '用户ID',
    total DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '订单总金额',
    status TINYINT NOT NULL DEFAULT 0 COMMENT '订单状态',
    paid_at TIMESTAMP NULL COMMENT '支付时间',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    UNIQUE KEY uk_order_no (order_no),
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    
    CONSTRAINT fk_orders_user_id FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';
```

---

## 三、索引策略

### 3.1 索引设计原则

1. 主键使用 UUID，避免自增 ID 暴露业务量
2. 外键字段必须建索引
3. 高频查询字段建复合索引
4. 遵循最左前缀原则

### 3.2 索引清单

| 表名 | 索引名 | 字段 | 类型 | 用途 |
|------|-------|------|------|------|
| users | uk_email | email | 唯一 | 邮箱唯一性 |
| orders | idx_user_status | user_id, status | 复合 | 按用户查订单 |

---

## 四、分片策略

**[选填] 分库分表方案**

### 4.1 分片键

- [示例：订单表按 user_id 分片]

### 4.2 分片规则

- [示例：user_id % 16，分 16 个分片]

---

## 五、数据迁移

**[选填] 迁移计划**

### 5.1 迁移步骤

1. 创建新表结构
2. 数据全量同步
3. 增量同步验证
4. 切换流量
5. 清理旧数据

### 5.2 回滚方案

- [示例：保留旧表 30 天，支持快速回切]

---

## 六、数据字典

**[选填] 枚举值、状态码说明**

### 状态码

| 状态 | 值 | 说明 |
|------|-----|------|
| PENDING | 0 | 待支付 |
| PAID | 1 | 已支付 |
| SHIPPED | 2 | 已发货 |
| COMPLETED | 3 | 已完成 |
| CANCELLED | 4 | 已取消 |

---

## 变更记录

| 日期 | 版本 | 变更内容 | 变更人 |
|------|------|---------|-------|
| YYYY-MM-DD | v1.0 | 初始版本 | 姓名 |

---

<!-- 
模板使用说明：
1. 每个表按照模板格式定义
2. DDL 必须可执行
3. 索引设计要有依据
4. 大表考虑分片策略
-->
