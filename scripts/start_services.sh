#!/bin/bash
# 系统启动脚本

set -e

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# 默认使用生产环境
ENV="${1:-production}"

echo "🚀 运维智能诊断系统 - 启动服务"
echo "环境: $ENV"
echo ""

# 选择docker-compose文件
case "$ENV" in
    "production"|"prod")
        COMPOSE_FILE="docker-compose.production.yml"
        ;;
    "development"|"dev")
        COMPOSE_FILE="docker-compose.dev-new.yml"
        ;;
    "minimal"|"min")
        COMPOSE_FILE="docker-compose.minimal-new.yml"
        ;;
    *)
        log_error "未知环境: $ENV"
        echo "用法: $0 [production|development|minimal]"
        exit 1
        ;;
esac

if [ ! -f "$COMPOSE_FILE" ]; then
    log_error "配置文件不存在: $COMPOSE_FILE"
    exit 1
fi

log_info "使用配置文件: $COMPOSE_FILE"

# 创建必要目录
log_info "创建必要目录..."
mkdir -p uploads knowledge_base logs nginx/conf.d nginx/ssl

# 检查环境配置文件
ENV_FILE=".env.$ENV"
if [ -f "$ENV_FILE" ]; then
    log_info "使用环境配置: $ENV_FILE"
    cp "$ENV_FILE" .env
else
    log_warn "环境配置文件不存在: $ENV_FILE，使用默认配置"
fi

# 启动服务
log_info "启动Docker服务..."
docker-compose -f "$COMPOSE_FILE" up -d

# 等待服务就绪
log_info "等待服务启动..."
sleep 10

# 检查服务状态
log_info "检查服务状态..."
docker-compose -f "$COMPOSE_FILE" ps

echo ""
log_success "✅ 服务启动完成！"
echo ""
echo "服务访问地址："
echo "  - API服务: http://localhost:8000"
echo "  - Elasticsearch: http://localhost:9200"
echo "  - Kibana (如已启动): http://localhost:5601"
echo ""
echo "常用命令："
echo "  查看日志: docker-compose -f $COMPOSE_FILE logs -f"
echo "  停止服务: ./scripts/stop.sh $ENV"
echo "  重启服务: ./scripts/restart.sh $ENV"
echo ""
