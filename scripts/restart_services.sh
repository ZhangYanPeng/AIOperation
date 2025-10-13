#!/bin/bash
# 系统重启脚本

set -e

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ENV="${1:-production}"

echo "🔄 重启服务..."
echo ""

# 停止服务
"$SCRIPT_DIR/stop_services.sh" "$ENV"

# 等待2秒
sleep 2

# 启动服务
"$SCRIPT_DIR/start_services.sh" "$ENV"
