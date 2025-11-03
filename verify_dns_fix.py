"""
快速验证DNS参数替换修复
用于启动后端后快速测试修复效果
"""
import requests
import json
import time

def test_dns_parameter_replacement():
    """测试DNS参数替换是否正确"""
    print("\n" + "="*80)
    print("DNS参数替换修复验证")
    print("="*80 + "\n")
    
    # 后端API地址
    base_url = "http://localhost:8000"
    
    # 检查后端是否运行
    try:
        health_response = requests.get(f"{base_url}/api/v1/health", timeout=3)
        if health_response.status_code != 200:
            print("❌ 后端服务未运行，请先启动后端:")
            print("   python backend/start_backend.py")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到后端服务，请先启动后端:")
        print("   python backend/start_backend.py")
        return False
    
    print("✅ 后端服务运行中\n")
    
    # 创建诊断会话
    print("📝 创建诊断会话...")
    create_session_response = requests.post(
        f"{base_url}/api/v1/diagnosis/sessions",
        json={"problem_description": "测试DNS参数替换"}
    )
    
    if create_session_response.status_code != 200:
        print(f"❌ 创建会话失败: {create_session_response.text}")
        return False
    
    session_data = create_session_response.json()
    session_id = session_data.get("session_id") or session_data.get("id")
    print(f"✅ 会话已创建: {session_id}\n")
    
    # 发送诊断请求
    print("🔍 发送诊断请求: '我无法打开www.sdt.com'\n")
    
    # 使用流式API
    try:
        with requests.post(
            f"{base_url}/api/v1/diagnosis/sessions/{session_id}/stream",
            json={
                "message": "我无法打开www.sdt.com",
                "message_type": "diagnosis_request"
            },
            stream=True,
            timeout=30
        ) as response:
            
            if response.status_code != 200:
                print(f"❌ 请求失败: {response.text}")
                return False
            
            # 解析流式响应
            next_step_event = None
            for line in response.iter_lines(decode_unicode=True):
                if line.startswith('data: ') and line.strip() != 'data: [DONE]':
                    try:
                        data = json.loads(line[6:])
                        
                        if data.get('type') == 'next_step':
                            next_step_event = data
                            print("✅ 收到next_step事件\n")
                            break
                            
                    except json.JSONDecodeError:
                        continue
            
            # 检查参数替换
            if next_step_event:
                next_step = next_step_event.get('next_step', {})
                api_call = next_step.get('api_call')
                
                if api_call:
                    print("📡 API调用信息:")
                    print(f"  方法: {api_call.get('method')}")
                    print(f"  端点: {api_call.get('endpoint')}")
                    print(f"  参数: {json.dumps(api_call.get('payload'), ensure_ascii=False, indent=2)}")
                    print()
                    
                    # 验证域名参数
                    payload = api_call.get('payload', {})
                    domain = payload.get('domain')
                    
                    if domain == "www.sdt.com":
                        print("✅ 参数替换成功！域名已正确替换为: www.sdt.com")
                        print("\n" + "="*80)
                        print("🎉 修复验证通过！")
                        print("="*80 + "\n")
                        return True
                    elif '${' in str(domain):
                        print(f"❌ 参数替换失败！域名仍包含占位符: {domain}")
                        print("\n⚠️ 请检查后端代码是否正确重启")
                        return False
                    else:
                        print(f"⚠️ 意外的域名值: {domain}")
                        return False
                else:
                    print("⚠️ 未找到api_call信息")
                    print(f"next_step内容: {json.dumps(next_step, ensure_ascii=False, indent=2)}")
                    return False
            else:
                print("⚠️ 未收到next_step事件")
                return False
                
    except requests.exceptions.Timeout:
        print("❌ 请求超时")
        return False
    except Exception as e:
        print(f"❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n🚀 DNS参数替换修复验证脚本")
    print("="*80)
    print("\n请确保已重启后端服务以加载更新的代码:")
    print("  cd d:\\WorkSpace\\AIOperation")
    print("  python backend/start_backend.py")
    print("\n按Enter键开始测试...")
    input()
    
    success = test_dns_parameter_replacement()
    
    if success:
        print("\n✅ 所有测试通过！修复已生效。")
        print("\n您现在可以在前端测试:")
        print("  1. 打开浏览器访问前端")
        print("  2. 输入: '我无法打开www.sdt.com'")
        print("  3. 观察参数显示是否为 'www.sdt.com'")
    else:
        print("\n❌ 测试失败，请检查:")
        print("  1. 后端服务是否正确重启")
        print("  2. coordinator.py 和 knowledge_reader.py 的修改是否已保存")
        print("  3. 查看后端日志是否有错误信息")
    
    return success


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
