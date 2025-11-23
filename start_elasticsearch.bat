@echo off
echo 🚀 正在启动 Elasticsearch 和 Kibana...
echo.

echo 📋 检查 Docker Desktop 状态...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Desktop 未运行或未安装
    echo 请确保 Docker Desktop 已启动
    pause
    exit /b 1
)

echo ✅ Docker Desktop 运行正常
echo.

echo 🛑 停止现有的容器（如果存在）...
docker-compose -f docker-compose.elasticsearch.yml down

echo.
echo 📦 启动 Elasticsearch 和 Kibana...
docker-compose -f docker-compose.elasticsearch.yml up -d

echo.
echo ⏳ 等待服务启动（约60秒）...
timeout /t 10 /nobreak > nul

echo.
echo 🔍 检查服务状态...
docker-compose -f docker-compose.elasticsearch.yml ps

echo.
echo 🌐 测试 Elasticsearch 连接...
echo 等待 Elasticsearch 完全启动...
timeout /t 30 /nobreak > nul

:check_elasticsearch
echo 正在检查 Elasticsearch (http://localhost:9200)...
curl -f http://localhost:9200/_cluster/health >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Elasticsearch 启动成功！
    goto :check_kibana
) else (
    echo ⏳ 等待 Elasticsearch 启动...
    timeout /t 5 /nobreak > nul
    goto :check_elasticsearch
)

:check_kibana
echo.
echo 正在检查 Kibana (http://localhost:5601)...
curl -f http://localhost:5601/api/status >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Kibana 启动成功！
) else (
    echo ⏳ Kibana 可能还在启动中...
)

echo.
echo 🎉 Elasticsearch 集群启动完成！
echo.
echo 📊 服务信息:
echo   - Elasticsearch: http://localhost:9200
echo   - Kibana:        http://localhost:5601
echo.
echo 💡 使用以下命令管理服务:
echo   启动: docker-compose -f docker-compose.elasticsearch.yml up -d
echo   停止: docker-compose -f docker-compose.elasticsearch.yml down
echo   查看: docker-compose -f docker-compose.elasticsearch.yml ps
echo   日志: docker-compose -f docker-compose.elasticsearch.yml logs
echo.

pause