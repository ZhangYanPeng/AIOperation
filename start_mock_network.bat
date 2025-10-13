@echo off
REM ======================================
REM 启动模拟网管系统 (简化版)
REM 端口: 9000
REM ======================================

echo.
echo ========================================
echo    启动模拟网管API服务
echo ========================================
echo.
echo 服务信息:
echo   - 端口: 9000
echo   - 服务地址: http://localhost:9000
echo   - API文档: http://localhost:9000/docs
echo.
echo 提示: 按 Ctrl+C 停止服务
echo ========================================
echo.

cd /d "%~dp0mock_services"
python simplified_network_api.py

pause
