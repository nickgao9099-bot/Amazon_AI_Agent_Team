#!/bin/bash

# Amazon AI Agent Team - 启动脚本
# 运行前请确保已安装 Python 3.9+ 和所需依赖

echo "🚀 正在启动 Amazon AI Agent 运营工作台..."

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python3，请先安装 Python 3.9+"
    echo "   访问 https://www.python.org/downloads/ 下载安装"
    exit 1
fi

# 检查依赖是否已安装
if ! python3 -c "import streamlit" &> /dev/null; then
    echo "📦 首次运行，正在安装依赖..."
    pip3 install -r requirements.txt
    
    if [ $? -ne 0 ]; then
        echo "❌ 依赖安装失败，请检查网络连接"
        exit 1
    fi
    echo "✅ 依赖安装完成"
fi

# 检查数据库目录
mkdir -p database
mkdir -p data/raw
mkdir -p data/processed
mkdir -p outputs/daily_reports
mkdir -p outputs/ads_reports
mkdir -p outputs/exported_excels

echo "🌐 正在启动应用..."
echo "📍 启动后请访问: http://localhost:8501"
echo ""

# 启动 Streamlit
python3 -m streamlit run app/main.py

# 如果用户按 Ctrl+C 退出
echo ""
echo "👋 已退出 Amazon AI Agent 运营工作台"
