"""
简化版启动脚本 - 最小依赖版本
只需要 Python 标准库即可运行
"""

import http.server
import socketserver
import json
import urllib.parse
from datetime import datetime

PORT = 8001

class DiagnosisHandler(http.server.SimpleHTTPRequestHandler):
    
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {
                "message": "欢迎使用运维智能诊断系统",
                "version": "1.0.0",
                "status": "运行中",
                "timestamp": datetime.now().isoformat(),
                "docs": "/docs",
                "health": "/health"
            }
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {
                "status": "healthy",
                "service": "diagnosis-system",
                "timestamp": datetime.now().isoformat(),
                "components": {
                    "application": {"status": "healthy"},
                    "note": "基础服务运行中，等待Docker服务就绪后可获得完整功能"
                }
            }
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            
        elif self.path == '/docs':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            html = """
<!DOCTYPE html>
<html>
<head>
    <title>运维智能诊断系统 - API文档</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .header { background: #4CAF50; color: white; padding: 20px; }
        .content { padding: 20px; }
        .endpoint { background: #f5f5f5; padding: 10px; margin: 10px 0; }
    </style>
</head>
<body>
    <div class="header">
        <h1>运维智能诊断系统 - API文档</h1>
        <p>基于 AgentScope 的智能运维诊断系统</p>
    </div>
    <div class="content">
        <h2>可用端点</h2>
        <div class="endpoint">
            <h3>GET /</h3>
            <p>系统信息</p>
        </div>
        <div class="endpoint">
            <h3>GET /health</h3>
            <p>健康检查</p>
        </div>
        <div class="endpoint">
            <h3>GET /docs</h3>
            <p>API文档</p>
        </div>
        <h2>状态</h2>
        <p>当前运行简化版本，Docker服务启动后将提供完整功能。</p>
        <h2>Docker服务状态检查</h2>
        <p>请运行以下命令检查Docker服务状态：</p>
        <code>docker compose -f docker-compose.minimal.yml ps</code>
    </div>
</body>
</html>
            """
            self.wfile.write(html.encode('utf-8'))
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {"error": "Not Found", "path": self.path}
            self.wfile.write(json.dumps(response).encode('utf-8'))

if __name__ == "__main__":
    with socketserver.TCPServer(("", PORT), DiagnosisHandler) as httpd:
        print(f"🚀 运维智能诊断系统简化版启动成功")
        print(f"📍 访问地址：")
        print(f"   - 主页: http://localhost:{PORT}")
        print(f"   - 健康检查: http://localhost:{PORT}/health")
        print(f"   - API文档: http://localhost:{PORT}/docs")
        print(f"\n💡 这是简化版本，Docker服务启动后将提供完整功能")
        print(f"🛑 按 Ctrl+C 停止服务")
        httpd.serve_forever()