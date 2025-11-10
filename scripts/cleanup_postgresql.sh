#!/bin/bash
# PostgreSQL遗留代码清理脚本
# 用于清理系统中不再使用的PostgreSQL相关代码和配置

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🧹 开始清理PostgreSQL遗留代码..."
echo "项目根目录: $PROJECT_ROOT"

# 1. 备份当前代码
log_info "创建代码备份..."
BACKUP_DIR="${PROJECT_ROOT}_backup_$(date +%Y%m%d_%H%M%S)"
if [ ! -d "$BACKUP_DIR" ]; then
    cp -r "$PROJECT_ROOT" "$BACKUP_DIR"
    log_success "代码备份完成: $BACKUP_DIR"
else
    log_warn "备份目录已存在，跳过备份"
fi

# 2. 停止所有服务
log_info "停止所有Docker服务..."
cd "$PROJECT_ROOT"
docker-compose down 2>/dev/null || log_warn "Docker服务未运行或已停止"

# 3. 清理数据库模型文件
log_info "清理数据库模型文件..."
if [ -d "$PROJECT_ROOT/backend/app/models/database" ]; then
    rm -rf "$PROJECT_ROOT/backend/app/models/database"
    log_success "已删除: backend/app/models/database/"
fi

# 4. 清理配置文件
log_info "清理数据库配置文件..."
if [ -f "$PROJECT_ROOT/config/database.py" ]; then
    rm -f "$PROJECT_ROOT/config/database.py"
    log_success "已删除: config/database.py"
fi

# 5. 更新配置文件中的PostgreSQL引用
log_info "更新配置文件..."

# 更新 config/settings.py
if [ -f "$PROJECT_ROOT/config/settings.py" ]; then
    # 注释掉DATABASE_URL配置
    sed -i.bak '/DATABASE_URL.*postgresql/d' "$PROJECT_ROOT/config/settings.py"
    log_success "已更新: config/settings.py"
fi

# 更新 .env 文件
if [ -f "$PROJECT_ROOT/.env" ]; then
    sed -i.bak '/DATABASE_URL.*postgresql/d' "$PROJECT_ROOT/.env"
    log_success "已更新: .env"
fi

# 更新 .env.example 文件
if [ -f "$PROJECT_ROOT/.env.example" ]; then
    sed -i.bak '/DATABASE_URL.*postgresql/d' "$PROJECT_ROOT/.env.example"
    log_success "已更新: .env.example"
fi

# 6. 清理Docker编排文件中的PostgreSQL服务
log_info "清理Docker编排文件..."

# 清理主docker-compose.yml中的postgres服务
if [ -f "$PROJECT_ROOT/docker-compose.yml" ]; then
    # 创建临时文件
    python3 - <<EOF
import re
import sys

# 读取文件
with open('$PROJECT_ROOT/docker-compose.yml', 'r') as f:
    content = f.read()

# 移除postgres服务定义（包括注释）
content = re.sub(r'(?m)^\s*#.*PostgreSQL.*\n', '', content)
content = re.sub(r'(?m)^\s*postgres:\s*\n((?:\s+.*\n)*)', '', content)

# 移除volumes中的postgres_data
content = re.sub(r'(?m)^\s*postgres_data:.*\n', '', content)

# 移除depends_on中的postgres依赖
content = re.sub(r'(?m)^\s*-\s*postgres\s*\n', '', content)

# 保存文件
with open('$PROJECT_ROOT/docker-compose.yml', 'w') as f:
    f.write(content)
EOF
    log_success "已更新: docker-compose.yml"
fi

# 清理其他docker-compose文件
for file in docker-compose.*.yml; do
    if [ -f "$PROJECT_ROOT/$file" ]; then
        python3 - <<EOF
import re

with open('$PROJECT_ROOT/$file', 'r') as f:
    content = f.read()

