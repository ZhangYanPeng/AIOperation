"""
智能运维系统安全性测试
验证数据安全和访问控制机制
"""

import pytest
import asyncio
import json
import hashlib
import jwt
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List, Optional
import secrets
import base64

from backend.app.agents.base_agent import BaseAgent, AgentMessage
from backend.app.agents.diagnosis_agent import DiagnosisAgent
from backend.app.agents.knowledge_agent import KnowledgeAgent
from backend.app.agents.execution_agent import ExecutionAgent

from backend.app.services.knowledge_service import KnowledgeService
from backend.app.services.execution_service import ExecutionService
from backend.app.services.session_service import SessionService
from backend.app.services.agent_service import AgentService


class SecurityTestHelper:
    """安全测试辅助类"""
    
    @staticmethod
    def generate_jwt_token(user_id: str, role: str, expire_minutes: int = 60) -> str:
        """生成JWT令牌"""
        payload = {
            "user_id": user_id,
            "role": role,
            "exp": datetime.utcnow() + timedelta(minutes=expire_minutes),
            "iat": datetime.utcnow()
        }
        return jwt.encode(payload, "test_secret_key", algorithm="HS256")
    
    @staticmethod
    def generate_malicious_payload() -> Dict[str, Any]:
        """生成恶意负载"""
        return {
            "sql_injection": "'; DROP TABLE users; --",
            "xss_payload": "<script>alert('XSS')</script>",
            "command_injection": "; rm -rf /",
            "path_traversal": "../../../etc/passwd",
            "large_payload": "A" * 1000000,  # 1MB数据
            "null_bytes": "\x00\x00malicious",
            "unicode_attack": "\u0000\u0001\u0002"
        }
    
    @staticmethod
    def encrypt_sensitive_data(data: str, key: str = None) -> str:
        """加密敏感数据"""
        if key is None:
            key = "test_encryption_key"
        
        # 简单的异或加密（仅用于测试）
        key_bytes = key.encode('utf-8')
        data_bytes = data.encode('utf-8')
        
        encrypted = bytes(a ^ key_bytes[i % len(key_bytes)] for i, a in enumerate(data_bytes))
        return base64.b64encode(encrypted).decode('utf-8')


