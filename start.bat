@echo off
chcp 65001 > nul

echo 🔧 运维智能诊断系统 - 快速启动
echo ==================================

REM 检查 Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker 未安装，请先安装 Docker Desktop
    echo 💡 下载地址: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM 检查 Docker Compose
docker compose version >nul 2>&1
if %errorlevel% neq 0 (
    docker-compose --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo ❌ Docker Compose 未安装
        pause
        exit /b 1
    )
)

REM 创建 .env 文件
if not exist .env (
    if exist .env.example (
        echo 📝 创建 .env 配置文件...
        copy .env.example .env >nul
        echo ✅ .env 文件创建完成
    )
)

REM 启动服务
echo 🚀 启动基础服务...
echo ⏳ 首次启动需要下载大模型（约5-10分钟），请耐心等待...

docker compose version >nul 2>&1
if %errorlevel% equ 0 (
    docker compose up -d
) else (
    docker-compose up -d
)

if %errorlevel% neq 0 (
    echo ❌ 服务启动失败
    pause
    exit /b 1
)

echo ✅ 基础服务启动完成

REM 等待服务就绪
echo ⏳ 等待服务就绪...
timeout /t 30 /nobreak >nul

echo 📊 检查服务状态...

REM 检查 Ollama
echo | set /p="检查 Ollama... "
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅
) else (
    echo ⏳ 正在启动
)

REM 检查 Elasticsearch
echo | set /p="检查 Elasticsearch... "
curl -s http://localhost:9200/_cluster/health >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅
) else (
    echo ⏳ 正在启动
)

echo.
echo 🎉 服务启动完成！
echo 📍 访问地址：
echo    - 健康检查: http://localhost:8000/health
echo    - API文档: http://localhost:8000/docs  
echo    - 前端页面: http://localhost:3000
echo    - Kibana: http://localhost:5601
echo.
echo 💡 如需启动统一后端服务，请运行：
echo    python enhanced_api_server_v2.py
echo.
echo 🛑 停止所有服务：
echo    docker-compose down
echo.
pause