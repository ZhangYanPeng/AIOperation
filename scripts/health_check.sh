#!/bin/bash
# 健康检查脚本

set -e

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[✓]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[!]${NC} $1"; }
log_error() { echo -e "${RED}[✗]${NC} $1"; }

echo "🏥 运维智能诊断系统 - 健康检查"
echo "检查时间: $(date)"
echo ""

EXIT_CODE=0

# 检查服务函数
check_service() {
    local service=$1
    local url=$2
    local name=$3
    
    if curl -s -f -m 5 "$url" > /dev/null 2>&1; then
        log_success "$name: 运行正常"
        return 0
    else
        log_error "$name: 服务异常"
        EXIT_CODE=1
        return 1
    fi
}

# 检查容器函数
check_container() {
    local container=$1
    local name=$2
    
    if docker ps --format '{{.Names}}' | grep -q "^${container}$"; then
        local status=$(docker inspect --format='{{.State.Status}}' "$container" 2>/dev/null)
        if [ "$status" = "running" ]; then
            log_success "$name容器: 运行中"
            return 0
        else
            log_error "$name容器: 状态异常 ($status)"
            EXIT_CODE=1
            return 1
        fi
    else
        log_warn "$name容器: 未运行"
        return 1
    fi
}

echo "=== 容器状态检查 ==="
check_container "ai_operation_redis" "Redis" || \
    check_container "ai_operation_redis_dev" "Redis (Dev)" || \
    check_container "ai_operation_redis_minimal" "Redis (Minimal)"

check_container "ai_operation_elasticsearch" "Elasticsearch" || \
    check_container "ai_operation_elasticsearch_dev" "Elasticsearch (Dev)" || \
    check_container "ai_operation_elasticsearch_minimal" "Elasticsearch (Minimal)"

check_container "ai_operation_ollama" "Ollama" || \
    check_container "ai_operation_ollama_dev" "Ollama (Dev)" || \
    check_container "ai_operation_ollama_minimal" "Ollama (Minimal)"

check_container "ai_operation_enhanced_api_server" "Enhanced API Server" || \
    check_container "ai_operation_api_minimal" "Enhanced API Server (Minimal)"

echo ""
echo "=== 服务健康检查 ==="

# Redis健康检查
if check_service "redis" "http://localhost:6379" "Redis连接"; then
    :
else
    # 尝试使用redis-cli
    for container in ai_operation_redis ai_operation_redis_dev ai_operation_redis_minimal; do
        if docker exec "$container" redis-cli ping 2>/dev/null | grep -q "PONG"; then
            log_success "Redis: PING成功"
            break
        fi
    done
fi

# Elasticsearch健康检查
if check_service "elasticsearch" "http://localhost:9200/_cluster/health" "Elasticsearch"; then
    # 获取集群状态
    CLUSTER_STATUS=$(curl -s http://localhost:9200/_cluster/health | grep -o '"status":"[^"]*' | cut -d'"' -f4)
    case "$CLUSTER_STATUS" in
        "green")
            log_success "Elasticsearch集群: 健康 (绿色)"
            ;;
        "yellow")
            log_warn "Elasticsearch集群: 警告 (黄色)"
            ;;
        "red")
            log_error "Elasticsearch集群: 错误 (红色)"
            EXIT_CODE=1
            ;;
    esac
fi

# Ollama健康检查
check_service "ollama" "http://localhost:11434/api/tags" "Ollama"

# API Server健康检查
if check_service "api_server" "http://localhost:8000/health" "API Server"; then
    # 尝试获取详细健康信息
    HEALTH_INFO=$(curl -s http://localhost:8000/health 2>/dev/null || echo "{}")
    echo "  详细信息: $HEALTH_INFO"
fi

echo ""
echo "=== 资源使用情况 ==="

# 内存使用
MEMORY_INFO=$(free -h | awk 'NR==2{printf "使用: %s / %s (%.2f%%)", $3, $2, $3*100/$2}')
echo "内存: $MEMORY_INFO"

# 磁盘使用
DISK_INFO=$(df -h / | awk 'NR==2{printf "使用: %s / %s (%s)", $3, $2, $5}')
echo "磁盘: $DISK_INFO"

# Docker容器资源
echo ""
echo "容器资源使用:"
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" 2>/dev/null | head -10

echo ""
echo "=== 端口监听情况 ==="
netstat -tlnp 2>/dev/null | grep -E '(6379|9200|11434|8000)' || \
    ss -tlnp 2>/dev/null | grep -E '(6379|9200|11434|8000)' || \
    log_warn "无法获取端口监听信息"

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    log_success "✅ 所有检查通过"
else
    log_error "❌ 存在异常，请检查日志"
fi

exit $EXIT_CODE