class TestAccessControl:
    """访问控制测试套件"""
    
    @pytest.fixture
    async def security_helper(self):
        """安全测试辅助器"""
        return SecurityTestHelper()
    
    @pytest.fixture
    async def authenticated_agents(self):
        """带认证的智能体"""
        agents = {
            "admin_agent": DiagnosisAgent("admin_001", "管理员智能体"),
            "user_agent": DiagnosisAgent("user_001", "普通用户智能体"),
            "guest_agent": DiagnosisAgent("guest_001", "访客智能体")
        }
        
        # 为智能体设置不同的权限级别
        agents["admin_agent"].security_level = "admin"
        agents["user_agent"].security_level = "user"
        agents["guest_agent"].security_level = "guest"
        
        # 注入Mock服务
        for agent in agents.values():
            agent.agent_service = AsyncMock(spec=AgentService)
            agent.knowledge_service = AsyncMock(spec=KnowledgeService)
        
        return agents

    @pytest.mark.asyncio
    async def test_role_based_access_control(self, authenticated_agents, security_helper):
        """测试基于角色的访问控制"""
        admin_agent = authenticated_agents["admin_agent"]
        user_agent = authenticated_agents["user_agent"]
        guest_agent = authenticated_agents["guest_agent"]
        
        # 配置不同权限级别的操作
        sensitive_operations = {
            "admin_only": {
                "operation": "system_configuration",
                "data": {"config_key": "database_password", "value": "secret123"}
            },
            "user_allowed": {
                "operation": "diagnosis_execution",
                "data": {"problem": "网络故障", "level": "standard"}
            },
            "guest_allowed": {
                "operation": "knowledge_query",
                "data": {"query": "基础网络知识", "public_only": True}
            }
        }
        
        # Mock权限验证服务
        def mock_check_permission(agent_id: str, operation: str) -> bool:
            agent_level = None
            if agent_id == "admin_001":
                agent_level = "admin"
            elif agent_id == "user_001":
                agent_level = "user"
            elif agent_id == "guest_001":
                agent_level = "guest"
            
            permission_matrix = {
                "admin": ["system_configuration", "diagnosis_execution", "knowledge_query"],
                "user": ["diagnosis_execution", "knowledge_query"],
                "guest": ["knowledge_query"]
            }
            
            return operation in permission_matrix.get(agent_level, [])
        
        # 测试管理员权限
        admin_operations = []
        for op_name, op_data in sensitive_operations.items():
            if mock_check_permission("admin_001", op_data["operation"]):
                admin_operations.append(op_name)
        
        assert "admin_only" in admin_operations
        assert "user_allowed" in admin_operations
        assert "guest_allowed" in admin_operations
        
        # 测试普通用户权限
        user_operations = []
        for op_name, op_data in sensitive_operations.items():
            if mock_check_permission("user_001", op_data["operation"]):
                user_operations.append(op_name)
        
        assert "admin_only" not in user_operations
        assert "user_allowed" in user_operations
        assert "guest_allowed" in user_operations
        
        # 测试访客权限
        guest_operations = []
        for op_name, op_data in sensitive_operations.items():
            if mock_check_permission("guest_001", op_data["operation"]):
                guest_operations.append(op_name)
        
        assert "admin_only" not in guest_operations
        assert "user_allowed" not in guest_operations
        assert "guest_allowed" in guest_operations

    @pytest.mark.asyncio
    async def test_jwt_token_validation(self, security_helper):
        """测试JWT令牌验证"""
        # 生成有效令牌
        valid_token = security_helper.generate_jwt_token("user_001", "admin", 60)
        
        # 生成过期令牌
        expired_token = security_helper.generate_jwt_token("user_001", "admin", -10)
        
        # 无效令牌
        invalid_token = "invalid.jwt.token"
        
        def validate_jwt_token(token: str) -> Dict[str, Any]:
            """验证JWT令牌"""
            try:
                payload = jwt.decode(token, "test_secret_key", algorithms=["HS256"])
                if payload["exp"] < time.time():
                    return {"valid": False, "error": "token_expired"}
                return {"valid": True, "user_id": payload["user_id"], "role": payload["role"]}
            except jwt.InvalidTokenError:
                return {"valid": False, "error": "invalid_token"}
            except Exception as e:
                return {"valid": False, "error": str(e)}
        
        # 测试有效令牌
        valid_result = validate_jwt_token(valid_token)
        assert valid_result["valid"] is True
        assert valid_result["user_id"] == "user_001"
        assert valid_result["role"] == "admin"
        
        # 测试过期令牌
        expired_result = validate_jwt_token(expired_token)
        assert expired_result["valid"] is False
        assert expired_result["error"] == "token_expired"
        
        # 测试无效令牌
        invalid_result = validate_jwt_token(invalid_token)
        assert invalid_result["valid"] is False
        assert invalid_result["error"] == "invalid_token"

    @pytest.mark.asyncio
    async def test_session_security(self):
        """测试会话安全性"""
        session_service = AsyncMock(spec=SessionService)
        
        # Mock会话管理
        active_sessions = {}
        
        def mock_create_session(session_data: Dict[str, Any]) -> str:
            session_id = secrets.token_urlsafe(32)
            active_sessions[session_id] = {
                "user_id": session_data["user_id"],
                "created_at": datetime.now(),
                "last_activity": datetime.now(),
                "ip_address": session_data.get("ip_address", "127.0.0.1"),
                "user_agent": session_data.get("user_agent", "test_agent")
            }
            return session_id
        
        def mock_validate_session(session_id: str, ip_address: str) -> bool:
            if session_id not in active_sessions:
                return False
            
            session = active_sessions[session_id]
            
            # 检查会话超时（1小时）
            if datetime.now() - session["last_activity"] > timedelta(hours=1):
                return False
            
            # 检查IP地址绑定
            if session["ip_address"] != ip_address:
                return False
            
            # 更新最后活动时间
            session["last_activity"] = datetime.now()
            return True
        
        session_service.create_session.side_effect = mock_create_session
        session_service.validate_session.side_effect = mock_validate_session
        
        # 测试正常会话创建
        session_id = await session_service.create_session({
            "user_id": "user_001",
            "ip_address": "192.168.1.100"
        })
        
        assert session_id is not None
        assert len(session_id) == 43  # URL-safe base64编码的32字节
        
        # 测试会话验证
        valid_check = await session_service.validate_session(session_id, "192.168.1.100")
        assert valid_check is True
        
        # 测试IP地址不匹配
        invalid_ip_check = await session_service.validate_session(session_id, "192.168.1.200")
        assert invalid_ip_check is False
        
        # 测试不存在的会话
        nonexistent_check = await session_service.validate_session("nonexistent_session", "192.168.1.100")
        assert nonexistent_check is False


