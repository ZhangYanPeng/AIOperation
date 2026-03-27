#!/usr/bin/env python3
"""
文本到接口转换系统启动脚本

本脚本启动完整的文本到接口转换系统，包括：
1. 增强模拟网管系统
2. 系统验证测试
3. 演示示例
"""

import asyncio
import subprocess
import sys
import time
import signal
import os
import json
from typing import Dict, Any, List
import argparse


class SystemManager:
    """系统管理器"""
    
    def __init__(self):
        self.processes = []
        self.running = True
        
    def signal_handler(self, signum, frame):
        """信号处理器"""
        print(f"\n接收到信号 {signum}，正在关闭系统...")
        self.running = False
        self.stop_all_services()
        sys.exit(0)
    
    def start_service(self, cmd: List[str], name: str, cwd: str = None) -> subprocess.Popen:
        """启动服务"""
        print(f"启动服务: {name}")
        try:
            process = subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            self.processes.append((process, name))
            print(f"✅ {name} 启动成功 (PID: {process.pid})")
            return process
        except Exception as e:
            print(f"❌ {name} 启动失败: {e}")
            return None
    
    def stop_all_services(self):
        """停止所有服务"""
        print("正在停止所有服务...")
        for process, name in self.processes:
            try:
                print(f"停止 {name}...")
                process.terminate()
                process.wait(timeout=5)
                print(f"✅ {name} 已停止")
            except subprocess.TimeoutExpired:
                print(f"⚠️ {name} 强制终止")
                process.kill()
            except Exception as e:
                print(f"❌ 停止 {name} 时出错: {e}")
    
    def check_service_health(self, url: str, timeout: int = 30) -> bool:
        """检查服务健康状态"""
        import httpx
        
        for i in range(timeout):
            try:
                response = httpx.get(url, timeout=5)
                if response.status_code == 200:
                    return True
            except:
                pass
            time.sleep(1)
        return False


async def run_system_verification():
    """运行系统验证测试"""
    print("\n" + "="*60)
    print("系统验证测试")
    print("="*60)
    
    # 导入测试模块
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    try:
        from tests.test_text_to_interface_system import EndToEndTestSuite
        
        # 创建测试套件
        suite = EndToEndTestSuite()
        
        # 执行快速验证测试
        print("执行快速验证测试...")
        
        # DNS解析测试
        result1 = await suite.run_single_step_test(
            "DNS解析验证",
            "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
            "测试www.example.com",
            "dns_resolve"
        )
        
        # 连通性测试
        result2 = await suite.run_single_step_test(
            "连通性验证",
            "测试与目标服务器的网络连通性，检查数据包传输情况",
            "ping 93.184.216.34",
            "connectivity_test"
        )
        
        # 级联测试
        suggestions = [
            "查询网站域名的DNS解析记录",
            "测试与目标服务器的网络连通性",
            "验证Web服务的可用性"
        ]
        
        result3 = await suite.run_cascading_test(
            "级联流程验证",
            suggestions,
            "网站访问问题排查"
        )
        
        # 生成验证报告
        report = suite.generate_test_report()
        
        print(f"\n验证结果:")
        print(f"  总测试数: {report['test_summary']['total_tests']}")
        print(f"  成功数: {report['test_summary']['successful_tests']}")
        print(f"  成功率: {report['test_summary']['success_rate']}")
        
        return report['test_summary']['success_rate'] != '0%'
        
    except Exception as e:
        print(f"❌ 系统验证失败: {e}")
        return False