# 移除postgres服务
content = re.sub(r'(?m)^\s*#.*PostgreSQL.*\n', '', content)
content = re.sub(r'(?m)^\s*postgres:\s*\n((?:\s+.*\n)*)', '', content)
content = re.sub(r'(?m)^\s*postgres_.*data:.*\n', '', content)
content = re.sub(r'(?m)^\s*-\s*postgres\s*\n', '', content)

with open('$PROJECT_ROOT/$file', 'w') as f:
    f.write(content)
EOF
        log_success "已更新: $file"
    fi
done

# 7. 清理requirements.txt中的PostgreSQL依赖
log_info "清理Python依赖..."
if [ -f "$PROJECT_ROOT/requirements.txt" ]; then
    sed -i.bak '/asyncpg/d' "$PROJECT_ROOT/requirements.txt"
    sed -i.bak '/psycopg/d' "$PROJECT_ROOT/requirements.txt"
    log_success "已更新: requirements.txt"
fi

if [ -f "$PROJECT_ROOT/backend/requirements.txt" ]; then
    sed -i.bak '/asyncpg/d' "$PROJECT_ROOT/backend/requirements.txt"
    sed -i.bak '/psycopg/d' "$PROJECT_ROOT/backend/requirements.txt"
    log_success "已更新: backend/requirements.txt"
fi

# 8. 清理监控配置中的PostgreSQL
log_info "清理监控配置..."
if [ -f "$PROJECT_ROOT/monitoring/grafana/provisioning/datasources/datasources.yml" ]; then
    python3 - <<EOF
import re

with open('$PROJECT_ROOT/monitoring/grafana/provisioning/datasources/datasources.yml', 'r') as f:
    content = f.read()

# 移除PostgreSQL数据源
content = re.sub(r'(?m)^\s*#.*PostgreSQL.*\n', '', content)
content = re.sub(r'(?m)^\s*-\s*name:\s*PostgreSQL\s*\n((?:\s+.*\n)*?)(?=\s*-\s*name:|\Z)', '', content)

with open('$PROJECT_ROOT/monitoring/grafana/provisioning/datasources/datasources.yml', 'w') as f:
    f.write(content)
EOF
    log_success "已更新: monitoring/grafana配置"
fi

# 9. 清理备份文件
log_info "清理备份文件..."
find "$PROJECT_ROOT" -name "*.bak" -delete
log_success "已清理所有.bak备份文件"

# 10. 验证清理结果
log_info "验证清理结果..."
echo ""
echo "========== 清理验证 =========="

# 检查PostgreSQL引用
POSTGRES_REFS=$(grep -r "postgresql" "$PROJECT_ROOT" \
    --exclude-dir=.git \
    --exclude-dir=__pycache__ \
    --exclude-dir=node_modules \
    --exclude-dir=*backup* \
    --exclude="*.md" \
    --exclude="cleanup_postgresql.sh" \
    2>/dev/null | wc -l)

if [ "$POSTGRES_REFS" -eq 0 ]; then
    log_success "✓ 未发现PostgreSQL引用"
else
    log_warn "⚠ 仍有 $POSTGRES_REFS 处PostgreSQL引用（可能在文档或注释中）"
fi

# 检查关键文件是否已删除
if [ ! -d "$PROJECT_ROOT/backend/app/models/database" ]; then
    log_success "✓ 数据库模型目录已删除"
else
    log_error "✗ 数据库模型目录仍然存在"
fi

if [ ! -f "$PROJECT_ROOT/config/database.py" ]; then
    log_success "✓ 数据库配置文件已删除"
else
    log_error "✗ 数据库配置文件仍然存在"
fi

echo ""
log_success "✅ PostgreSQL清理完成！"
echo ""
echo "后续步骤："
echo "  1. 检查备份目录: $BACKUP_DIR"
echo "  2. 启动enhanced_api_server_v2.py测试系统"
echo "  3. 验证Elasticsearch存储功能正常"
echo "  4. 检查系统日志中无PostgreSQL错误"
echo ""

