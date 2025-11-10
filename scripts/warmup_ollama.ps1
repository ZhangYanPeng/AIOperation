# Ollama 模型预热脚本
# 用于解决大模型首次加载超时问题

Write-Host "开始预热 Ollama 模型..." -ForegroundColor Green

# 检查容器状态
$containerName = "aioperation-ollama-1"
$containerStatus = docker ps --filter "name=$containerName" --format "table {{.Status}}"

if ($containerStatus -match "Up") {
    Write-Host "✓ Ollama 容器正在运行" -ForegroundColor Green
    
    # 预热 qwen2:7b 模型
    Write-Host "正在预热 qwen2:7b 模型，请等待..." -ForegroundColor Yellow
    
    # 使用简单的API调用预热模型
    $warmupPrompt = @{
        model = "qwen2:7b"
        prompt = "hello"
        stream = $false
    } | ConvertTo-Json
    
    try {
        # 发送预热请求
        $response = Invoke-RestMethod -Uri "http://localhost:11434/api/generate" -Method Post -Body $warmupPrompt -ContentType "application/json" -TimeoutSec 120
        Write-Host "✓ qwen2:7b 模型预热成功！" -ForegroundColor Green
        Write-Host "模型响应: $($response.response)" -ForegroundColor Cyan
    } catch {
        Write-Host "⚠ 预热请求失败: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "尝试通过容器内部预热..." -ForegroundColor Yellow
        
        # 备用方案：容器内预热
        docker exec $containerName sh -c "echo 'hello' | timeout 60 ollama run qwen2:7b"
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ 通过容器内部预热成功！" -ForegroundColor Green
        } else {
            Write-Host "❌ 模型预热失败" -ForegroundColor Red
        }
    }
    
    # 检查模型加载状态
    Write-Host "`n检查 Ollama 服务状态..." -ForegroundColor Yellow
    try {
        $healthCheck = Invoke-RestMethod -Uri "http://localhost:11434" -Method Get -TimeoutSec 10
        Write-Host "✓ Ollama 服务响应正常" -ForegroundColor Green
    } catch {
        Write-Host "⚠ Ollama 服务检查失败: $($_.Exception.Message)" -ForegroundColor Red
    }
    
} else {
    Write-Host "❌ Ollama 容器未运行，请先启动容器" -ForegroundColor Red
    Write-Host "执行: docker-compose -f docker-compose.minimal.yml up -d ollama" -ForegroundColor Yellow
}

Write-Host "`n预热完成！现在可以正常使用 Ollama 服务了。" -ForegroundColor Green