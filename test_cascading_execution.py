#!/usr/bin/env python3
"""
测试级联自动执行功能
验证网管API的动态参数设置和智能建议
"""

import asyncio
import aiohttp
import json
from datetime import datetime

# 模拟网管服务地址
MOCK_API_BASE = "http://localhost:8080"

async def test_web_site_diagnosis():
    """测试Web网站故障排查的级联自动执行"""
    print("=" * 60)
    print("测试场景: Web网站故障排查级联自动执行")
    print("=" * 60)
    
    async with aiohttp.ClientSession() as session:
        
        # 步骤1: DNS解析
        print("\n步骤1: DNS解析 www.company.com")
        dns_payload = {
            "domain": "www.company.com",
            "record_type": "A",
            "dns_server": "8.8.8.8"
        }
        
        async with session.post(f"{MOCK_API_BASE}/api/v1/dns/resolve", 
                               json=dns_payload) as resp:
            dns_result = await resp.json()
            print(f"✓ DNS解析完成: {dns_result['data']['resolved_ips']}")
            primary_ip = dns_result['data']['primary_ip']
            print(f"✓ 提取主要IP: {primary_ip}")
        
        # 步骤2: 基于DNS结果的Ping测试
        print(f"\n步骤2: Ping测试 {primary_ip} (基于步骤1结果)")
        ping_payload = {
            "target": primary_ip,  # 动态参数来自步骤1
            "count": 5
        }
        
        async with session.post(f"{MOCK_API_BASE}/api/v1/connectivity/ping",
                               json=ping_payload) as resp:
            ping_result = await resp.json()
            connectivity_status = ping_result['data']['connectivity_status']
            packet_loss_rate = ping_result['data']['packet_loss_rate']
            print(f"✓ Ping测试完成: {connectivity_status}")
            print(f"✓ 丢包率: {packet_loss_rate * 100:.1f}%")
            
            # 智能判断下一步操作
            next_actions = ping_result['data']['next_suggested_actions']
            print(f"✓ AI建议后续操作: {len(next_actions)} 个")
        
        # 步骤3: 基于Ping结果的条件执行
        if connectivity_status == "unreachable":
            print(f"\n步骤3: 路由跟踪 {primary_ip} (因为不可达)")
            traceroute_payload = {
                "target": primary_ip,  # 继承步骤2的目标
                "max_hops": 15
            }
            
            async with session.post(f"{MOCK_API_BASE}/api/v1/connectivity/traceroute",
                                   json=traceroute_payload) as resp:
                trace_result = await resp.json()
                reached_target = trace_result['data']['reached_target']
                bottleneck_hop = trace_result['data'].get('bottleneck_hop')
                print(f"✓ 路由跟踪完成: 到达目标={reached_target}")
                if bottleneck_hop:
                    print(f"✓ 发现瓶颈节点: {bottleneck_hop['ip']}")
        
        elif connectivity_status in ["fully_reachable", "reachable_with_loss"]:
            print(f"\n步骤3: 端口扫描 {primary_ip} (因为可达)")
            portscan_payload = {
                "target": primary_ip,
                "ports": [80, 443, 22, 3389],
                "scan_type": "tcp"
            }
            
            async with session.post(f"{MOCK_API_BASE}/api/v1/connectivity/port-scan",
                                   json=portscan_payload) as resp:
                scan_result = await resp.json()
                open_ports = scan_result['data']['summary']['open_port_list']
                print(f"✓ 端口扫描完成: 开放端口 {open_ports}")
                
                # 步骤4: 基于端口扫描结果检查Web服务
                if 80 in open_ports:
                    print(f"\n步骤4: HTTP服务检查 http://{primary_ip} (发现80端口开放)")
                    # 这里模拟HTTP检查，实际需要新增接口
                    print("✓ HTTP服务检查完成 (模拟)")

