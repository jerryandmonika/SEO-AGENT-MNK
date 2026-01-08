"""
Flask 主应用 - SEO Agent 智能体工作站
"""
import os
import json
import requests
import random
import re  # 用于清洗文本格式
from datetime import datetime

# 引入 Flask 框架的核心组件
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
# 引入用户登录管理组件
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin

# 引入项目配置和工具
import config
from database import init_db, get_db, close_db, User, Article
from rag_engine import get_rag_engine
from utils.captcha_tool import get_captcha

# ==================== 1. 系统初始化 ====================

# 实例化 Flask 应用
app = Flask(__name__)
# 设置 Session 密钥 (从 config 读取，保证安全)
app.config['SECRET_KEY'] = config.SECRET_KEY

# 初始化登录管理器 (处理用户 Cookie 和 Session)
login_manager = LoginManager()
login_manager.init_app(app)
# 如果用户未登录，自动跳转到这个路由 ('login')
login_manager.login_view = 'login'


# 定义用户模型 (用于 Flask-Login 记录当前用户状态)
class UserModel(UserMixin):
    def __init__(self, user_id, username):
        self.id = user_id
        self.username = username


# 用户加载回调：每次请求都会调用，通过 ID 从数据库把用户找出来
@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    try:
        # 查询数据库，确认用户存在
        user = db.query(User).filter_by(id=int(user_id)).first()
        if user:
            return UserModel(user.id, user.username)
    finally:
        close_db(db)  # 记得关闭数据库连接
    return None


# ==================== 2. 页面路由 (Web 接口) ====================

@app.route('/')
def index():
    """系统首页 - SEO 工作台"""
    # 鉴权：如果没登录，踢去登录页
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    # 渲染首页模板，并传入用户名
    return render_template('index.html', username=current_user.username)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """用户登录接口"""
    if request.method == 'POST':
        # 获取前端提交的 JSON 数据
        data = request.get_json()

        # 1. 校验验证码 (不区分大小写)
        # session.get('captcha_code') 是生成图片时存下的正确答案
        if data.get('captcha', '').upper() != session.get('captcha_code', '').upper():
            return jsonify({'success': False, 'message': '验证码错误'})

        db = get_db()
        try:
            # 2. 查询用户
            user = db.query(User).filter_by(username=data.get('username')).first()
            # 3. 校验密码哈希
            if user and user.check_password(data.get('password')):
                # 登录成功，写入浏览器 Session
                login_user(UserModel(user.id, user.username))
                return jsonify({'success': True, 'message': '登录成功'})
            return jsonify({'success': False, 'message': '用户名或密码错误'})
        finally:
            close_db(db)

    # GET 请求则展示登录页面
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """用户注册接口"""
    if request.method == 'POST':
        data = request.get_json()

        # 1. 校验验证码
        if data.get('captcha', '').upper() != session.get('captcha_code', '').upper():
            return jsonify({'success': False, 'message': '验证码错误'})

        # 2. 校验邀请码 (防止外人随意注册)
        if data.get('invitation_code') != config.INVITATION_CODE:
            return jsonify({'success': False, 'message': '邀请码错误'})

        db = get_db()
        try:
            # 3. 检查重名
            if db.query(User).filter_by(username=data.get('username')).first():
                return jsonify({'success': False, 'message': '用户名已存在'})

            # 4. 创建新用户 (密码会自动加密)
            new_user = User(username=data.get('username'))
            new_user.set_password(data.get('password'))
            db.add(new_user)
            db.commit()
            return jsonify({'success': True, 'message': '注册成功'})
        finally:
            close_db(db)

    return render_template('register.html')


@app.route('/logout')
@login_required  # 保护路由：只有登录才能退出
def logout():
    """退出登录"""
    logout_user()  # 清除 Session
    return redirect(url_for('login'))


@app.route('/captcha')
def captcha():
    """生成验证码图片"""
    code, image = get_captcha()
    # 将正确答案存入 Session，供后续比对
    session['captcha_code'] = code.upper()
    # 返回图片流
    return send_file(image, mimetype='image/png')


@app.route('/history')
@login_required
def history():
    """历史记录页面"""
    db = get_db()
    try:
        # 按时间倒序查询当前用户的文章
        articles = db.query(Article).filter_by(user_id=current_user.id).order_by(Article.created_at.desc()).all()
        return render_template('history.html', articles=articles)
    finally:
        close_db(db)


