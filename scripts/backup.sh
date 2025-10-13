#!/bin/bash
# 数据备份脚本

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

# 备份目录
BACKUP_BASE_DIR="${BACKUP_DIR:-./backups}"
BACKUP_DIR="$BACKUP_BASE_DIR/backup-$(date +%Y%m%d-%H%M%S)"

echo "💾 运维智能诊断系统 - 数据备份"
echo "备份目录: $BACKUP_DIR"
echo ""

# 创建备份目录
mkdir -p "$BACKUP_DIR"/{elasticsearch,redis,files}

# 1. 备份Elasticsearch数据
log_info "备份Elasticsearch数据..."
SNAPSHOT_NAME="snapshot_$(date +%Y%m%d_%H%M%S)"

# 创建快照仓库 (如果不存在)
curl -X PUT "localhost:9200/_snapshot/backup_repo" \
    -H 'Content-Type: application/json' \
    -d '{
        "type": "fs",
        "settings": {
            "location": "/backups/elasticsearch"
        }
    }' 2>/dev/null || true

# 创建快照
curl -X PUT "localhost:9200/_snapshot/backup_repo/$SNAPSHOT_NAME?wait_for_completion=true" \
    2>/dev/null || log_warn "Elasticsearch快照创建失败或超时"

log_success "Elasticsearch快照创建: $SNAPSHOT_NAME"

# 2. 备份Redis数据
log_info "备份Redis数据..."
docker exec ai_operation_redis redis-cli BGSAVE 2>/dev/null || \
    docker exec ai_operation_redis_dev redis-cli BGSAVE 2>/dev/null || \
    docker exec ai_operation_redis_minimal redis-cli BGSAVE 2>/dev/null || \
    log_warn "Redis备份命令执行失败"

sleep 5

# 复制Redis dump文件
for container in ai_operation_redis ai_operation_redis_dev ai_operation_redis_minimal; do
    if docker ps --format '{{.Names}}' | grep -q "^${container}$"; then
        docker cp "$container:/data/dump.rdb" "$BACKUP_DIR/redis/dump.rdb" 2>/dev/null && \
            log_success "Redis数据备份完成: $container"
        break
    fi
done

# 3. 备份文件数据
log_info "备份文件数据..."
if [ -d "uploads" ]; then
    tar -czf "$BACKUP_DIR/files/uploads.tar.gz" uploads
    log_success "上传文件备份完成"
fi

if [ -d "knowledge_base" ]; then
    tar -czf "$BACKUP_DIR/files/knowledge_base.tar.gz" knowledge_base
    log_success "知识库文件备份完成"
fi

# 4. 备份配置文件
log_info "备份配置文件..."
tar -czf "$BACKUP_DIR/configs.tar.gz" \
    .env* config.yaml docker-compose*.yml 2>/dev/null || \
    log_warn "部分配置文件备份失败"

# 5. 创建备份清单
cat > "$BACKUP_DIR/MANIFEST.txt" <<EOF
备份时间: $(date)
备份版本: 1.0.0

备份内容:
- Elasticsearch快照: $SNAPSHOT_NAME
- Redis数据: dump.rdb
- 上传文件: uploads.tar.gz
- 知识库文件: knowledge_base.tar.gz
- 配置文件: configs.tar.gz

恢复说明:
1. Elasticsearch: 使用 restore_elasticsearch.sh
2. Redis: 复制dump.rdb到Redis数据目录后重启
3. 文件: 解压tar.gz文件到对应目录
EOF

# 计算备份大小
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)

echo ""
log_success "✅ 备份完成！"
echo ""
echo "备份信息："
echo "  位置: $BACKUP_DIR"
echo "  大小: $BACKUP_SIZE"
echo "  清单: $BACKUP_DIR/MANIFEST.txt"
echo ""
echo "恢复命令:"
echo "  ./scripts/restore.sh $BACKUP_DIR"
echo ""

# 清理旧备份 (保留最近7天)
log_info "清理旧备份..."
find "$BACKUP_BASE_DIR" -name "backup-*" -type d -mtime +7 -exec rm -rf {} + 2>/dev/null || true
log_success "旧备份清理完成"
