# SEO Agent - 智能体工作站

## 项目简介
商业级 SEO 内容生成系统，集成多智能体 RAG 架构，支持趋势分析、内容生成和智能配图。

## 技术栈
- **Backend**: Python 3.11 + Flask 2.3.2
- **AI**: LangChain 0.3.13 + OpenAI API
- **RAG**: FAISS + SQLAlchemy
- **Deploy**: Docker + Gunicorn

## 快速开始

### 1. 环境配置
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 填入你的 API Keys
# OPENAI_API_KEY=sk-xxx
# BOCHA_API_KEY=xxx
# INVITATION_CODE=SEO2026
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 运行应用
```bash
python app.py
```

访问: http://localhost:8050

### 4. Docker 部署
```bash
docker-compose up -d
```

## 项目结构
```
seo-agent/
├── app.py                 # Flask 主应用
├── config.py              # 配置文件
├── database.py            # 数据库模型
├── rag_engine.py          # RAG 核心引擎
├── requirements.txt       # 依赖清单
├── Dockerfile             # Docker 镜像
├── docker-compose.yml     # Docker 编排
├── utils/
│   └── captcha_tool.py    # 验证码工具
├── templates/             # HTML 模板
│   ├── login.html
│   ├── register.html
│   ├── index.html
│   └── history.html
├── static/                # 静态资源
└── data/                  # 数据存储
    ├── seo_agent.db       # SQLite 数据库
    └── faiss_index/       # FAISS 向量索引
```

## 功能特性
- 用户鉴权 (验证码 + 邀请码)
- 趋势猎手 (Bocha API + FAISS 去重)
- 智能大纲生成
- Markdown 内容输出
- AI 配图 (Pollinations.ai)
- 历史记录管理

## License
MIT