@app.route('/article/<int:article_id>')
@login_required
def view_article(article_id):
    """查看单篇文章详情 (API)"""
    db = get_db()
    try:
        # 只能看自己的文章
        article = db.query(Article).filter_by(id=article_id, user_id=current_user.id).first()
        if not article:
            return jsonify({'success': False, 'message': '文章不存在'}), 404
        return jsonify({
            'success': True,
            'article': {
                'id': article.id,
                'title': article.title,
                'content': article.content,
                'image_url': article.image_url
            }
        })
    finally:
        close_db(db)


# ==================== 3. AI Agent 核心流水线 ====================

@app.route('/generate', methods=['POST'])
@login_required
def generate_content():
    """
    【核心逻辑】执行 SEO 内容生成全流程
    """
    data = request.get_json()
    topic = data.get('topic', '')
    keywords = data.get('keywords', '')

    # 基础校验
    if not topic:
        return jsonify({'success': False, 'message': '请输入主题'})

    try:
        # --- 第一步：趋势搜索 (Trend Hunter) ---
        print(f"🚀 [1/5] 启动任务: {topic}")
        trend_results = search_trends(topic, keywords)

        # --- 第二步：生成大纲 (Outliner) ---
        print(f"📝 [2/5] 规划大纲...")
        outline = generate_outline(topic, keywords, trend_results)

        # --- 第三步：生成正文 (Writer) ---
        print(f"✍️ [3/5] 撰写正文...")
        content = generate_article(topic, outline, keywords, trend_results)

        # --- 第四步：生成配图 (Artist) ---
        print(f"🎨 [4/5] 绘制配图...")
        image_url = generate_image(topic)

        # --- 第五步：保存归档 (Archiver) ---
        print(f"💾 [5/5] 保存数据...")
        article_id = save_article(current_user.id, topic, content, outline, image_url, keywords)

        # 返回成功结果
        return jsonify({
            'success': True,
            'message': '生成成功',
            'article_id': article_id,
            'title': topic,
            'outline': outline,
            'content': content,
            'image_url': image_url
        })

    except Exception as e:
        # 捕获所有异常，防止服务器崩溃
        print(f"❌ 处理失败: {e}")
        # 即使失败，也尽量返回一个友好的错误信息
        return jsonify({'success': False, 'message': f"生成过程中断: {str(e)}"})


def search_trends(topic: str, keywords: str) -> dict:
    """
    搜索模块：结合 Bocha 联网搜索 和 FAISS 本地知识库
    """
    results = {'bocha_results': [], 'similar_articles': []}

    # 1. Bocha 联网搜索 (获取最新资讯)
    if config.BOCHA_API_KEY:
        try:
            url = "https://api.bochaai.com/v1/web-search"
            headers = {
                "Authorization": f"Bearer {config.BOCHA_API_KEY}",
                "Content-Type": "application/json"
            }
            # 加上 'news' 关键词，确保搜到的是新闻
            payload = {
                "query": f"{topic} {keywords} news",
                "freshness": "noLimit",
                "summary": True,
                "count": 6
            }
            # 设置超时 10秒，防止网络卡死
            resp = requests.post(url, json=payload, headers=headers, timeout=10)

            if resp.status_code == 200:
                data = resp.json()
                # 兼容不同的 API 返回格式
                items = data.get('data', {}).get('webPages', {}).get('value', []) or data.get('results', [])
                # 取前 6 条结果
                for item in items[:6]:
                    results['bocha_results'].append({
                        'title': item.get('name') or item.get('title'),
                        'snippet': item.get('snippet') or item.get('summary')
                    })
        except Exception as e:
            print(f"⚠️ Bocha 搜索跳过 (原因: {e})")

    # 2. FAISS 本地检索 (参考历史文章，避免重复)
    try:
        rag = get_rag_engine()
        results['similar_articles'] = rag.search_similar_articles(f"{topic} {keywords}", top_k=2)
    except:
        pass  # 如果向量库没准备好，静默失败，不影响主流程

    return results


