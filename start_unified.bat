@echo off
REM 启动统一后端服务（8003端口）
REM 包含所有功能，无认证

echo ================================================================================
echo AI Operation 统一后端服务
echo ================================================================================
echo.
echo 特性:
echo   * 完整的诊断功能
echo   * 执行引擎
echo   * 知识库管理（含Ollama AI向量化）
echo   * 会话管理
echo   * WebSocket实时通信
echo   * 无认证模式（已移除认证）
echo.
echo 服务信息:
echo   端口: 8003
echo   文档: http://localhost:8003/docs
echo   健康检查: http://localhost:8003/health
echo.
echo ================================================================================
echo.

set DISABLE_AUTH=true
python start_unified_backend.py

pause