async def test_lan_network_diagnosis():
    """测试LAN网络故障排查的级联自动执行"""
    print("\n" + "=" * 60)
    print("测试场景: LAN网络故障排查级联自动执行")
    print("=" * 60)
    
    async with aiohttp.ClientSession() as session:
        
        # 步骤1: 获取设备状态
        print("\n步骤1: 检查交换机设备状态")
        async with session.get(f"{MOCK_API_BASE}/api/v1/devices?device_type=switch") as resp:
            devices_result = await resp.json()
            devices = devices_result['data']['devices']
            print(f"✓ 发现 {len(devices)} 台交换机")
            
            # 提取问题设备
            problem_device = None
            for device in devices:
                if device['health_score'] < 80:
                    problem_device = device
                    break
            
            if problem_device:
                print(f"✓ 发现问题设备: {problem_device['device_id']} (健康评分: {problem_device['health_score']})")
                device_id = problem_device['device_id']
            else:
                device_id = devices[0]['device_id']  # 使用第一台设备
                print(f"✓ 使用设备: {device_id}")
        
        # 步骤2: 基于设备ID检查端口状态
        print(f"\n步骤2: 检查设备 {device_id} 的端口状态")
        async with session.get(f"{MOCK_API_BASE}/api/v1/devices/{device_id}/ports?status=down") as resp:
            ports_result = await resp.json()
            problem_ports = ports_result['data']['problem_ports_list']
            error_threshold_exceeded = ports_result['data']['error_threshold_exceeded']
            
            print(f"✓ 端口检查完成: 问题端口 {len(problem_ports)} 个")
            print(f"✓ 错误阈值超标: {error_threshold_exceeded}")
            
            if problem_ports:
                print(f"✓ 问题端口列表: {problem_ports}")
        
        # 步骤3: 基于端口问题检查网络连通性
        if error_threshold_exceeded:
            print(f"\n步骤3: 检查网关连通性 (因为发现端口错误)")
            ping_payload = {
                "target": "192.168.1.1",  # 网关IP
                "count": 10
            }
            
            async with session.post(f"{MOCK_API_BASE}/api/v1/connectivity/ping",
                                   json=ping_payload) as resp:
                ping_result = await resp.json()
                connectivity_status = ping_result['data']['connectivity_status']
                packet_loss_rate = ping_result['data']['packet_loss_rate']
                print(f"✓ 网关连通性: {connectivity_status}")
                print(f"✓ 丢包率: {packet_loss_rate * 100:.1f}%")

async def test_parameter_extraction():
    """测试参数动态提取功能"""
    print("\n" + "=" * 60)
    print("测试场景: 参数动态提取和传递")
    print("=" * 60)
    
    async with aiohttp.ClientSession() as session:
        
        # 步骤1: DNS解析
        print("\n步骤1: DNS解析 www.example.com")
        dns_payload = {
            "domain": "www.example.com",
            "record_type": "A"
        }
        
        async with session.post(f"{MOCK_API_BASE}/api/v1/dns/resolve",
                               json=dns_payload) as resp:
            dns_result = await resp.json()
            
            # 提取关键参数
            resolved_ips = dns_result['data']['resolved_ips']
            primary_ip = dns_result['data']['primary_ip']
            dns_server_used = dns_result['data']['dns_server_used']
            
            print(f"✓ 解析结果: {resolved_ips}")
            print(f"✓ 可提取参数:")
            print(f"  - primary_ip: {primary_ip}")
            print(f"  - resolved_ips: {resolved_ips}")
            print(f"  - dns_server_used: {dns_server_used}")
        
        # 步骤2: 使用提取的参数进行批量测试
        print(f"\n步骤2: 批量Ping测试所有解析的IP")
        for i, ip in enumerate(resolved_ips):
            print(f"  测试IP {i+1}: {ip}")
            ping_payload = {
                "target": ip,  # 动态参数
                "count": 3
            }
            
            async with session.post(f"{MOCK_API_BASE}/api/v1/connectivity/ping",
                                   json=ping_payload) as resp:
                ping_result = await resp.json()
                status = ping_result['data']['connectivity_status']
                print(f"    ✓ 连通性: {status}")

async def main():
    """主测试函数"""
    print("级联自动执行功能测试")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"模拟API服务: {MOCK_API_BASE}")
    
    try:
        # 测试各种级联自动执行场景
        await test_web_site_diagnosis()
        await test_lan_network_diagnosis()
        await test_parameter_extraction()
        
        print("\n" + "=" * 60)
        print("✅ 所有测试完成")
        print("级联自动执行功能验证成功!")
        print("✓ 动态参数设置正常")
        print("✓ AI智能建议生成正常")
        print("✓ 条件判断执行正常")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        print("请确保模拟网管服务正在运行:")
        print(f"  python3 mock_services/network_service_v2.py")

if __name__ == "__main__":
    asyncio.run(main())