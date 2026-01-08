# SEO Agent 部署指南

## 快速开始

### 1. 环境准备

确保已安装：
- Python 3.11
- pip
- Docker (可选，用于容器化部署)

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入以下必需配置：
# OPENAI_API_KEY=sk-your-openai-api-key
# BOCHA_API_KEY=your-bocha-api-key
# INVITATION_CODE=SEO2026
# SECRET_KEY=your-random-secret-key
```

### 3. 本地运行

#### 方式 1: 直接运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动应用
python app.py
```

#### 方式 2: 使用启动脚本

```bash
chmod +x start.sh
./start.sh
```

访问: http://localhost:8050

### 4. Docker 部署

```bash
# 构建并启动容器
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 功能说明

### 用户注册
1. 访问 http://localhost:8050/register
2. 输入用户名、密码
3. 输入邀请码（默认: SEO2026）
4. 输入验证码
5. 注册成功后跳转登录

### 内容生成
1. 登录后进入工作台
2. 输入文章主题（必填）
3. 输入关键词（可选）
4. 点击"开始生成"
5. 等待 AI 生成完成（约 30-60 秒）
6. 查看生成的大纲、正文和配图

### 历史记录
- 点击"历史记录"查看所有已生成的文章
- 点击"查看详情"查看完整内容
- 支持复制内容到剪贴板

## 技术架构

### 后端
- Flask 2.3.2: Web 框架
- SQLAlchemy 2.0.25: ORM 数据库
- LangChain 0.3.13: AI 编排
- FAISS: 向量检索

### 前端
- Bootstrap 5: UI 框架
- Marked.js: Markdown 渲染

### AI 能力
- OpenAI GPT-4o-mini: 内容生成
- OpenAI Embeddings: 向量化
- Pollinations.ai: 图片生成

## 常见问题

### Q: 如何修改端口？
A: 编辑 .env 文件中的 FLASK_PORT 变量

### Q: 如何更换 LLM 模型？
A: 编辑 config.py 中的 LLM_MODEL 变量

### Q: FAISS 索引存储在哪里？
A: 默认存储在 data/faiss_index/ 目录

### Q: 如何备份数据？
A: 备份 data/ 目录即可（包含数据库和 FAISS 索引）

## 生产环境建议

1. 使用强密码和随机 SECRET_KEY
2. 配置 HTTPS 反向代理（Nginx）
3. 定期备份 data/ 目录
4. 监控 API 调用额度
5. 使用 Gunicorn 多进程部署

## 许可证

MIT License
