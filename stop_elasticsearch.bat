@echo off
echo 🛑 正在停止 Elasticsearch 和 Kibana...
echo.

docker-compose -f docker-compose.elasticsearch.yml down

echo.
echo ✅ Elasticsearch 服务已停止
echo.

pause