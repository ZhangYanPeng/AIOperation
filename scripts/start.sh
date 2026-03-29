#!/bin/bash

# 运维智能诊断系统启动脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_info "检查系统依赖..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    
    log_info "依赖检查完成"
}

# 检查端口占用
check_ports() {
    log_info "检查端口占用..."
    
    ports=(5432 6379 8000 9092 8080 11434)
    for port in "${ports[@]}"; do
        if netstat -tlnp 2>/dev/null | grep ":$port " > /dev/null; then
            log_warn "端口 $port 已被占用"
        fi
    done
}

# 创建必要目录
create_directories() {
    log_info "创建必要目录..."
    
    mkdir -p logs
    mkdir -p uploads
    mkdir -p data/postgres
    mkdir -p data/redis
    mkdir -p data/chroma
    mkdir -p data/ollama
    
    log_info "目录创建完成"
}

# 配置环境变量
setup_environment() {
    log_info "配置环境变量..."
    
    if [ ! -f backend/.env ]; then
        cp backend/.env.example backend/.env
        log_info "已复制环境配置文件，请根据需要修改 backend/.env"
    else
        log_info "环境配置文件已存在"
    fi
}

# 启动开发环境
start_development() {
    log_info "启动开发环境..."
    
    # 启动基础服务
    docker-compose -f docker-compose.dev.yml up -d
    
    log_info "等待服务启动..."
    sleep 30
    
    # 检查服务状态
    check_services
    
    log_info "开发环境启动完成！"
    log_info "数据库: postgresql://postgres:password@localhost:5432/ai_operation"
    log_info "Redis: redis://localhost:6379/0"
    log_info "Chroma: http://localhost:8000"
    log_info "Ollama: http://localhost:11434"
    log_info ""
    log_info "请在另一个终端中运行以下命令启动后端服务："
    log_info "cd backend && pip install -r requirements.txt"
    log_info "uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
}

# 启动生产环境
start_production() {
    log_info "启动生产环境..."
    
    # 拉取最新镜像
    docker-compose pull
    
    # 启动所有服务
    docker-compose up -d
    
    log_info "等待服务启动..."
    sleep 60
    
    # 检查服务状态
    check_services
    
    log_info "生产环境启动完成！"
    log_info "后端服务: http://localhost:8080"
    log_info "前端服务: http://localhost:3000"
    log_info "API文档: http://localhost:8080/docs"
}

# 检查服务状态
check_services() {
    log_info "检查服务状态..."
    
    # 检查PostgreSQL
    if docker-compose exec -T postgres pg_isready -U postgres > /dev/null 2>&1; then
        log_info "PostgreSQL: ✓"
    else
        log_error "PostgreSQL: ✗"
    fi
    
    # 检查Redis
    if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
        log_info "Redis: ✓"
    else
        log_error "Redis: ✗"
    fi
    
    # 检查后端服务（如果在生产模式）
    if docker-compose ps | grep backend > /dev/null 2>&1; then
        if curl -f http://localhost:8080/health > /dev/null 2>&1; then
            log_info "Backend: ✓"
        else
            log_error "Backend: ✗"
        fi
    fi
}

# 停止服务
stop_services() {
    log_info "停止服务..."
    
    # 停止生产环境
    if [ -f docker-compose.yml ]; then
        docker-compose down
    fi
    
    # 停止开发环境
    if [ -f docker-compose.dev.yml ]; then
        docker-compose -f docker-compose.dev.yml down
    fi
    
    log_info "服务已停止"
}

# 重启服务
restart_services() {
    log_info "重启服务..."
    stop_services
    sleep 5
    
    if [ "$1" == "dev" ]; then
        start_development
    else
        start_production
    fi
}

# 查看日志
show_logs() {
    if [ -n "$1" ]; then
        docker-compose logs -f "$1"
    else
        docker-compose logs -f
    fi
}

# 清理数据
clean_data() {
    log_warn "这将删除所有数据，包括数据库、缓存等"
    read -p "确认要清理所有数据吗？(y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "清理数据..."
        stop_services
        docker volume prune -f
        docker system prune -f
        log_info "数据清理完成"
    else
        log_info "取消清理操作"
    fi
}

# 备份数据
backup_data() {
    log_info "备份数据..."
    
    backup_dir="backup/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"
    
    # 备份数据库
    if docker-compose ps | grep postgres > /dev/null; then
        log_info "备份数据库..."
        docker-compose exec -T postgres pg_dump -U postgres ai_operation > "$backup_dir/database.sql"
    fi
    
    # 备份配置文件
    cp backend/.env "$backup_dir/" 2>/dev/null || true
    cp docker-compose.yml "$backup_dir/" 2>/dev/null || true
    
    log_info "备份完成: $backup_dir"
}

# 显示帮助信息
show_help() {
    echo "运维智能诊断系统管理脚本"
    echo ""
    echo "用法: $0 [命令] [选项]"
    echo ""
    echo "命令:"
    echo "  check       检查系统依赖和环境"
    echo "  setup       初始化项目环境"
    echo "  dev         启动开发环境"
    echo "  start       启动生产环境"
    echo "  stop        停止所有服务"
    echo "  restart     重启服务 [dev|prod]"
    echo "  status      检查服务状态"
    echo "  logs        查看日志 [服务名]"
    echo "  backup      备份数据"
    echo "  clean       清理所有数据"
    echo "  help        显示帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 setup           # 初始化环境"
    echo "  $0 dev             # 启动开发环境"
    echo "  $0 start           # 启动生产环境"
    echo "  $0 logs backend    # 查看后端日志"
    echo "  $0 restart dev     # 重启开发环境"
}

# 主函数
main() {
    case "${1:-help}" in
        check)
            check_dependencies
            check_ports
            ;;
        setup)
            check_dependencies
            create_directories
            setup_environment
            log_info "环境初始化完成！"
            ;;
        dev)
            check_dependencies
            create_directories
            setup_environment
            start_development
            ;;
        start)
            check_dependencies
            create_directories
            setup_environment
            start_production
            ;;
        stop)
            stop_services
            ;;
        restart)
            restart_services "$2"
            ;;
        status)
            check_services
            ;;
        logs)
            show_logs "$2"
            ;;
        backup)
            backup_data
            ;;
        clean)
            clean_data
            ;;
        help|*)
            show_help
            ;;
    esac
}

# 执行主函数
main "$@"