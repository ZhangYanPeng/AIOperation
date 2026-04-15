#!/bin/bash

# 启动模拟网管系统 v2.1
# 支持级联自动执行和动态参数设置

echo "启动模拟网管系统 v2.1..."
echo "支持功能:"
echo "- 级联自动执行"
echo "- 动态参数设置"
echo "- AI智能建议"
echo ""

cd /path/to/mock_services

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3环境"
    exit 1
fi

# 安装依赖
echo "安装依赖包..."
pip3 install fastapi uvicorn[standard] pydantic

# 启动服务
echo "启动模拟网管服务..."
echo "服务地址: http://localhost:8080"
echo "API文档: http://localhost:8080/docs"
echo ""

python3 network_service_v2.py