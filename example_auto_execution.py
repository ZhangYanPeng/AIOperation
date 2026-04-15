#!/usr/bin/env python3
"""
自动化处置示例 - 共享文件夹访问问题
展示如何将传统人工诊断转换为可自动执行的API调用
"""
import json

def show_manual_vs_auto_example():
    """展示人工诊断vs自动化诊断的对比"""
    
    print("🔍 问题: 我的电脑无法访问共享文件夹")
    print("="*60)
    
    print("\n❌ 传统人工诊断方式 (不支持自动执行):")
    print("---")
    manual_diagnosis = """
### 下一步排查建议：
1. **检查网络连通性**：
   - 使用命令 `ping 192.168.1.100` 测试网络连接
   - 如果有防火墙，请检查是否允许访问SMB端口445
   
### 是否可以自动执行：
- 建议**人工执行**，因为需要判断网络响应结果并进一步诊断问题
"""
    print(manual_diagnosis)
    
    print("\n✅ 改进后的自动化诊断方式 (支持自动执行):")
    print("---")
    auto_diagnosis = {
        "analysis": "共享文件夹无法访问通常由网络连通性、SMB服务状态或权限问题导致",
        "next_step": {
            "description": "自动检查目标主机的网络连通性和SMB服务状态",
            "execution_type": "auto",
            "auto_command": {
                "api_endpoint": "/network/shares/check",
                "method": "GET", 
                "parameters": {
                    "target_ip": "192.168.1.100",
                    "share_path": "\\\\192.168.1.100\\shared",
                    "check_smb_service": True,
                    "check_connectivity": True
                }
            },
            "expected_result": "返回网络连通性状态、SMB服务状态和共享文件夹访问权限信息"
        }
    }
    
    import json
    print(json.dumps(auto_diagnosis, ensure_ascii=False, indent=2))
    
    print("\n🚀 自动执行演示:")
    print("---")
    
    # 模拟自动执行
    print("📡 正在调用API: GET /network/shares/check")
    print("📋 参数:")
    print(f"   • target_ip: 192.168.1.100")
    print(f"   • share_path: \\\\192.168.1.100\\shared")
    print(f"   • check_smb_service: True")
    print(f"   • check_connectivity: True")
    
    print("\n✅ 自动执行结果:")
    execution_result = {
        "status": "success",
        "target_ip": "192.168.1.100",
        "connectivity": {
            "reachable": True,
            "latency": "12ms"
        },
        "smb_service": {
            "port_445_open": False,
            "service_running": False,
            "error": "SMB服务未启动"
        },
        "share_access": {
            "accessible": False,
            "error_code": "Connection refused"
        },
        "recommendation": "需要在目标主机启动SMB服务"
    }
    
    print(json.dumps(execution_result, ensure_ascii=False, indent=2))
    
    print("\n🎯 基于执行结果的后续自动化处置:")
    print("---")
    next_auto_step = {
        "analysis": "检测到SMB服务未启动，这是导致共享文件夹无法访问的直接原因",
        "next_step": {
            "description": "自动启动目标主机的SMB服务",
            "execution_type": "auto",
            "auto_command": {
                "api_endpoint": "/devices/192.168.1.100/services/smb/start",
                "method": "POST",
                "parameters": {
                    "service_name": "Server",
                    "auto_start": True,
                    "firewall_rule": "enable_smb_ports"
                }
            },
            "expected_result": "SMB服务启动成功，共享文件夹变为可访问"
        }
    }
    
    print(json.dumps(next_auto_step, ensure_ascii=False, indent=2))

def show_more_auto_examples():
    """展示更多自动化处置示例"""
    
    print("\n\n🌟 更多自动化处置示例:")
    print("="*60)
    
    examples = [
        {
            "problem": "网络设备CPU使用率过高",
            "auto_solution": {
                "api_endpoint": "/devices/{device_id}/performance/optimize",
                "method": "POST",
                "parameters": {
                    "action": "restart_high_cpu_processes",
                    "cpu_threshold": 80,
                    "auto_reboot_if_needed": False
                }
            }
        },
        {
            "problem": "IP地址冲突检测",
            "auto_solution": {
                "api_endpoint": "/network/ip/conflict/detect",
                "method": "GET", 
                "parameters": {
                    "ip_range": "192.168.1.0/24",
                    "auto_resolve": True
                }
            }
        },
        {
            "problem": "网络端口连通性测试",
            "auto_solution": {
                "api_endpoint": "/network/ports/test",
                "method": "POST",
                "parameters": {
                    "target_hosts": ["192.168.1.100", "192.168.1.101"],
                    "ports": [80, 443, 22, 3389],
                    "timeout": 5
                }
            }
        },
        {
            "problem": "防火墙规则自动配置", 
            "auto_solution": {
                "api_endpoint": "/security/firewall/rules",
                "method": "POST",
                "parameters": {
                    "rule_type": "allow",
                    "source_ip": "192.168.1.0/24",
                    "destination_port": 445,
                    "protocol": "TCP",
                    "description": "允许SMB共享访问"
                }
            }
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n{i}. {example['problem']}:")
        print(f"   🚀 自动API调用: {example['auto_solution']['method']} {example['auto_solution']['api_endpoint']}")
        print(f"   📋 参数: {json.dumps(example['auto_solution']['parameters'], ensure_ascii=False)}")

if __name__ == "__main__":
    show_manual_vs_auto_example()
    show_more_auto_examples()
    
    print("\n\n💡 总结:")
    print("="*60)
    print("✅ 自动化诊断的关键特征:")
    print("   • 返回结构化的JSON格式响应")
    print("   • 包含具体的API端点和参数")
    print("   • 支持执行结果反馈和迭代诊断") 
    print("   • 可以串联多个自动化步骤")
    print("   • 与网络管理API完全集成")
    
    print("\n🎯 这样的自动化诊断可以:")
    print("   • 立即执行，无需人工干预")
    print("   • 获得实时的执行结果")
    print("   • 基于结果自动生成后续处置步骤")
    print("   • 形成完整的自动化运维闭环")