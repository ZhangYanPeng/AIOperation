#!/bin/bash

# 运维智能诊断系统快速测试脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}开始测试运维智能诊断系统...${NC}"

# 检查Python环境
echo -e "${YELLOW}检查Python环境...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}错误: Python 3 未安装${NC}"
    exit 1
fi

python_version=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}Python版本: $python_version${NC}"

# 检查必需的Python包
echo -e "${YELLOW}检查Python依赖...${NC}"
cd backend

if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}错误: requirements.txt 文件不存在${NC}"
    exit 1
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}创建Python虚拟环境...${NC}"
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo -e "${YELLOW}安装Python依赖...${NC}"
pip install -r requirements.txt

# 检查配置文件
echo -e "${YELLOW}检查配置文件...${NC}"
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}配置文件不存在，复制示例配置...${NC}"
    cp .env.example .env
fi

# 测试基本导入
echo -e "${YELLOW}测试基本模块导入...${NC}"
python3 -c "
try:
    from app.core.config import settings
    from app.models.database import Base
    from app.services.llm.ollama_client import OllamaClient
    print('✓ 基本模块导入成功')
except ImportError as e:
    print(f'✗ 模块导入失败: {e}')
    exit(1)
"

# 测试配置加载
echo -e "${YELLOW}测试配置加载...${NC}"
python3 -c "
from app.core.config import settings
print(f'✓ 应用名称: {settings.app_name}')
print(f'✓ 应用版本: {settings.app_version}')
print(f'✓ 数据库URL: {settings.database_url[:30]}...')
"

# 测试FastAPI应用创建
echo -e "${YELLOW}测试FastAPI应用创建...${NC}"
python3 -c "
from app.main import create_app
app = create_app()
print(f'✓ FastAPI应用创建成功')
print(f'✓ 应用标题: {app.title}')
"

echo -e "${GREEN}基础测试完成!${NC}"
echo ""
echo -e "${YELLOW}注意事项:${NC}"
echo "1. 确保PostgreSQL服务正在运行 (端口5432)"
echo "2. 确保Redis服务正在运行 (端口6379)" 
echo "3. 可选: 安装Ollama并下载qwen2:7b模型"
echo "4. 可选: 启动Kafka服务 (端口9092)"
echo ""
echo -e "${YELLOW}启动后端服务:${NC}"
echo "cd backend && source venv/bin/activate"
echo "uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo -e "${YELLOW}启动前端服务:${NC}" 
echo "cd frontend && npm install && npm start"
echo ""
echo -e "${GREEN}系统准备就绪！${NC}"