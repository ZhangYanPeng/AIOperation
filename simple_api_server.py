#!/usr/bin/env python3
"""
简化版后端 - 支持基本认证功能
"""

import http.server
import socketserver
import json
import urllib.parse
from datetime import datetime, timedelta
import hashlib
import uuid

PORT = 8001

# 简单的内存用户存储
users_db = {
    "admin": {
        "id": "1",
        "username": "admin", 
        "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
        "email": "admin@example.com",
        "full_name": "Administrator",
        "role": "admin",
        "is_active": True
    }
}

# 简单的token存储
tokens_db = {}

def generate_token():
    return str(uuid.uuid4())

def verify_password(plain_password, hashed_password):
    return hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password

class DiagnosisHandler(http.server.SimpleHTTPRequestHandler):
    
    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def do_GET(self):
        self.send_cors_headers()
        
        if self.path == '/':
            self.send_json_response({
                "message": "欢迎使用运维智能诊断系统",
                "version": "1.0.0",
                "status": "运行中",
                "timestamp": datetime.now().isoformat(),
                "docs": "/docs",
                "health": "/health"
            })
            
        elif self.path == '/health' or self.path == '/api/v1/health':
            self.send_json_response({
                "status": "healthy",
                "service": "diagnosis-system",
                "timestamp": datetime.now().isoformat(),
                "components": {
                    "application": {"status": "healthy"},
                    "auth": {"status": "ready"},
                    "note": "简化版后端运行中，支持基本认证功能"
                }
            })
            
        elif self.path == '/docs':
            self.send_docs_page()
            
        elif self.path == '/api/v1/auth/me':
            self.handle_get_current_user()
            
        elif self.path.startswith('/api/v1/diagnosis/sessions') and self.path.count('/') >= 4:
            # 处理单个会话的GET请求（如 /api/v1/diagnosis/sessions/session-001）
            self.handle_session_detail_get()
            
        elif self.path.startswith('/api/v1/diagnosis/sessions'):
            self.handle_diagnosis_sessions_get()
            
        else:
            self.send_json_response({"error": "Not Found", "path": self.path}, 404)

    def do_POST(self):
        self.send_cors_headers()
        
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8')) if post_data else {}
        except json.JSONDecodeError:
            self.send_json_response({"error": "Invalid JSON"}, 400)
            return
            
        if self.path == '/api/v1/auth/login':
            self.handle_login(data)
            
        elif self.path == '/api/v1/auth/register':
            self.handle_register(data)
            
        elif self.path.startswith('/api/v1/diagnosis/sessions') and '/stream' in self.path:
            self.handle_stream_chat(data)
            
        elif self.path.startswith('/api/v1/diagnosis/sessions'):
            self.handle_diagnosis_sessions_post(data)
            
        else:
            self.send_json_response({"error": "Not Found", "path": self.path}, 404)

    def send_cors_headers(self):
        """发送CORS头"""
        # CORS headers已在具体响应方法中处理
        pass

    def send_json_response(self, data, status_code=200):
        """发送JSON响应"""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
        response_json = json.dumps(data, ensure_ascii=False, indent=2)
        self.wfile.write(response_json.encode('utf-8'))

    def handle_login(self, data):
        """处理登录请求"""
        username = data.get('username', '')
        password = data.get('password', '')
        
        if not username or not password:
            self.send_json_response({
                "detail": "用户名和密码不能为空"
            }, 400)
            return
            
        user = users_db.get(username)
        if not user or not verify_password(password, user['password_hash']):
            self.send_json_response({
                "detail": "用户名或密码错误"
            }, 401)
            return
            
        # 生成token
        access_token = generate_token()
        refresh_token = generate_token()
        
        # 存储token
        tokens_db[access_token] = {
            "user_id": user['id'],
            "username": username,
            "expires_at": datetime.now() + timedelta(hours=24)
        }
        
        self.send_json_response({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": 86400,
            "user": {
                "id": user['id'],
                "username": user['username'],
                "email": user['email'],
                "full_name": user['full_name'],
                "role": user['role'],
                "is_active": user['is_active']
            }
        })

    def handle_register(self, data):
        """处理注册请求"""
        username = data.get('username', '')
        password = data.get('password', '')
        email = data.get('email', '')
        full_name = data.get('full_name', '')
        
        if not username or not password:
            self.send_json_response({
                "detail": "用户名和密码不能为空"
            }, 400)
            return
            
        if username in users_db:
            self.send_json_response({
                "detail": "用户名已存在"
            }, 400)
            return
            
        # 创建新用户
        user_id = str(len(users_db) + 1)
        users_db[username] = {
            "id": user_id,
            "username": username,
            "password_hash": hashlib.sha256(password.encode()).hexdigest(),
            "email": email,
            "full_name": full_name,
            "role": "user",
            "is_active": True
        }
        
        self.send_json_response({
            "message": "用户创建成功",
            "user": {
                "id": user_id,
                "username": username,
                "email": email,
                "full_name": full_name,
                "role": "user",
                "is_active": True
            }
        }, 201)

    def handle_get_current_user(self):
        """获取当前用户信息"""
        auth_header = self.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            self.send_json_response({"detail": "未提供有效的认证token"}, 401)
            return
            
        token = auth_header[7:]  # 移除 "Bearer " 前缀
        token_info = tokens_db.get(token)
        
        if not token_info or token_info['expires_at'] < datetime.now():
            self.send_json_response({"detail": "Token已过期或无效"}, 401)
            return
            
        username = token_info['username']
        user = users_db.get(username)
        
        if not user:
            self.send_json_response({"detail": "用户不存在"}, 404)
            return
            
        self.send_json_response({
            "id": user['id'],
            "username": user['username'],
            "email": user['email'],
            "full_name": user['full_name'],
            "role": user['role'],
            "is_active": user['is_active']
        })

    def handle_diagnosis_sessions_get(self):
        """处理获取诊断会话列表请求"""
        # 解析URL参数
        parsed_url = urllib.parse.urlparse(self.path)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        
        page = int(query_params.get('page', ['1'])[0])
        size = int(query_params.get('size', ['20'])[0])
        
        # 返回模拟的会话数据
        mock_sessions = [
            {
                "id": "session-001",
                "session_id": "session-001", 
                "problem_description": "网络连接问题诊断",
                "problem_summary": "网络连接问题诊断",
                "status": "completed",
                "created_at": "2025-10-08T14:00:00Z",
                "updated_at": "2025-10-08T14:30:00Z",
                "last_activity": "2025-10-08T14:30:00Z"
            },
            {
                "id": "session-002",
                "session_id": "session-002",
                "problem_description": "服务器性能优化",
                "problem_summary": "服务器性能优化", 
                "status": "active",
                "created_at": "2025-10-08T15:00:00Z",
                "updated_at": "2025-10-08T15:15:00Z",
                "last_activity": "2025-10-08T15:15:00Z"
            }
        ]
        
        # 分页处理
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_sessions = mock_sessions[start_idx:end_idx]
        
        self.send_json_response({
            "items": paginated_sessions,
            "total": len(mock_sessions),
            "page": page,
            "size": size,
            "pages": (len(mock_sessions) + size - 1) // size
        })

    def handle_diagnosis_sessions_post(self, data):
        """处理创建新诊断会话请求"""
        problem_description = data.get('problem_description', '')
        
        if not problem_description:
            self.send_json_response({
                "detail": "问题描述不能为空"
            }, 400)
            return
            
        # 创建新会话
        new_session_id = f"session-{len(users_db) + 1:03d}"
        new_session = {
            "id": new_session_id,
            "session_id": new_session_id,
            "problem_description": problem_description,
            "problem_summary": problem_description,
            "status": "active",
            "created_at": datetime.now().isoformat() + "Z",
            "updated_at": datetime.now().isoformat() + "Z",
            "last_activity": datetime.now().isoformat() + "Z",
            "initial_context": None,
            "initial_thoughts": None,
            "summary": None,
            "solution_steps": [],
            "next_steps": []
        }
        
        self.send_json_response(new_session, 201)

    def handle_stream_chat(self, data):
        """处理流式聊天请求"""
        message = data.get('message', '')
        message_type = data.get('message_type', 'user')
        
        if not message:
            self.send_json_response({
                "detail": "消息内容不能为空"
            }, 400)
            return
            
        # 发送SSE流式响应
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'keep-alive')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
        
        # 模拟流式响应
        import time
        
        # 发送思考状态
        thinking_event = {
            "type": "thinking",
            "message": "正在分析您的问题..."
        }
        self.wfile.write(f"data: {json.dumps(thinking_event, ensure_ascii=False)}\n\n".encode('utf-8'))
        self.wfile.flush()
        time.sleep(0.5)
        
        # 模拟智能回复
        response_text = f"根据您描述的问题「{message}」，我正在进行分析。\n\n这可能是一个常见的运维问题，建议您按照以下步骤进行排查：\n\n1. 检查系统负载和资源使用情况\n2. 查看相关的系统日志\n3. 验证网络连接和配置\n4. 检查应用程序的状态\n\n如果问题持续存在，请提供更详细的错误信息以便进一步分析。"
        
        # 逐字发送token，优化中文处理
        words = response_text.split()
        for i, word in enumerate(words):
            token_event = {
                "type": "token",
                "token": word + (" " if i < len(words) - 1 else "")
            }
            event_data = json.dumps(token_event, ensure_ascii=False)
            self.wfile.write(f"data: {event_data}\n\n".encode('utf-8'))
            self.wfile.flush()
            time.sleep(0.1)  # 适当加快速度
        
        # 发送完成事件
        complete_event = {
            "type": "complete",
            "message": "回复完成"
        }
        self.wfile.write(f"data: {json.dumps(complete_event, ensure_ascii=False)}\n\n".encode('utf-8'))
        self.wfile.write("data: [DONE]\n\n".encode('utf-8'))
        self.wfile.flush()

    def handle_session_detail_get(self):
        """处理获取单个会话详情请求"""
        # 从 URL 中提取会话 ID
        path_parts = self.path.split('/')
        if len(path_parts) >= 5:
            session_id = path_parts[4]  # /api/v1/diagnosis/sessions/{session_id}
        else:
            self.send_json_response({"error": "Invalid session ID"}, 400)
            return
            
        # 返回模拟的会话详情
        session_detail = {
            "session": {
                "id": session_id,
                "session_id": session_id,
                "problem_description": "网络连接问题诊断",
                "problem_summary": "网络连接问题诊断",
                "status": "active",
                "created_at": "2025-10-08T14:00:00Z",
                "updated_at": "2025-10-08T14:30:00Z",
                "last_activity": "2025-10-08T14:30:00Z",
                "initial_context": None,
                "initial_thoughts": None,
                "summary": None,
                "solution_steps": [],
                "next_steps": []
            },
            "messages": [
                {
                    "id": "msg-001",
                    "message_type": "user",
                    "content": "欢迎使用运维智能诊断系统！请描述您遇到的问题。",
                    "created_at": "2025-10-08T14:00:00Z",
                    "metadata": None
                }
            ]
        }
        
        self.send_json_response(session_detail)

    def send_docs_page(self):
        """发送API文档页面"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Access-Control-Allow-Origin', '*')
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
        .endpoint { background: #f5f5f5; padding: 10px; margin: 10px 0; border-left: 4px solid #4CAF50; }
        .method { color: #2196F3; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <h1>运维智能诊断系统 - API文档</h1>
        <p>简化版后端 - 支持基本认证功能</p>
    </div>
    <div class="content">
        <h2>认证端点</h2>
        <div class="endpoint">
            <h3><span class="method">POST</span> /api/v1/auth/login</h3>
            <p>用户登录</p>
            <p><strong>请求体:</strong> {"username": "admin", "password": "admin123"}</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">POST</span> /api/v1/auth/register</h3>
            <p>用户注册</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">GET</span> /api/v1/auth/me</h3>
            <p>获取当前用户信息</p>
        </div>
        
        <h2>诊断端点</h2>
        <div class="endpoint">
            <h3><span class="method">GET</span> /api/v1/diagnosis/sessions</h3>
            <p>获取诊断会话列表</p>
            <p><strong>参数:</strong> page=1&size=20</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">POST</span> /api/v1/diagnosis/sessions</h3>
            <p>创建新诊断会话</p>
            <p><strong>请求体:</strong> {"problem_description": "问题描述"}</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">GET</span> /api/v1/diagnosis/sessions/{session_id}</h3>
            <p>获取会话详情</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">POST</span> /api/v1/diagnosis/sessions/{session_id}/stream</h3>
            <p>流式聊天对话</p>
            <p><strong>请求体:</strong> {"message": "用户消息", "message_type": "user"}</p>
        </div>
        
        <h2>系统端点</h2>
        <div class="endpoint">
            <h3><span class="method">GET</span> /</h3>
            <p>系统信息</p>
        </div>
        <div class="endpoint">
            <h3><span class="method">GET</span> /health</h3>
            <p>健康检查</p>
        </div>
        
        <h2>测试账号</h2>
        <p><strong>管理员:</strong> admin / admin123</p>
        <p><strong>状态:</strong> 简化版后端运行中，支持基本认证功能</p>
    </div>
</body>
</html>
        """
        self.wfile.write(html.encode('utf-8'))

if __name__ == "__main__":
    with socketserver.TCPServer(("", PORT), DiagnosisHandler) as httpd:
        print(f"🚀 运维智能诊断系统简化版后端启动成功")
        print(f"📍 访问地址：")
        print(f"   - 主页: http://localhost:{PORT}")
        print(f"   - 健康检查: http://localhost:{PORT}/health")
        print(f"   - API文档: http://localhost:{PORT}/docs")
        print(f"   - 认证登录: http://localhost:{PORT}/api/v1/auth/login")
        print(f"\n🔐 测试账号: admin / admin123")
        print(f"💡 这是简化版本，支持基本认证功能")
        print(f"🛑 按 Ctrl+C 停止服务")
        httpd.serve_forever()