def generate_outline(topic: str, keywords: str, trend_results: dict) -> str:
    """生成文章大纲"""
    rag = get_rag_engine()

    # 构建 Prompt
    similar_info = "\n".join([
        f"- {art['title']}" for art in trend_results.get('similar_articles', [])[:3]
    ])

    prompt = f"""你是一名专业的 SEO 内容策划师。请为以下主题生成一个详细的文章大纲。

主题: {topic}
关键词: {keywords}

已有相似文章:
{similar_info if similar_info else '无'}

要求:
1. 大纲应包含 3-5 个主要章节
2. 每个章节下有 2-3 个子标题
3. 确保内容与已有文章有差异化
4. 使用 Markdown 格式输出

请直接输出大纲，不要有其他说明文字。"""

    try:
        response = rag.llm.invoke(prompt)
        outline = response.content.strip()
        return outline
    except Exception as e:
        print(f"大纲生成失败: {e}")
        return f"# {topic}\n\n## 简介\n\n## 核心内容\n\n## 总结"


def generate_article(topic: str, outline: str, keywords: str, trend_results: dict) -> str:
    """
    正文生成模块：带有时间感知和防幻觉机制
    """
    rag = get_rag_engine()
    # 获取当前真实时间，防止 AI 以为还在 2023 年
    current_date = datetime.now().strftime("%Y年%m月%d日")

    # 构造新闻素材
    news_context = ""
    if trend_results['bocha_results']:
        news_context = "【真实新闻素材】:\n" + "\n".join(
            [f"- {item['snippet']}" for item in trend_results['bocha_results']])

    # 构造 Prompt
    prompt = f"""你是一名资深编辑。今天是 {current_date}。
请撰写文章 "{topic}"。

{news_context}

大纲:
{outline}

⚠️ 写作要求:
1. **回顾视角**: 如果素材里的事件发生在过去（如2025年或更早），请用“回顾”口吻。
2. **自然时间**: 不要生硬地在开头播报“今天是{current_date}”，除非很有必要。
3. **内容详实**: 字数 2000+，使用 Markdown 格式排版。
"""
    try:
        return rag.llm.invoke(prompt).content.strip()
    except:
        return "文章生成服务暂时繁忙，请稍后重试。"


def generate_image(topic: str) -> str:
    """生成配图 (VIP带钥匙版)"""
    try:
        rag = get_rag_engine()
        # 1. 翻译 Prompt
        resp = rag.llm.invoke(f"Translate this topic to a short, vivid English prompt for AI art: {topic}")
        eng_prompt = requests.utils.quote(resp.content.strip())

        # 2. 构造基础 URL (Flux模型 + 去水印)
        # 注意：这里我们先造一个基础的链接
        base_url = f"https://image.pollinations.ai/prompt/{eng_prompt}?width=1024&height=768&model=flux&nologo=true"

        # 3. 【关键一步】把你的 VIP Key 挂上去！
        # 如果 config 里有 Key，就拼在后面
        if config.POLLINATIONS_API_KEY:
            # Pollinations 识别 Key 的参数通常是 'api_key' 或 'token'
            # 我们直接把你的 Key 加上去
            # 必须改成 token，服务器才认！
            return f"{base_url}&token={config.POLLINATIONS_API_KEY}"

        # 如果没有 Key，就返回基础链接
        return base_url

    except Exception as e:
        print(f"配图生成失败: {e}")
        return "https://via.placeholder.com/800"


def save_article(user_id, title, content, outline, image_url, keywords):
    """
    保存模块：同时写入 SQLite 数据库和 FAISS 向量库
    """
    db = get_db()
    try:
        # 1. 写入关系型数据库 (持久化存储)
        article = Article(
            user_id=user_id,
            title=title,
            content=content,
            outline=outline,
            image_url=image_url,
            keywords=keywords
        )
        db.add(article)
        db.commit()
        db.refresh(article)  # 刷新以获取新生成的 ID

        # 2. 写入向量库 (用于未来的 RAG 检索)
        try:
            get_rag_engine().add_article(article.id, title, content, keywords)
        except:
            print("⚠️ 向量库写入失败，但不影响文章保存")

        return article.id
    finally:
        close_db(db)


# ==================== 4. 程序入口 ====================

if __name__ == '__main__':
    # 初始化数据库表结构
    init_db()
    # 预加载 RAG 引擎
    get_rag_engine()
    # 启动 Flask 服务 (Debug模式方便调试)
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=True)