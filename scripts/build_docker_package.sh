#!/bin/bash
# Docker一键打包脚本
# 用于构建完整的Docker部署包

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 配置
VERSION="${VERSION:-1.0.0}"
PACKAGE_NAME="ai-operation-docker-package"
OUTPUT_DIR="${OUTPUT_DIR:-./dist}"
BUILD_ENV="${BUILD_ENV:-production}"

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

log_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🚀 Docker一键打包工具"
echo "版本: $VERSION"
echo "环境: $BUILD_ENV"
echo "项目目录: $PROJECT_ROOT"
echo "输出目录: $OUTPUT_DIR"
echo ""

# 1. 环境检查
log_step "1/10 环境检查"

# 检查Docker
if ! command -v docker &> /dev/null; then
    log_error "Docker未安装，请先安装Docker"
    exit 1
fi
log_info "Docker版本: $(docker --version)"

# 检查Docker Compose
if ! command -v docker-compose &> /dev/null; then
    log_error "Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi
log_info "Docker Compose版本: $(docker-compose --version)"

# 检查磁盘空间 (至少需要10GB)
AVAILABLE_SPACE=$(df -BG "$OUTPUT_DIR" 2>/dev/null | awk 'NR==2 {print $4}' | sed 's/G//')
if [ "$AVAILABLE_SPACE" -lt 10 ]; then
    log_warn "可用磁盘空间不足10GB，可能导致打包失败"
fi
log_info "可用磁盘空间: ${AVAILABLE_SPACE}GB"

log_success "环境检查完成"
echo ""

# 2. 创建打包目录结构
log_step "2/10 创建打包目录结构"

PACKAGE_DIR="$OUTPUT_DIR/$PACKAGE_NAME-$VERSION"
rm -rf "$PACKAGE_DIR"
mkdir -p "$PACKAGE_DIR"/{images,configs,scripts,docs,data}
mkdir -p "$PACKAGE_DIR/configs"/{env-templates,services}
mkdir -p "$PACKAGE_DIR/data"/{elasticsearch,knowledge}

log_success "目录结构创建完成"
echo ""

# 3. 生成配置文件
log_step "3/10 生成配置文件"

cd "$PROJECT_ROOT"

# 复制环境配置模板
cp .env.development "$PACKAGE_DIR/configs/env-templates/"
cp .env.testing "$PACKAGE_DIR/configs/env-templates/"
cp .env.production "$PACKAGE_DIR/configs/env-templates/"
cp config.yaml "$PACKAGE_DIR/configs/"

log_info "环境配置文件已复制"

# 生成docker-compose.yml (移除PostgreSQL)
cat > "$PACKAGE_DIR/configs/docker-compose.yml" <<'EOF'
version: '3.8'

services:
  # Redis 缓存和会话存储
  redis:
    image: redis:7-alpine
    container_name: ai_operation_redis
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Elasticsearch 搜索引擎和主存储
  elasticsearch:
    image: elasticsearch:7.17.22
    container_name: ai_operation_elasticsearch
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms1g -Xmx1g"
      - cluster.name=diagnosis-cluster
      - node.name=diagnosis-node
      - bootstrap.memory_lock=true
      - xpack.security.enabled=false
    ulimits:
      memlock:
        soft: -1
        hard: -1
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data
    ports:
      - "9200:9200"
      - "9300:9300"
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

  # Ollama 大模型服务
  ollama:
    image: ollama/ollama:latest
    container_name: ai_operation_ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:11434/api/tags"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Enhanced API Server V2 (主服务)
  enhanced_api_server:
    image: ai-operation/enhanced-api-server:${VERSION:-latest}
    container_name: ai_operation_enhanced_api_server
    env_file:
      - .env.production
    environment:
      - ELASTICSEARCH_URL=http://elasticsearch:9200
      - REDIS_URL=redis://redis:6379/0
      - OLLAMA_BASE_URL=http://ollama:11434
    ports:
      - "8000:8000"
    volumes:
      - ./uploads:/app/uploads
      - ./knowledge_base:/app/knowledge_base
      - ./logs:/app/logs
    depends_on:
      elasticsearch:
        condition: service_healthy
      redis:
        condition: service_healthy
      ollama:
        condition: service_started
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    container_name: ai_operation_nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
    depends_on:
      - enhanced_api_server
    restart: unless-stopped

