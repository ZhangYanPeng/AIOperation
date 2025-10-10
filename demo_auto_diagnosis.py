#!/usr/bin/env python3
"""自动化诊断示例脚本 - 共享文件夹访问问题"""
import asyncio
import httpx
import json
import time

class AutoDiagnosisDemo:
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.session_id = None
        
    async def create_session(self, problem_description):
        """创建诊断会话"""
        print(f"📝 创建诊断会话: {problem_description}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/api/v1/diagnosis/sessions",
                json={"problem_description": problem_description}
            )
            session = response.json()
            self.session_id = session['id']
            print(f"✅ 会话创建成功: {self.session_id}")
            return session
    
    async def get_diagnosis_recommendation(self, message):
        """获取诊断建议"""
        print(f"\n🤖 AI分析中...")
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/api/v1/diagnosis/sessions/{self.session_id}/stream",
                json={'message': message}
            )
            
            ai_response = ""
            async for line in response.aiter_lines():
                if line.strip() and line.startswith('data:'):
                    data_str = line[5:].strip()
                    if data_str != '[DONE]':
                        try:
                            data = json.loads(data_str)
                            if data['type'] == 'token':
                                ai_response += data['token']
                            elif data['type'] == 'complete':
                                print(f"\n✅ AI分析完成")
                                break
                            elif data['type'] == 'error':
                                print(f"❌ 错误: {data['message']}")
                                return None
                        except json.JSONDecodeError:
                            continue
            
            return ai_response.strip()
    
    async def parse_diagnosis_result(self, ai_response):
        """解析AI诊断结果"""
        try:
            # 尝试从AI响应中提取JSON
            json_start = ai_response.find('{')
            json_end = ai_response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = ai_response[json_start:json_end]
                diagnosis = json.loads(json_str)
                return diagnosis
            else:
                print("⚠️ AI响应格式不是JSON，使用文本分析")
                return None
                
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON解析失败: {e}")
            return None
    
    async def execute_auto_command(self, auto_command):
        """执行自动化命令"""
        print(f"\n🔄 执行自动化命令...")
        print(f"📡 API端点: {auto_command.get('method', 'GET')} {auto_command.get('api_endpoint')}")
        print(f"📋 参数: {auto_command.get('parameters', {})}")
        
        # 模拟API调用执行
        await asyncio.sleep(2)  # 模拟网络延迟
        
        # 根据不同的API端点返回模拟结果
        endpoint = auto_command.get('api_endpoint', '')
        
        if 'connectivity/check' in endpoint:
            result = {
                "status": "success",
                "target_ip": auto_command.get('parameters', {}).get('target_ip', '192.168.1.100'),
                "ping_result": {
                    "reachable": True,
                    "avg_latency": "12ms",
                    "packet_loss": "0%"
                }
            }
        elif 'shares/check' in endpoint:
            result = {
                "status": "success", 
                "target_ip": auto_command.get('parameters', {}).get('target_ip'),
                "share_path": auto_command.get('parameters', {}).get('share_path'),
                "accessible": False,
                "error": "拒绝访问 - SMB服务未启用"
            }
        elif 'services/smb/check' in endpoint:
            result = {
                "status": "success",
                "target_ip": auto_command.get('parameters', {}).get('target_ip'),
                "smb_service": {
                    "enabled": False,
                    "port_445_open": False,
                    "recommendation": "需要启用SMB服务"
                }
            }
        else:
            result = {
                "status": "success",
                "message": "API调用完成",
                "details": auto_command.get('parameters', {})
            }
        
        print(f"✅ 执行结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        return result
    
    async def run_auto_diagnosis_demo(self):
        """运行自动化诊断演示"""
        print("🚀 自动化诊断演示 - 共享文件夹访问问题")
        print("="*60)
        
        # 1. 创建诊断会话
        await self.create_session("我的电脑无法访问共享文件夹")
        
        # 2. 获取AI诊断建议
        ai_response = await self.get_diagnosis_recommendation(
            "我的电脑无法访问192.168.1.100的共享文件夹，请帮我自动诊断"
        )
        
        if not ai_response:
            print("❌ 无法获取AI诊断建议")
            return
        
        print(f"\n📋 AI完整响应:")
        print("-" * 40)
        print(ai_response)
        print("-" * 40)
        
        # 3. 解析诊断结果
        diagnosis = await self.parse_diagnosis_result(ai_response)
        
        if diagnosis and 'next_step' in diagnosis:
            next_step = diagnosis['next_step']
            print(f"\n📊 诊断分析: {diagnosis.get('analysis', '未提供')}")
            print(f"🎯 下一步操作: {next_step.get('description', '未提供')}")
            print(f"🔧 执行类型: {next_step.get('execution_type', '未知')}")
            
            # 4. 如果可以自动执行，则执行
            if next_step.get('execution_type') == 'auto' and 'auto_command' in next_step:
                auto_command = next_step['auto_command']
                result = await self.execute_auto_command(auto_command)
                
                # 5. 基于执行结果继续诊断
                print(f"\n🔄 基于执行结果继续诊断...")
                next_ai_response = await self.get_diagnosis_recommendation(
                    f"上一步自动执行结果: {json.dumps(result, ensure_ascii=False)}，请分析并给出下一步操作"
                )
                
                if next_ai_response:
                    print(f"\n📋 后续诊断建议:")
                    print("-" * 40)
                    print(next_ai_response)
                    print("-" * 40)
                    
            else:
                print(f"⚠️ 此步骤需要人工执行:")
                for step in next_step.get('manual_steps', []):
                    print(f"   • {step}")
        else:
            print("⚠️ 无法解析出结构化的诊断建议，显示原始AI响应")

async def main():
    demo = AutoDiagnosisDemo()
    await demo.run_auto_diagnosis_demo()

if __name__ == "__main__":
    asyncio.run(main())