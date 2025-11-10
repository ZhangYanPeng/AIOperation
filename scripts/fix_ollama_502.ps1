# Ollama 502 错误快速修复脚本
# 用于快速诊断和修复 Ollama 服务的 502 Bad Gateway 错误

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   Ollama 502 错误快速修复工具" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 函数：打印状态信息
function Print-Status {
    param(
        [string]$Message,
        [string]$Type = "info"
    )
    
    $symbols = @{
        "info" = "[INFO]"
        "success" = "[OK]"
        "error" = "[ERROR]"
        "warning" = "[WARN]"
        "working" = "[WORK]"
    }
    
    $colors = @{
        "info" = "White"
        "success" = "Green"
        "error" = "Red"
        "warning" = "Yellow"
        "working" = "Cyan"
    }
    
    $symbol = $symbols[$Type]
    $color = $colors[$Type]
    
    Write-Host "$symbol $Message" -ForegroundColor $color
}

# 1. 检查 Docker 是否运行
Print-Status "检查 Docker 服务状态..." "working"

try {
    $dockerVersion = docker --version 2>&1
    if ($LASTEXITCODE -eq 0) {
        Print-Status "Docker 已安装: $dockerVersion" "success"
    } else {
        Print-Status "Docker 未安装或未运行" "error"
        Print-Status "请先安装并启动 Docker Desktop" "info"
        exit 1
    }
} catch {
    Print-Status "无法访问 Docker 命令" "error"
    exit 1
}

# 2. 查找 Ollama 容器
Print-Status "查找 Ollama 容器..." "working"

try {
    $containers = docker ps -a --filter "name=ollama" --format "{{.Names}}" 2>&1
    
    if ($LASTEXITCODE -eq 0 -and $containers) {
        $containerName = $containers | Select-Object -First 1
        Print-Status "找到容器: $containerName" "success"
    } else {
        Print-Status "未找到 Ollama 容器" "error"
        Print-Status "请先启动 Docker Compose 服务: docker-compose up -d" "info"
        exit 1
    }
} catch {
    Print-Status "查找容器失败" "error"
    exit 1
}

# 3. 测试当前 API 状态
Print-Status "测试 Ollama API 状态..." "working"

try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -Method Get -TimeoutSec 5 -ErrorAction Stop
    
    if ($response.StatusCode -eq 200) {
        Print-Status "API 当前状态正常！" "success"
        
        $data = $response.Content | ConvertFrom-Json
        $modelCount = $data.models.Count
        Print-Status "已安装 $modelCount 个模型" "info"
        
        foreach ($model in $data.models) {
            $sizeGB = [math]::Round($model.size / 1GB, 2)
            Write-Host "  - $($model.name) ($sizeGB GB)" -ForegroundColor Gray
        }
        
        Write-Host ""
        Print-Status "Ollama 服务运行正常，无需修复！" "success"
        Print-Status "如果仍然遇到问题，可能是暂时性的，请稍后重试。" "info"
        exit 0
    }
} catch {
    Print-Status "API 当前无响应或异常" "warning"
    Print-Status "准备执行修复操作..." "info"
}

# 4. 重启 Ollama 容器
Write-Host ""
Print-Status "正在重启 Ollama 容器..." "working"

try {
    docker restart $containerName | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Print-Status "容器重启成功" "success"
    } else {
        Print-Status "容器重启失败" "error"
        exit 1
    }
} catch {
    Print-Status "重启容器时出错" "error"
    exit 1
}

# 5. 等待服务就绪
Print-Status "等待 Ollama 服务就绪..." "working"

$maxWait = 60
$elapsed = 0
$ready = $false

while ($elapsed -lt $maxWait) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -Method Get -TimeoutSec 2 -ErrorAction Stop
        
        if ($response.StatusCode -eq 200) {
            Print-Status "服务已就绪 (耗时 $elapsed 秒)" "success"
            $ready = $true
            break
        }
    } catch {
        # 继续等待
    }
    
    Start-Sleep -Seconds 2
    $elapsed += 2
    
    # 每 10 秒显示一次进度
    if ($elapsed % 10 -eq 0) {
        Write-Host "  等待中... ($elapsed/$maxWait 秒)" -ForegroundColor Gray
    }
}

if (-not $ready) {
    Print-Status "等待超时 ($maxWait 秒)" "warning"
    Print-Status "服务可能需要更多时间启动，请查看容器日志：" "info"
    Write-Host "  docker logs $containerName" -ForegroundColor Gray
    exit 1
}

# 6. 验证 API 功能
Write-Host ""
Print-Status "验证 API 功能..." "working"

try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -Method Get -TimeoutSec 5 -ErrorAction Stop
    
    if ($response.StatusCode -eq 200) {
        $data = $response.Content | ConvertFrom-Json
        $modelCount = $data.models.Count
        
        Print-Status "API 验证成功" "success"
        Print-Status "已安装 $modelCount 个模型：" "info"
        
        foreach ($model in $data.models) {
            $sizeGB = [math]::Round($model.size / 1GB, 2)
            Write-Host "  - $($model.name) ($sizeGB GB)" -ForegroundColor Green
        }
    } else {
        Print-Status "API 验证失败" "error"
        exit 1
    }
} catch {
    Print-Status "API 验证失败: $_" "error"
    exit 1
}

# 7. 测试模型生成（可选）
Write-Host ""
$testGeneration = Read-Host "是否测试模型生成功能？(y/n)"

if ($testGeneration -eq "y" -or $testGeneration -eq "Y") {
    Print-Status "测试模型生成..." "working"
    
    try {
        $payload = @{
            model = "qwen2:7b"
            prompt = "请回复：OK"
            stream = $false
        } | ConvertTo-Json
        
        $response = Invoke-RestMethod -Uri "http://localhost:11434/api/generate" -Method Post -Body $payload -ContentType "application/json" -TimeoutSec 30
        
        if ($response.response) {
            Print-Status "模型生成成功" "success"
            Write-Host "  生成内容: $($response.response.Substring(0, [Math]::Min(50, $response.response.Length)))..." -ForegroundColor Green
        } else {
            Print-Status "模型生成异常" "warning"
        }
    } catch {
        Print-Status "模型生成测试失败（可能是超时，这是正常的）" "warning"
        Print-Status "模型首次加载需要较长时间，请稍后重试" "info"
    }
}

# 8. 完成
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Print-Status "修复完成！" "success"
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

Print-Status "后续建议：" "info"
Write-Host "  1. 如果再次出现问题，重新运行此脚本" -ForegroundColor Gray
Write-Host "  2. 监控容器日志: docker logs -f $containerName" -ForegroundColor Gray
Write-Host "  3. 查看资源使用: docker stats $containerName" -ForegroundColor Gray
Write-Host "  4. 完整测试: python scripts\test_ollama_service.py" -ForegroundColor Gray
Write-Host ""

exit 0