async def run_demo_scenarios():
    """运行演示场景"""
    print("\n" + "="*60)
    print("演示场景")
    print("="*60)
    
    try:
        from backend.integrations.text_to_interface_coordinator import create_coordinator
        
        # 创建协调器
        coordinator = create_coordinator("http://localhost:8003")
        
        # 场景1: 网站访问故障排查
        print("\n--- 场景1: 网站访问故障排查 ---")
        suggestions1 = [
            "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
            "测试与网站服务器的网络连通性，检查数据包传输情况",
            "验证网站的HTTP服务是否正常响应，检查Web服务器状态"
        ]
        
        result1 = await coordinator.process_text_suggestions(
            suggestions1,
            "我的网站www.company.com无法访问",
            context={"issue_type": "website_access", "priority": "high"}
        )
        
        print(f"诊断状态: {result1['overall_status']}")
        print(f"完成步骤: {result1['completed_steps']}/{result1['total_suggestions']}")
        print(f"诊断结论: {result1['final_results']['diagnosis_conclusion']}")
        
        # 清理上下文
        coordinator.clear_execution_context()
        
        # 场景2: 网络设备故障排查
        print("\n--- 场景2: 网络设备故障排查 ---")
        suggestions2 = [
            "检查网络设备的运行状态和健康指标，识别设备级故障",
            "检查网络设备的端口状态，识别端口级故障和配置问题"
        ]
        
        result2 = await coordinator.process_text_suggestions(
            suggestions2,
            "交换机SW-001出现告警",
            context={"issue_type": "device_failure", "device_id": "SW-001"}
        )
        
        print(f"诊断状态: {result2['overall_status']}")
        print(f"完成步骤: {result2['completed_steps']}/{result2['total_suggestions']}")
        print(f"诊断结论: {result2['final_results']['diagnosis_conclusion']}")
        
        print("\n✅ 演示场景执行完成")
        return True
        
    except Exception as e:
        print(f"❌ 演示场景执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def print_system_info():
    """打印系统信息"""
    print("="*80)
    print("文本到接口转换系统")
    print("="*80)
    print("基于设计文档实现的智能运维诊断系统优化版本")
    print("\n核心特性:")
    print("  ✓ 知识库文本化改造 - 人类友好的故障排查步骤")
    print("  ✓ 接口推理智能体 - 文本到API调用的智能转换")
    print("  ✓ 结果解析服务 - API响应的智能业务化解析")
    print("  ✓ 增强模拟网管 - 完整的网管API接口模拟")
    print("  ✓ 端到端测试 - 完整流程验证")
    print("  ✓ 系统集成 - 统一的协调器组件")
    print()


def print_usage_guide():
    """打印使用指南"""
    print("="*60)
    print("使用指南")
    print("="*60)
    print("1. 启动系统:")
    print("   python start_text_to_interface_system.py --mode full")
    print()
    print("2. 仅启动模拟网管:")
    print("   python start_text_to_interface_system.py --mode mock-only")
    print()
    print("3. 运行测试:")
    print("   python start_text_to_interface_system.py --mode test")
    print()
    print("4. API访问地址:")
    print("   模拟网管系统: http://localhost:8003")
    print("   API文档: http://localhost:8003/docs")
    print()
    print("5. 测试文本建议:")
    print("   查询网站域名的DNS解析记录")
    print("   测试与目标服务器的网络连通性")
    print("   验证Web服务的可用性")
    print()


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="文本到接口转换系统")
    parser.add_argument(
        "--mode", 
        choices=["full", "mock-only", "test", "demo"], 
        default="full",
        help="运行模式"
    )
    parser.add_argument("--port", type=int, default=8003, help="模拟网管服务端口")
    parser.add_argument("--no-demo", action="store_true", help="跳过演示场景")
    
    args = parser.parse_args()
    
    print_system_info()
    
    if args.mode == "test":
        # 仅运行测试
        print("运行模式: 测试")
        success = await run_system_verification()
        sys.exit(0 if success else 1)
    
    # 创建系统管理器
    manager = SystemManager()
    signal.signal(signal.SIGINT, manager.signal_handler)
    signal.signal(signal.SIGTERM, manager.signal_handler)
    
    try:
        if args.mode in ["full", "mock-only"]:
            # 启动模拟网管系统
            print(f"启动模拟网管系统 (端口: {args.port})...")
            mock_process = manager.start_service(
                ["python", "-m", "uvicorn", "mock_services.enhanced_network_service:app", 
                 "--host", "0.0.0.0", "--port", str(args.port), "--reload"],
                "模拟网管系统",
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            if not mock_process:
                print("❌ 模拟网管系统启动失败")
                sys.exit(1)
            
            # 等待服务启动
            print("等待服务启动...")
            if manager.check_service_health(f"http://localhost:{args.port}/health"):
                print("✅ 模拟网管系统启动成功")
            else:
                print("❌ 模拟网管系统健康检查失败")
                manager.stop_all_services()
                sys.exit(1)
        
        if args.mode == "full":
            # 运行系统验证
            print("\n开始系统验证...")
            verification_success = await run_system_verification()
            
            if not verification_success:
                print("❌ 系统验证失败")
                manager.stop_all_services()
                sys.exit(1)
            
            print("✅ 系统验证通过")
            
            # 运行演示场景（除非跳过）
            if not args.no_demo:
                print("\n开始演示场景...")
                demo_success = await run_demo_scenarios()
                
                if demo_success:
                    print("✅ 演示场景执行成功")
                else:
                    print("⚠️ 演示场景执行出现问题")
        
        elif args.mode == "demo":
            # 仅运行演示
            print("运行模式: 演示")
            success = await run_demo_scenarios()
            sys.exit(0 if success else 1)
        
        # 打印使用指南
        print_usage_guide()
        
        if args.mode != "demo":
            print("\n系统正在运行中...")
            print("按 Ctrl+C 停止系统")
            
            # 保持运行
            while manager.running:
                await asyncio.sleep(1)
    
    except KeyboardInterrupt:
        print("\n接收到中断信号")
    except Exception as e:
        print(f"\n❌ 系统运行异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        manager.stop_all_services()
        print("系统已停止")


if __name__ == "__main__":
    asyncio.run(main())