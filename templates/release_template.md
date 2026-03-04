# 发布说明模板 (CHANGELOG)

> 遵循 [Keep a Changelog](https://keepachangelog.com/) 格式

---

# Changelog

本项目的所有重要变更都将记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

---

## [Unreleased]

### Added
- [待发布] 新增功能列表

### Changed
- [待发布] 变更列表

### Deprecated
- [待发布] 即将废弃的功能

### Removed
- [待发布] 已移除的功能

### Fixed
- [待发布] 修复列表

### Security
- [待发布] 安全相关修复

---

## [1.2.0] - 2024-01-15

### Added
- [必填-如有] 新增商品搜索功能，支持关键词、分类筛选
- 新增搜索历史记录，最多保存 10 条
- 新增热门搜索推荐

### Changed
- [选填] 优化首页加载速度，首屏时间从 3s 降至 1.5s
- 商品列表默认排序改为按销量降序

### Fixed
- [必填-如有] 修复 iOS 下商品图片无法加载的问题 (#123)
- 修复订单金额计算精度问题

### Security
- [必填-如有] 修复 XSS 漏洞 (CVE-2024-XXXX)

---

## [1.1.0] - 2024-01-01

### Added
- 新增用户收藏功能
- 新增商品分享功能

### Changed
- 重构订单模块，提升可维护性

### Deprecated
- 旧版 API `/api/v1/products/list` 将在 v2.0 移除，请使用 `/api/v1/products`

### Fixed
- 修复用户登录后 Session 过快失效的问题

---

## [1.0.1] - 2023-12-20

### Fixed
- 修复订单支付状态同步延迟问题
- 修复部分用户无法收到验证码的问题

---

## [1.0.0] - 2023-12-15

### Added
- 🎉 首次发布
- 用户注册、登录、信息管理
- 商品浏览、搜索、详情
- 购物车、下单、支付
- 订单管理

---

## 版本号说明

遵循 [语义化版本 2.0.0](https://semver.org/lang/zh-CN/)：

- **主版本号（MAJOR）**：不兼容的 API 变更
- **次版本号（MINOR）**：向后兼容的功能新增
- **修订号（PATCH）**：向后兼容的问题修复

示例：
- `1.0.0` → `1.0.1`：Bug 修复
- `1.0.1` → `1.1.0`：新功能
- `1.1.0` → `2.0.0`：Breaking Changes

---

## Breaking Changes 标注规范

当版本包含不兼容变更时，必须明确标注：

```markdown
## [2.0.0] - 2024-02-01

### ⚠️ Breaking Changes

- 移除旧版 API `/api/v1/users`，请迁移到 `/api/v2/users`
- 用户数据结构变更，`userName` 字段改为 `name`
- 最低 Node.js 版本要求从 14 升级到 18

### Migration Guide

从 v1.x 升级到 v2.0：

1. 更新 API 调用路径
2. 修改用户字段名称
3. 升级 Node.js 环境
```

---

## 发布检查清单

发布新版本前，确保完成以下检查：

- [ ] 版本号已更新（package.json、代码中的版本常量）
- [ ] CHANGELOG.md 已更新
- [ ] 所有测试通过
- [ ] Breaking Changes 已标注并提供迁移指南
- [ ] 文档已同步更新
- [ ] 已通知相关方

---

## 发布说明模板（快速复制）

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- 

### Changed
- 

### Deprecated
- 

### Removed
- 

### Fixed
- 

### Security
- 
```

---

<!-- 
模板使用说明：
1. 每次发布必须更新 CHANGELOG.md
2. 按时间倒序排列版本
3. Breaking Changes 必须明确标注
4. 提供升级指南
5. 关联 Issue/PR 编号
-->
