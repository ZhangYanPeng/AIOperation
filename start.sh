#!/bin/bash

# 运维智能诊断系统快速启动脚本

set -e

echo "🔧 运维智能诊断系统 - 快速启动"
echo "=================================="

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    exit 1
fi

# 检查 Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

# 创建 .env 文件
if [ ! -f .env ] && [ -f .env.example ]; then
    echo "📝 创建 .env 配置文件..."
    cp .env.example .env
    echo "✅ .env 文件创建完成"
fi

# 启动服务
echo "🚀 启动基础服务..."
echo "⏳ 首次启动需要下载大模型（约5-10分钟），请耐心等待..."

if command -v docker-compose &> /dev/null; then
    docker-compose up -d
else
    docker compose up -d
fi

echo "✅ 基础服务启动完成"

# 等待关键服务就绪
echo "⏳ 等待服务就绪..."
sleep 30

# 检查服务状态
echo "📊 检查服务状态..."

# 检查 Ollama
echo -n "检查 Ollama... "
if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅"
else
    echo "⏳ 正在启动"
fi

# 检查 Elasticsearch
echo -n "检查 Elasticsearch... "
if curl -s http://localhost:9200/_cluster/health > /dev/null; then
    echo "✅"
else
    echo "⏳ 正在启动"
fi

echo ""
echo "🎉 服务启动完成！"
echo "📍 访问地址："
echo "   - 健康检查: http://localhost:8000/api/v1/health"
echo "   - API文档: http://localhost:8000/docs"
echo "   - Kibana: http://localhost:5601"
echo ""
echo "💡 如需启动 Python 应用，请运行："
echo "   python run.py"
echo ""
echo "🛑 停止所有服务："
echo "   docker-compose down"