# 测试SSE端点是否真的返回数据
$sessionId = "test_session_" + (Get-Date).ToString("yyyyMMddHHmmss")

Write-Host "创建会话: $sessionId" -ForegroundColor Yellow

# 创建会话
$createResponse = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/diagnosis/sessions" -Method Post -ContentType "application/json" -Body (@{
    description = "测试SSE连接"
} | ConvertTo-Json)

Write-Host "会话创建成功: $($createResponse.session_id)" -ForegroundColor Green

# 测试SSE端点
Write-Host "`n测试SSE流式端点..." -ForegroundColor Yellow
$body = @{
    message = "测试消息"
    message_type = "user"
} | ConvertTo-Json

Write-Host "发送POST请求到: http://localhost:8000/api/v1/diagnosis/sessions/$($createResponse.session_id)/stream" -ForegroundColor Cyan
Write-Host "请求体: $body" -ForegroundColor Cyan

try {
    # 使用WebRequest而不是Invoke-RestMethod来获取流
    $request = [System.Net.WebRequest]::Create("http://localhost:8000/api/v1/diagnosis/sessions/$($createResponse.session_id)/stream")
    $request.Method = "POST"
    $request.ContentType = "application/json"
    $request.Accept = "text/event-stream"
    $request.Timeout = 30000  # 30秒超时
    
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($body)
    $request.ContentLength = $bytes.Length
    
    $requestStream = $request.GetRequestStream()
    $requestStream.Write($bytes, 0, $bytes.Length)
    $requestStream.Close()
    
    Write-Host "`n等待响应..." -ForegroundColor Yellow
    $response = $request.GetResponse()
    
    Write-Host "响应状态: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "Content-Type: $($response.ContentType)" -ForegroundColor Green
    
    Write-Host "`n接收到的数据流:" -ForegroundColor Yellow
    $stream = $response.GetResponseStream()
    $reader = New-Object System.IO.StreamReader($stream)
    
    $lineCount = 0
    $startTime = Get-Date
    while (-not $reader.EndOfStream) {
        $line = $reader.ReadLine()
        $lineCount++
        $elapsed = ((Get-Date) - $startTime).TotalSeconds
        Write-Host "[$elapsed`s] $line" -ForegroundColor Cyan
        
        # 读取前20行后停止
        if ($lineCount -gt 20) {
            Write-Host "`n已接收20行数据，测试成功！" -ForegroundColor Green
            break
        }
        
        # 10秒后停止
        if ($elapsed -gt 10) {
            Write-Host "`n10秒超时，停止接收" -ForegroundColor Yellow
            break
        }
    }
    
    $reader.Close()
    $stream.Close()
    $response.Close()
    
    if ($lineCount -eq 0) {
        Write-Host "`n❌ 错误：没有接收到任何数据！" -ForegroundColor Red
    } else {
        Write-Host "`n✅ 总共接收了 $lineCount 行数据" -ForegroundColor Green
    }
    
} catch {
    Write-Host "`n❌ 请求失败: $_" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}
