# API 设计文档模板

> [必填] API 名称 - 接口设计文档

---

## 文档信息

| 字段 | 内容 |
|------|------|
| **版本** | [必填] v1.0 |
| **Base URL** | [必填] https://api.example.com/v1 |
| **认证方式** | [必填] Bearer Token / API Key / OAuth 2.0 |

---

## 通用规范

### 请求头

| Header | 必填 | 说明 |
|--------|------|------|
| Authorization | 是 | Bearer {token} |
| Content-Type | 是 | application/json |
| Accept | 否 | application/json |
| X-Request-ID | 否 | 请求追踪 ID |

### 响应格式

**成功响应**：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    // 响应数据
  }
}
```

**错误响应**：

```json
{
  "code": 40001,
  "message": "参数错误",
  "data": null
}
```

### 通用错误码

| 错误码 | 说明 |
|-------|------|
| 0 | 成功 |
| 40001 | 参数错误 |
| 40101 | 未授权 |
| 40301 | 禁止访问 |
| 40401 | 资源不存在 |
| 50001 | 服务器内部错误 |

---

## 接口定义

### 1. [接口名称]

**[必填] 接口描述**

[示例：根据关键词搜索商品列表]

#### 基本信息

| 字段 | 值 |
|------|-----|
| **路径** | [必填] /api/v1/search |
| **方法** | [必填] GET |
| **认证** | [必填] 是/否 |
| **限流** | [选填] 100 次/分钟 |

#### 请求参数

**Query Parameters**：

| 参数名 | 类型 | 必填 | 说明 | 示例 |
|-------|------|------|------|------|
| keyword | string | 是 | 搜索关键词 | "手机" |
| page | integer | 否 | 页码，默认 1 | 1 |
| page_size | integer | 否 | 每页数量，默认 20，最大 100 | 20 |
| sort_by | string | 否 | 排序字段：relevance/price/sales | "relevance" |
| order | string | 否 | 排序方向：asc/desc | "desc" |

#### 请求示例

```http
GET /api/v1/search?keyword=手机&page=1&page_size=20 HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

#### 响应 Schema

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 100,
    "page": 1,
    "page_size": 20,
    "items": [
      {
        "id": "string",
        "name": "string",
        "price": "number",
        "image_url": "string",
        "sales_count": "integer",
        "relevance_score": "number"
      }
    ]
  }
}
```

#### 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| data.total | integer | 总记录数 |
| data.page | integer | 当前页码 |
| data.page_size | integer | 每页数量 |
| data.items[].id | string | 商品 ID |
| data.items[].name | string | 商品名称 |
| data.items[].price | number | 商品价格 |
| data.items[].image_url | string | 商品图片 URL |
| data.items[].sales_count | integer | 销量 |
| data.items[].relevance_score | number | 相关性分数 |

#### 错误码

| 错误码 | 说明 | 处理建议 |
|-------|------|---------|
| 40001 | keyword 参数为空 | 提示用户输入关键词 |
| 40002 | page_size 超过限制 | 使用默认值或最大值 |

---

### 2. [接口名称]

**[必填] 接口描述**

[示例：获取搜索建议]

#### 基本信息

| 字段 | 值 |
|------|-----|
| **路径** | [必填] /api/v1/search/suggest |
| **方法** | [必填] GET |
| **认证** | [必填] 否 |

#### 请求参数

| 参数名 | 类型 | 必填 | 说明 |
|-------|------|------|------|
| keyword | string | 是 | 输入的关键词 |
| limit | integer | 否 | 返回数量，默认 10 |

#### 响应示例

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "suggestions": [
      "手机壳",
      "手机支架",
      "手机充电器"
    ]
  }
}
```

---

## 版本管理

### 版本策略

- URL 路径版本：`/api/v1/`, `/api/v2/`
- 向后兼容的变更不升级大版本
- Breaking Changes 必须升级大版本

### 变更日志

| 版本 | 日期 | 变更内容 |
|------|------|---------|
| v1.0 | YYYY-MM-DD | 初始版本 |

---

## OpenAPI 规范

**[选填] 完整的 OpenAPI 3.0 规范 YAML**

```yaml
openapi: 3.0.0
info:
  title: Search API
  version: 1.0.0
servers:
  - url: https://api.example.com/v1
paths:
  /search:
    get:
      summary: 搜索商品
      parameters:
        - name: keyword
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SearchResponse'
components:
  schemas:
    SearchResponse:
      type: object
      properties:
        code:
          type: integer
        message:
          type: string
        data:
          type: object
```

---

<!-- 
模板使用说明：
1. 每个接口按照模板格式定义
2. 请求/响应示例必须完整
3. 错误码要覆盖所有异常场景
4. 建议使用 OpenAPI 规范自动生成文档
-->
