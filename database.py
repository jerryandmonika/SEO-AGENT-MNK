"""
数据库模型定义 - 使用 SQLAlchemy ORM
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from werkzeug.security import generate_password_hash, check_password_hash
import config

# 创建基类
Base = declarative_base()

# 用户模型
class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(120), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def set_password(self, password):
        """设置密码哈希"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


# 文章模型
class Article(Base):
    __tablename__ = 'articles'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    outline = Column(Text, nullable=True)  # 大纲
    image_url = Column(String(500), nullable=True)  # 配图 URL
    keywords = Column(String(500), nullable=True)  # 关键词
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f'<Article {self.title[:30]}...>'


# 数据库引擎和会话
engine = create_engine(config.DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

def init_db():
    """初始化数据库 - 创建所有表"""
    Base.metadata.create_all(engine)
    print("数据库初始化完成")

def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # 由调用方负责关闭

def close_db(db):
    """关闭数据库会话"""
    if db:
        db.close()