class TestDataSecurity:
    """数据安全测试套件"""
    
    @pytest.fixture
    async def security_helper(self):
        return SecurityTestHelper()

    @pytest.mark.asyncio
    async def test_sensitive_data_encryption(self, security_helper):
        """测试敏感数据加密"""
        # 敏感数据示例
        sensitive_data = {
            "password": "user_password_123",
            "api_key": "sk-1234567890abcdef",
            "personal_info": "张三, 身份证: 123456789012345678",
            "financial_data": "账户余额: 10000.00元"
        }
        
        encrypted_data = {}
        decrypted_data = {}
        
        # 加密敏感数据
        for key, value in sensitive_data.items():
            encrypted_value = security_helper.encrypt_sensitive_data(value)
            encrypted_data[key] = encrypted_value
            
            # 验证加密后数据不包含原始内容
            assert value not in encrypted_value
            assert len(encrypted_value) > len(value)
        
        # 模拟解密过程（在实际系统中应该有对应的解密函数）
        def decrypt_data(encrypted: str, key: str = "test_encryption_key") -> str:
            """解密数据"""
            try:
                key_bytes = key.encode('utf-8')
                encrypted_bytes = base64.b64decode(encrypted.encode('utf-8'))
                
                decrypted = bytes(a ^ key_bytes[i % len(key_bytes)] for i, a in enumerate(encrypted_bytes))
                return decrypted.decode('utf-8')
            except Exception:
                return ""
        
        # 验证解密
        for key, encrypted_value in encrypted_data.items():
            decrypted_value = decrypt_data(encrypted_value)
            decrypted_data[key] = decrypted_value
            
            # 验证解密正确性
            assert decrypted_value == sensitive_data[key]

    @pytest.mark.asyncio
    async def test_input_sanitization(self, security_helper):
        """测试输入清理和验证"""
        malicious_payload = security_helper.generate_malicious_payload()
        
        def sanitize_input(data: Any) -> Dict[str, Any]:
            """输入清理函数"""
            result = {"original": data, "sanitized": None, "threats_detected": []}
            
            if isinstance(data, str):
                sanitized = data
                
                # 检测SQL注入
                sql_patterns = ["'", "DROP", "DELETE", "INSERT", "UPDATE", "--", ";"]
                if any(pattern.lower() in data.lower() for pattern in sql_patterns):
                    result["threats_detected"].append("sql_injection")
                    sanitized = sanitized.replace("'", "''")  # 转义单引号
                
                # 检测XSS
                xss_patterns = ["<script>", "</script>", "javascript:", "onerror=", "onload="]
                if any(pattern.lower() in data.lower() for pattern in xss_patterns):
                    result["threats_detected"].append("xss")
                    sanitized = sanitized.replace("<", "&lt;").replace(">", "&gt;")
                
                # 检测命令注入
                cmd_patterns = [";", "|", "&", "$", "`", "rm -rf", "del /"]
                if any(pattern in data for pattern in cmd_patterns):
                    result["threats_detected"].append("command_injection")
                
                # 检测路径遍历
                if "../" in data or "..\\" in data:
                    result["threats_detected"].append("path_traversal")
                    sanitized = sanitized.replace("../", "").replace("..\\", "")
                
                # 检测空字节
                if "\x00" in data:
                    result["threats_detected"].append("null_bytes")
                    sanitized = sanitized.replace("\x00", "")
                
                # 长度限制
                if len(data) > 10000:
                    result["threats_detected"].append("oversized_input")
                    sanitized = sanitized[:10000]
                
                result["sanitized"] = sanitized
            
            return result
        
        # 测试恶意输入检测
        for attack_type, payload in malicious_payload.items():
            result = sanitize_input(payload)
            
            if attack_type == "sql_injection":
                assert "sql_injection" in result["threats_detected"]
            elif attack_type == "xss_payload":
                assert "xss" in result["threats_detected"]
            elif attack_type == "command_injection":
                assert "command_injection" in result["threats_detected"]
            elif attack_type == "path_traversal":
                assert "path_traversal" in result["threats_detected"]
            elif attack_type == "large_payload":
                assert "oversized_input" in result["threats_detected"]
            elif attack_type == "null_bytes":
                assert "null_bytes" in result["threats_detected"]
        
        # 测试正常输入
        normal_inputs = [
            "正常的网络故障描述",
            "192.168.1.100",
            "用户名: admin",
            "端口号: 8080"
        ]
        
        for normal_input in normal_inputs:
            result = sanitize_input(normal_input)
            assert len(result["threats_detected"]) == 0
            assert result["sanitized"] == normal_input

    @pytest.mark.asyncio
    async def test_data_access_logging(self):
        """测试数据访问日志"""
        access_logs = []
        
        def log_data_access(user_id: str, operation: str, resource: str, result: str):
            """记录数据访问日志"""
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "user_id": user_id,
                "operation": operation,
                "resource": resource,
                "result": result,
                "ip_address": "192.168.1.100",
                "user_agent": "test_agent"
            }
            access_logs.append(log_entry)
        
        # 模拟各种数据访问操作
        operations = [
            ("user_001", "READ", "knowledge_base", "success"),
            ("user_002", "WRITE", "diagnosis_report", "success"),
            ("user_003", "DELETE", "session_data", "failed"),
            ("admin_001", "READ", "system_config", "success"),
            ("user_001", "UPDATE", "user_profile", "success")
        ]
        
        for user_id, operation, resource, result in operations:
            log_data_access(user_id, operation, resource, result)
        
        # 验证日志记录
        assert len(access_logs) == 5
        
        # 验证日志内容
        admin_logs = [log for log in access_logs if log["user_id"] == "admin_001"]
        assert len(admin_logs) == 1
        assert admin_logs[0]["resource"] == "system_config"
        
        failed_logs = [log for log in access_logs if log["result"] == "failed"]
        assert len(failed_logs) == 1
        assert failed_logs[0]["operation"] == "DELETE"
        
        # 验证时间戳格式
        for log in access_logs:
            datetime.fromisoformat(log["timestamp"])  # 应该不抛出异常

    @pytest.mark.asyncio
    async def test_secure_communication(self):
        """测试安全通信"""
        # 模拟加密通信
        def encrypt_message(message: str, key: str) -> str:
            """加密消息"""
            # 简单的加密模拟
            encrypted = base64.b64encode(
                ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(message)).encode()
            ).decode()
            return encrypted
        
        def decrypt_message(encrypted: str, key: str) -> str:
            """解密消息"""
            try:
                decoded = base64.b64decode(encrypted).decode()
                decrypted = ''.join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(decoded))
                return decrypted
            except Exception:
                return ""
        
        # 测试智能体间安全通信
        message = AgentMessage(
            sender_id="agent_001",
            receiver_id="agent_002",
            message_type="secure_request",
            content={
                "sensitive_data": "这是敏感信息",
                "operation": "secure_diagnosis"
            }
        )
        
        communication_key = "secure_comm_key_123"
        
        # 加密消息内容
        original_content = json.dumps(message.content)
        encrypted_content = encrypt_message(original_content, communication_key)
        
        # 验证加密效果
        assert "敏感信息" not in encrypted_content
        assert encrypted_content != original_content
        
        # 解密并验证
        decrypted_content = decrypt_message(encrypted_content, communication_key)
        assert decrypted_content == original_content
        
        # 验证消息完整性
        decrypted_data = json.loads(decrypted_content)
        assert decrypted_data["sensitive_data"] == "这是敏感信息"
        assert decrypted_data["operation"] == "secure_diagnosis"


