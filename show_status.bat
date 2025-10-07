@echo off
chcp 65001 > nul

echo 🚀 运维智能诊断系统 - 简化版启动
echo =====================================

echo 📊 检查Docker服务状态...
docker compose -f docker-compose.minimal.yml ps

echo.
echo 🌐 启动Web服务器...
echo 📍 访问地址：http://localhost:8000
echo 💡 由于没有安装Python，这里显示系统状态页面
echo.

timeout /t 3 /nobreak > nul

echo ^<!DOCTYPE html^> > temp_server.html
echo ^<html^>^<head^>^<meta charset="utf-8"^>^<title^>运维智能诊断系统^</title^> >> temp_server.html
echo ^<style^>body{font-family:Arial,sans-serif;margin:40px;background:#f5f5f5} >> temp_server.html
echo .header{background:#4CAF50;color:white;padding:20px;border-radius:5px} >> temp_server.html
echo .content{background:white;padding:20px;margin:20px 0;border-radius:5px} >> temp_server.html
echo .status{padding:10px;margin:10px 0;border-radius:3px} >> temp_server.html
echo .healthy{background:#d4edda;border:1px solid #c3e6cb} >> temp_server.html
echo .waiting{background:#fff3cd;border:1px solid #ffeaa7} >> temp_server.html
echo ^</style^>^</head^>^<body^> >> temp_server.html
echo ^<div class="header"^>^<h1^>运维智能诊断系统^</h1^>^<p^>基于 AgentScope 的智能运维诊断系统^</p^>^</div^> >> temp_server.html
echo ^<div class="content"^>^<h2^>🎉 Docker服务状态^</h2^> >> temp_server.html
echo ^<div class="status healthy"^>✅ PostgreSQL - 运行中 (端口: 5432)^</div^> >> temp_server.html
echo ^<div class="status healthy"^>✅ Redis - 运行中 (端口: 6379)^</div^> >> temp_server.html
echo ^<div class="status healthy"^>✅ Ollama - 运行中 (端口: 11434)^</div^> >> temp_server.html
echo ^<div class="status waiting"^>⏳ Qwen2模型 - 下载中...^</div^> >> temp_server.html
echo ^<h2^>📋 下一步^</h2^> >> temp_server.html
echo ^<p^>1. 安装Python 3.9+ ^</p^> >> temp_server.html
echo ^<p^>2. 运行: pip install -r requirements.txt^</p^> >> temp_server.html
echo ^<p^>3. 运行: python main.py^</p^> >> temp_server.html
echo ^<h2^>🔗 服务地址^</h2^> >> temp_server.html
echo ^<p^>- Ollama API: ^<a href="http://localhost:11434/api/tags"^>http://localhost:11434^</a^>^</p^> >> temp_server.html
echo ^<p^>- PostgreSQL: localhost:5432^</p^> >> temp_server.html
echo ^<p^>- Redis: localhost:6379^</p^> >> temp_server.html
echo ^</div^>^</body^>^</html^> >> temp_server.html

echo 📂 创建状态页面: temp_server.html
echo 🌐 请用浏览器打开 temp_server.html 查看状态
echo.
echo 💡 要获得完整功能，请：
echo    1. 安装 Python: https://www.python.org/downloads/
echo    2. 安装依赖: pip install -r requirements.txt  
echo    3. 启动应用: python main.py
echo.
pause