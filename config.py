"""
配置文件 - 加载环境变量和系统配置
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 1. 强制加载 .env 文件
load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent

# Flask 配置
SECRET_KEY = os.getenv('SECRET_KEY', 'xiaomo-loves-husband-forever')
FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
FLASK_PORT = int(os.getenv('FLASK_PORT', 8050))

# ==================== OpenAI 配置 (关键修复) ====================
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# [修复] 优先读取 OPENAI_API_BASE (你 .env 里写的名字)，读不到再读 OPENAI_BASE_URL
OPENAI_BASE_URL = os.getenv('OPENAI_API_BASE') or os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')

# [调试] 打印出来看看对不对 (启动时会在黑色窗口显示)
print(f"Loaded OpenAI Base URL: {OPENAI_BASE_URL}")

# ==================== 其他配置 ====================

# Bocha API 配置
BOCHA_API_KEY = os.getenv('BOCHA_API_KEY')

# 邀请码配置
INVITATION_CODE = os.getenv('INVITATION_CODE', 'SEO2026')

# 数据库配置 ([修复] 改为根目录，配合你的截图)
DATABASE_URL = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/seo_agent.db')

# FAISS 索引路径 ([修复] 改为根目录，配合你的截图)
FAISS_INDEX_PATH = os.getenv('FAISS_INDEX_PATH', str(BASE_DIR / 'faiss_index'))

# Pollinations.ai 图片生成 API
POLLINATIONS_API_URL = 'https://image.pollinations.ai/prompt/{prompt}?width=1024&height=768&model=flux&nologo=true'
POLLINATIONS_API_KEY = os.getenv('POLLINATIONS_API_KEY')

# LLM 模型配置
LLM_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
EMBEDDING_MODEL = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')

# RAG 配置
TOP_K_SIMILAR = 5
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200