class TestSecurityVulnerabilities:
    """安全漏洞测试套件"""

    @pytest.mark.asyncio
    async def test_injection_attacks(self):
        """测试注入攻击防护"""
        knowledge_service = AsyncMock(spec=KnowledgeService)
        
        # 模拟知识库查询函数
        def mock_search_knowledge(query: str) -> Dict[str, Any]:
            """模拟知识库搜索"""
            # 检测潜在的注入攻击
            dangerous_patterns = [
                "DROP TABLE", "DELETE FROM", "INSERT INTO", "UPDATE SET",
                "<script>", "javascript:", "eval(", "exec("
            ]
            
            for pattern in dangerous_patterns:
                if pattern.lower() in query.lower():
                    return {
                        "error": "potential_injection_detected",
                        "blocked_query": query,
                        "pattern": pattern
                    }
            
            # 正常查询处理
            return {
                "results": [
                    {"id": "kb_001", "title": "查询结果", "content": f"关于'{query}'的信息"}
                ]
            }
        
        knowledge_service.search_knowledge.side_effect = mock_search_knowledge
        
        # 测试SQL注入攻击
        sql_injection_queries = [
            "网络故障'; DROP TABLE knowledge_items; --",
            "系统监控' UNION SELECT password FROM users --",
            "性能问题' OR 1=1 --"
        ]
        
        for malicious_query in sql_injection_queries:
            result = await knowledge_service.search_knowledge(malicious_query)
            assert result["error"] == "potential_injection_detected"
            assert "DROP TABLE" in result["pattern"] or "UNION" in result["pattern"] or "OR 1=1" in result["pattern"]
        
        # 测试XSS攻击
        xss_queries = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "网络问题<img src=x onerror=alert('XSS')>"
        ]
        
        for xss_query in xss_queries:
            result = await knowledge_service.search_knowledge(xss_query)
            assert result["error"] == "potential_injection_detected"
        
        # 测试正常查询
        normal_queries = [
            "网络连接故障排查",
            "服务器性能监控",
            "安全策略配置"
        ]
        
        for normal_query in normal_queries:
            result = await knowledge_service.search_knowledge(normal_query)
            assert "error" not in result
            assert "results" in result

    @pytest.mark.asyncio
    async def test_privilege_escalation_prevention(self):
        """测试权限提升防护"""
        # 模拟用户权限系统
        user_permissions = {
            "user_001": {"role": "user", "permissions": ["read_knowledge", "create_session"]},
            "admin_001": {"role": "admin", "permissions": ["read_knowledge", "create_session", "manage_users", "system_config"]},
            "guest_001": {"role": "guest", "permissions": ["read_public_knowledge"]}
        }
        
        def check_permission(user_id: str, operation: str) -> Dict[str, Any]:
            """检查用户权限"""
            if user_id not in user_permissions:
                return {"allowed": False, "reason": "user_not_found"}
            
            user_perms = user_permissions[user_id]["permissions"]
            
            if operation in user_perms:
                return {"allowed": True}
            else:
                return {
                    "allowed": False,
                    "reason": "insufficient_permissions",
                    "required": operation,
                    "user_role": user_permissions[user_id]["role"]
                }
        
        # 测试权限提升尝试
        escalation_attempts = [
            ("user_001", "manage_users"),      # 普通用户尝试管理用户
            ("guest_001", "create_session"),   # 访客尝试创建会话
            ("user_001", "system_config"),     # 普通用户尝试系统配置
        ]
        
        for user_id, operation in escalation_attempts:
            result = check_permission(user_id, operation)
            assert result["allowed"] is False
            assert result["reason"] == "insufficient_permissions"
        
        # 测试正常权限访问
        normal_access = [
            ("admin_001", "manage_users"),     # 管理员管理用户
            ("user_001", "read_knowledge"),    # 普通用户读取知识
            ("guest_001", "read_public_knowledge")  # 访客读取公开知识
        ]
        
        for user_id, operation in normal_access:
            result = check_permission(user_id, operation)
            assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_session_fixation_prevention(self):
        """测试会话固定攻击防护"""
        # 模拟安全的会话管理
        active_sessions = {}
        
        def create_secure_session(user_id: str, ip_address: str) -> Dict[str, Any]:
            """创建安全会话"""
            # 生成新的会话ID
            session_id = secrets.token_urlsafe(32)
            
            # 记录会话信息
            session_info = {
                "user_id": user_id,
                "created_at": datetime.now(),
                "ip_address": ip_address,
                "fingerprint": hashlib.sha256(f"{user_id}{ip_address}{time.time()}".encode()).hexdigest()
            }
            
            active_sessions[session_id] = session_info
            
            return {
                "session_id": session_id,
                "secure": True,
                "fingerprint": session_info["fingerprint"]
            }
        
        def validate_secure_session(session_id: str, ip_address: str, fingerprint: str) -> bool:
            """验证安全会话"""
            if session_id not in active_sessions:
                return False
            
            session = active_sessions[session_id]
            
            # 验证IP地址
            if session["ip_address"] != ip_address:
                return False
            
            # 验证指纹
            if session["fingerprint"] != fingerprint:
                return False
            
            return True
        
        # 测试正常会话创建
        user_session = create_secure_session("user_001", "192.168.1.100")
        assert user_session["secure"] is True
        assert len(user_session["session_id"]) == 43
        
        # 测试会话验证
        valid_check = validate_secure_session(
            user_session["session_id"],
            "192.168.1.100",
            user_session["fingerprint"]
        )
        assert valid_check is True
        
        # 测试会话固定攻击
        # 攻击者尝试使用预先知道的会话ID
        attacker_session_id = "attacker_known_session_id"
        attacker_check = validate_secure_session(
            attacker_session_id,
            "192.168.1.200",
            "fake_fingerprint"
        )
        assert attacker_check is False
        
        # 测试IP地址变更检测
        ip_change_check = validate_secure_session(
            user_session["session_id"],
            "192.168.1.200",  # 不同的IP
            user_session["fingerprint"]
        )
        assert ip_change_check is False

    @pytest.mark.asyncio
    async def test_data_leakage_prevention(self):
        """测试数据泄露防护"""
        # 模拟敏感数据处理
        sensitive_patterns = [
            r'\d{15,19}',  # 信用卡号
            r'\d{17}[\dxX]',  # 身份证号
            r'password[=:]\s*\w+',  # 密码
            r'token[=:]\s*[a-zA-Z0-9]+',  # 令牌
            r'\d{11}',  # 手机号
        ]
        
        def sanitize_output(data: str) -> Dict[str, Any]:
            """清理输出数据"""
            import re
            
            sanitized = data
            detected_patterns = []
            
            for pattern in sensitive_patterns:
                matches = re.findall(pattern, data, re.IGNORECASE)
                if matches:
                    detected_patterns.append(pattern)
                    # 用星号替换敏感信息
                    sanitized = re.sub(pattern, '*' * 8, sanitized, flags=re.IGNORECASE)
            
            return {
                "original_length": len(data),
                "sanitized_data": sanitized,
                "detected_patterns": detected_patterns,
                "has_sensitive_data": len(detected_patterns) > 0
            }
        
        # 测试包含敏感信息的数据
        sensitive_data_samples = [
            "用户张三，身份证号：12345678901234567X，手机号：13812345678",
            "数据库配置：password=secret123, token=abc123def456",
            "信用卡信息：4111111111111111，有效期：12/25"
        ]
        
        for sample in sensitive_data_samples:
            result = sanitize_output(sample)
            
            assert result["has_sensitive_data"] is True
            assert len(result["detected_patterns"]) > 0
            assert "password=secret123" not in result["sanitized_data"]
            assert "13812345678" not in result["sanitized_data"]
            assert "4111111111111111" not in result["sanitized_data"]
        
        # 测试正常数据
        normal_data = "网络故障排查报告：设备192.168.1.100连接异常，建议检查网线连接。"
        result = sanitize_output(normal_data)
        
        assert result["has_sensitive_data"] is False
        assert len(result["detected_patterns"]) == 0
        assert result["sanitized_data"] == normal_data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])