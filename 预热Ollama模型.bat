@echo off
chcp 65001 > nul

echo ========================================
echo 🔥 预热 Ollama 模型 (qwen2:7b)
echo ========================================
echo.
echo 📌 说明：
echo    首次调用 Ollama 模型时需要加载模型到内存，
echo    这个过程可能需要 1-2 分钟。
echo    预热后模型会常驻内存，后续调用会非常快速。
echo.
echo 🚀 开始预热模型...
echo.

REM 发送一个简单的测试请求来触发模型加载
ollama run qwen2:7b "你好，请回复'模型已就绪'"

echo.
echo ✅ 模型预热完成！
echo.
echo 💡 提示：
echo    - 模型现在已常驻内存
echo    - 后续的诊断请求响应会快很多
echo    - 如果重启了 Docker，需要重新预热
echo.
pause
