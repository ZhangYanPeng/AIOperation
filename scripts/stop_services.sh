#!/bin/bash
# 系统停止脚本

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
REMOVE_VOLUMES="${2:-no}"

echo "🛑 运维智能诊断系统 - 停止服务"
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
        echo "用法: $0 [production|development|minimal] [remove-volumes]"
        exit 1
        ;;
esac

if [ ! -f "$COMPOSE_FILE" ]; then
    log_error "配置文件不存在: $COMPOSE_FILE"
    exit 1
fi

log_info "使用配置文件: $COMPOSE_FILE"

# 停止服务
if [ "$REMOVE_VOLUMES" = "remove-volumes" ]; then
    log_warn "停止服务并删除数据卷..."
    docker-compose -f "$COMPOSE_FILE" down -v
else
    log_info "停止服务 (保留数据)..."
    docker-compose -f "$COMPOSE_FILE" down
fi

log_success "✅ 服务已停止"
