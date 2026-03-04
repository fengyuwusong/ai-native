# AI Native 工作流 MVP 项目

![Version](https://img.shields.io/badge/version-1.0.0--demo-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Python](https://img.shields.io/badge/python-3.9+-blue) ![Code Style](https://img.shields.io/badge/code%20style-black-black)

> 目标：跑通 AI 驱动的需求研发落地全流程自动化

## 项目愿景

通过 AI 驱动的方式，完成需求研发落地**全流程自动化**。

- **AI 驱动**：所有工作流均可以通过 AI 赋能，提高产出效率
- **全流程自动化**：所有工作流均可自动化运转，无需人工介入即可得到最终产物

## 角色分工

| 角色 | 职责 |
|------|------|
| AI【执行者】 | 全知全能、不知疲倦，严格遵循指令执行 |
| 产研团队【指导者】 | 下达明确指令，对 AI 产物负责，评分标注反馈 |
| 研发效能团队【组织者】 | 定义工作流规范、最佳实践，持续优化迭代 |

## 文档来源

- [AI Native 工作流模式探索](https://www.notion.so/automizely/AI-Native-3119d972864f8006b50bc4061e9ddeb1)

---

## 相关文档

### 核心文档

- [行动计划](./ACTION_PLAN.md)
- [技术架构](./TECHNICAL_ARCHITECTURE.md)
- [产物标准](./DELIVERABLE_STANDARDS.md)
- [Agent 设计](./AGENT_DESIGN.md)

### 使用文档

- [用户指南](./docs/USER_GUIDE.md) - 如何使用 AI Native 工作流
- [API 参考](./docs/API_REFERENCE.md) - 详细的 API 文档
- [开发指南](./docs/DEVELOPMENT.md) - 开发环境配置与贡献指南
- [CI/CD 说明](./docs/CI_CD.md) - 持续集成与部署流程

## 项目结构

```
ai-native-workflow-mvp/
├── docs/                    # 文档目录
│   ├── USER_GUIDE.md       # 用户指南
│   ├── API_REFERENCE.md    # API 参考
│   ├── DEVELOPMENT.md      # 开发指南
│   └── CI_CD.md            # CI/CD 说明
├── mvp-impl/               # MVP 实现代码
│   ├── workflow.py         # 核心工作流引擎
│   ├── agent_plugin.py     # Agent 插件系统
│   ├── quality_scorer.py   # 质量评分器
│   ├── database.py         # 数据库层
│   ├── notification.py     # 通知系统
│   ├── audit.py            # 审计与监控
│   ├── output/             # 生成的产物输出
│   ├── data/               # 数据存储
│   └── tests/              # 测试代码
├── mvp-web/                # Web 界面（FastAPI）
│   └── static/             # 静态资源
├── templates/              # 产物模板
├── .github/                # GitHub Actions 配置
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量示例
└── README.md               # 本文件
```

## 快速开始

### 环境准备

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd ai-native-workflow-mvp
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置环境变量**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，填入你的 LLM API 密钥
   ```

### 运行方式

**Web 服务**
```bash
cd mvp-impl
python -m uvicorn web:app --host 0.0.0.0 --port 8080
```

**命令行方式**
```bash
cd mvp-impl
python workflow.py
```

**运行测试**
```bash
cd mvp-impl
pytest tests/
```

详细配置和使用说明，请参考 [用户指南](./docs/USER_GUIDE.md) 和 [开发指南](./docs/DEVELOPMENT.md)。