volumes:
  redis_data:
    driver: local
  elasticsearch_data:
    driver: local
  ollama_data:
    driver: local

networks:
  default:
    name: ai-operation-network
EOF

log_success "Docker Compose配置生成完成"

# 生成Nginx配置
mkdir -p "$PACKAGE_DIR/configs/services"
cat > "$PACKAGE_DIR/configs/services/nginx.conf" <<'EOF'
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

    access_log /var/log/nginx/access.log main;

    sendfile on;
    tcp_nopush on;
    keepalive_timeout 65;
    gzip on;

    upstream api_backend {
        server enhanced_api_server:8000;
    }

    server {
        listen 80;
        server_name _;

        client_max_body_size 100M;

        location / {
            proxy_pass http://api_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # WebSocket支持
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }

        location /health {
            access_log off;
            proxy_pass http://api_backend/health;
        }
    }
}
EOF

log_success "配置文件生成完成"
echo ""

# 4. 构建应用镜像
log_step "4/10 构建应用镜像"

# 构建Enhanced API Server镜像
log_info "构建Enhanced API Server镜像..."

cat > "$PROJECT_ROOT/Dockerfile.enhanced_api_server" <<'EOF'
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
COPY elasticsearch_simple_client.py .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY enhanced_api_server_v2.py .
COPY config/ ./config/
COPY backend/ ./backend/

# 创建必要目录
RUN mkdir -p /app/uploads /app/knowledge_base /app/logs

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["python", "enhanced_api_server_v2.py"]
EOF

docker build -f "$PROJECT_ROOT/Dockerfile.enhanced_api_server" \
    -t "ai-operation/enhanced-api-server:$VERSION" \
    -t "ai-operation/enhanced-api-server:latest" \
    "$PROJECT_ROOT"

log_success "Enhanced API Server镜像构建完成"
echo ""

# 5. 导出镜像
log_step "5/10 导出Docker镜像"

log_info "导出应用镜像..."
docker save "ai-operation/enhanced-api-server:$VERSION" -o "$PACKAGE_DIR/images/enhanced-api-server.tar"

log_info "拉取并导出依赖镜像..."
DEPENDENCIES=(
    "redis:7-alpine"
    "elasticsearch:7.17.22"
    "ollama/ollama:latest"
    "nginx:alpine"
)

for image in "${DEPENDENCIES[@]}"; do
    log_info "拉取镜像: $image"
    docker pull "$image"
done

docker save "${DEPENDENCIES[@]}" -o "$PACKAGE_DIR/images/dependencies.tar"

log_success "镜像导出完成"
echo ""

# 6. 生成部署脚本
log_step "6/10 生成部署脚本"

cat > "$PACKAGE_DIR/scripts/deploy.sh" <<'DEPLOY_EOF'
#!/bin/bash
# 一键部署脚本

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="$(dirname "$SCRIPT_DIR")"

echo "🚀 运维智能诊断系统 - 一键部署"
echo ""

# 环境检查
log_info "检查部署环境..."
if ! command -v docker &> /dev/null; then
    log_error "Docker未安装"
    exit 1
fi
if ! command -v docker-compose &> /dev/null; then
    log_error "Docker Compose未安装"
    exit 1
fi

# 加载镜像
log_info "加载Docker镜像..."
docker load -i "$PACKAGE_DIR/images/enhanced-api-server.tar"
docker load -i "$PACKAGE_DIR/images/dependencies.tar"
log_success "镜像加载完成"

# 准备配置
log_info "准备配置文件..."
cd "$PACKAGE_DIR"
cp configs/docker-compose.yml .
cp configs/env-templates/.env.production .env.production

# 创建必要目录
mkdir -p uploads knowledge_base logs
mkdir -p nginx
cp configs/services/nginx.conf nginx/

# 启动服务
log_info "启动服务..."
docker-compose up -d

log_success "部署完成！"
echo ""
echo "服务访问地址："
echo "  - API服务: http://localhost:8000"
echo "  - Nginx代理: http://localhost:80"
echo "  - Elasticsearch: http://localhost:9200"
echo ""
echo "查看服务状态: docker-compose ps"
echo "查看日志: docker-compose logs -f"
DEPLOY_EOF

