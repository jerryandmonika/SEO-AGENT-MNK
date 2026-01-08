#!/bin/bash

# SEO Agent 启动脚本

echo "========================================="
echo "  SEO Agent 智能体工作站 启动脚本"
echo "========================================="

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "错误: .env 文件不存在"
    echo "请复制 .env.example 为 .env 并填入配置"
    exit 1
fi

# 检查 Python 版本
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "Python 版本: $python_version"

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 创建数据目录
mkdir -p data

# 启动应用
echo "启动 SEO Agent..."
python app.py