chmod +x "$PACKAGE_DIR/scripts/deploy.sh"

# 生成启动脚本
cat > "$PACKAGE_DIR/scripts/start.sh" <<'START_EOF'
#!/bin/bash
docker-compose up -d
echo "✅ 服务已启动"
docker-compose ps
START_EOF

chmod +x "$PACKAGE_DIR/scripts/start.sh"

# 生成停止脚本
cat > "$PACKAGE_DIR/scripts/stop.sh" <<'STOP_EOF'
#!/bin/bash
docker-compose down
echo "✅ 服务已停止"
STOP_EOF

chmod +x "$PACKAGE_DIR/scripts/stop.sh"

log_success "部署脚本生成完成"
echo ""

# 7. 准备初始化数据
log_step "7/10 准备初始化数据"

# 创建Elasticsearch索引初始化脚本
cat > "$PACKAGE_DIR/data/elasticsearch/init-indices.json" <<'EOF'
{
  "knowledge_documents": {
    "settings": {
      "number_of_shards": 1,
      "number_of_replicas": 0
    },
    "mappings": {
      "properties": {
        "doc_id": {"type": "keyword"},
        "title": {"type": "text"},
        "content": {"type": "text"},
        "metadata": {"type": "object"}
      }
    }
  }
}
EOF

log_success "初始化数据准备完成"
echo ""

# 8. 生成文档
log_step "8/10 生成部署文档"

cat > "$PACKAGE_DIR/docs/README.md" <<'README_EOF'
# 运维智能诊断系统 - Docker部署包

## 快速开始

### 1. 系统要求

- Docker 20.10+
- Docker Compose 1.29+
- 最低配置: 4GB内存, 2核CPU, 20GB磁盘空间
- 推荐配置: 8GB内存, 4核CPU, 50GB磁盘空间

### 2. 部署步骤

```bash
# 解压部署包
tar -xzf ai-operation-docker-package-*.tar.gz
cd ai-operation-docker-package-*

# 执行一键部署
./scripts/deploy.sh
```

### 3. 验证部署

访问 http://localhost:8000/health 检查服务状态

### 4. 常用命令

```bash
# 启动服务
./scripts/start.sh

# 停止服务
./scripts/stop.sh

# 查看日志
docker-compose logs -f

# 查看服务状态
docker-compose ps
```

## 配置说明

详见 `docs/CONFIGURATION.md`

## 故障排除

详见 `docs/TROUBLESHOOTING.md`
README_EOF

log_success "文档生成完成"
echo ""

# 9. 创建版本信息文件
log_step "9/10 创建版本信息"

cat > "$PACKAGE_DIR/VERSION" <<EOF
VERSION=$VERSION
BUILD_DATE=$(date -u +"%Y-%m-%d %H:%M:%S UTC")
BUILD_ENV=$BUILD_ENV
ELASTICSEARCH_VERSION=7.17.22
REDIS_VERSION=7-alpine
OLLAMA_VERSION=latest
NGINX_VERSION=alpine
EOF

log_success "版本信息创建完成"
echo ""

# 10. 打包
log_step "10/10 创建最终部署包"

cd "$OUTPUT_DIR"
tar -czf "${PACKAGE_NAME}-${VERSION}.tar.gz" "${PACKAGE_NAME}-${VERSION}"

PACKAGE_SIZE=$(du -h "${PACKAGE_NAME}-${VERSION}.tar.gz" | cut -f1)

log_success "打包完成！"
echo ""
echo "========================================="
echo "📦 部署包信息"
echo "========================================="
echo "文件名: ${PACKAGE_NAME}-${VERSION}.tar.gz"
echo "大小: $PACKAGE_SIZE"
echo "路径: $OUTPUT_DIR/${PACKAGE_NAME}-${VERSION}.tar.gz"
echo ""
echo "包含内容："
echo "  ✓ 应用镜像 (Enhanced API Server)"
echo "  ✓ 依赖镜像 (Elasticsearch, Redis, Ollama, Nginx)"
echo "  ✓ 配置文件 (多环境配置模板)"
echo "  ✓ 部署脚本 (一键部署/启动/停止)"
echo "  ✓ 部署文档"
echo "========================================="
echo ""
