#!/usr/bin/env python3
"""
流程自动化诊断集成测试
验证知识库驱动的诊断流程
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.agents.coordinator import AgentCoordinator
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


async def test_website_diagnosis_flow():
    """测试网站访问故障诊断流程"""
    print("\n" + "="*60)
    print("测试场景 1: 网站访问故障诊断")
    print("="*60)
    
    # 初始化协调器
    coordinator = AgentCoordinator()
    
    # 测试用例：用户反馈"我无法打开www.sdt.com"
    session_id = "test_session_001"
    user_message = "我无法打开www.sdt.com"
    
    print(f"\n📝 用户问题: {user_message}")
    print("\n🚀 开始流式诊断流程...\n")
    
    event_count = 0
    expected_events = {
        'thinking': 0,
        'agent_call': 0,
        'classification': 0,
        'step_update': 0,
        'next_step': 0,
        'heartbeat': 0,
        'complete': 0
    }
    
    try:
        async for event in coordinator.stream_process_user_message(
            session_id=session_id,
            user_message=user_message,
            message_type="diagnosis_request"
        ):
            event_count += 1
            event_type = event.get('type', 'unknown')
            
            # 统计事件类型
            if event_type in expected_events:
                expected_events[event_type] += 1
            
            # 打印事件详情
            if event_type == 'thinking':
                print(f"💭 [{event_count}] 思考状态: {event.get('message', '')} (进度: {event.get('progress', 0)}%)")
                
            elif event_type == 'agent_call':
                print(f"🤖 [{event_count}] 调用智能体: {event.get('agent_name', '')} - {event.get('action', '')}")
                
            elif event_type == 'heartbeat':
                print(f"💓 [{event_count}] 心跳: {event.get('message', '')} (已等待: {event.get('elapsed', 0)}秒)")
                
            elif event_type == 'classification':
                print(f"📋 [{event_count}] 问题分类:")
                print(f"    - 诊断类型: {event.get('diagnosis_type', '')}")
                print(f"    - 参数: {event.get('parameters', {})}")
                print(f"    - 置信度: {event.get('confidence', 0):.2f}")
                print(f"    - 理由: {event.get('reasoning', '')}")
                
            elif event_type == 'step_update':
                print(f"📌 [{event_count}] 步骤更新: {event.get('message', '')} (进度: {event.get('progress', 0)}%)")
                
            elif event_type == 'next_step':
                print(f"🎯 [{event_count}] 下一步建议:")
                print(f"    - 分析: {event.get('analysis', '')[:100]}...")
                step = event.get('step', {})
                print(f"    - 描述: {step.get('description', '')}")
                print(f"    - 执行类型: {step.get('execution_type', '')}")
                print(f"    - 置信度: {event.get('confidence', 0):.2f}")
                print(f"    - 知识库驱动: {event.get('knowledge_driven', False)}")
                
            elif event_type == 'complete':
                print(f"✅ [{event_count}] 诊断完成: {event.get('message', '')}")
                
            elif event_type == 'error':
                print(f"❌ [{event_count}] 错误: {event.get('message', '')}")
                
            else:
                print(f"❔ [{event_count}] 未知事件类型: {event_type}")
        
        print("\n" + "="*60)
        print("事件统计:")
        print("="*60)
        print(f"总事件数: {event_count}")
        for event_type, count in expected_events.items():
            if count > 0:
                print(f"  - {event_type}: {count}")
        
        # 验证关键事件
        print("\n" + "="*60)
        print("验证结果:")
        print("="*60)
        
        checks = [
            ('问题分类', expected_events['classification'] >= 1),
            ('智能体调用', expected_events['agent_call'] >= 2),
            ('步骤生成', expected_events['next_step'] >= 1),
            ('流程完成', expected_events['complete'] >= 1),
        ]
        
        all_passed = True
        for check_name, passed in checks:
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} - {check_name}")
            if not passed:
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        logger.error(f"诊断流程测试失败: {e}", exc_info=True)
        print(f"\n❌ 测试失败: {str(e)}")
        return False


async def test_classification_accuracy():
    """测试问题分类准确性"""
    print("\n" + "="*60)
    print("测试场景 2: 问题分类准确性")
    print("="*60)
    
    coordinator = AgentCoordinator()
    
    test_cases = [
        ("www.example.com打不开", "website_access"),
        ("无法访问https://www.google.com", "website_access"),
        ("ping 8.8.8.8不通", "network_connectivity"),
        ("192.168.1.1无法连接", "network_connectivity"),
        ("MySQL服务连不上", "service_health"),
        ("80端口无法访问", "service_health"),
    ]
    
    results = []
    for problem, expected_type in test_cases:
        session_id = f"test_classify_{len(results)}"
        
        print(f"\n📝 测试: {problem}")
        print(f"   预期类型: {expected_type}")
        
        classification_result = None
        async for event in coordinator.stream_process_user_message(
            session_id=session_id,
            user_message=problem,
            message_type="diagnosis_request"
        ):
            if event.get('type') == 'classification':
                classification_result = event
                break
        
        if classification_result:
            actual_type = classification_result.get('diagnosis_type', '')
            passed = actual_type == expected_type
            
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"   {status} 实际类型: {actual_type} (置信度: {classification_result.get('confidence', 0):.2f})")
            
            results.append(passed)
        else:
            print(f"   ❌ FAIL 未收到分类结果")
            results.append(False)
    
    accuracy = sum(results) / len(results) if results else 0
    print(f"\n分类准确率: {accuracy * 100:.1f}% ({sum(results)}/{len(results)})")
    
    return accuracy >= 0.8  # 80%准确率阈值


async def test_knowledge_driven_flow():
    """测试知识库驱动流程"""
    print("\n" + "="*60)
    print("测试场景 3: 知识库驱动验证")
    print("="*60)
    
    coordinator = AgentCoordinator()
    session_id = "test_knowledge_driven"
    user_message = "www.baidu.com打不开"
    
    print(f"\n📝 用户问题: {user_message}")
    
    knowledge_driven = False
    knowledge_doc_used = None
    
    async for event in coordinator.stream_process_user_message(
        session_id=session_id,
        user_message=user_message,
        message_type="diagnosis_request"
    ):
        if event.get('type') == 'next_step':
            knowledge_driven = event.get('knowledge_driven', False)
            if knowledge_driven:
                print(f"✅ 检测到知识库驱动的诊断流程")
            break
        
        if event.get('type') == 'step_update':
            message = event.get('message', '')
            if '诊断流程文档' in message:
                knowledge_doc_used = message
                print(f"📚 使用知识文档: {message}")
    
    print(f"\n验证结果:")
    print(f"  - 知识库驱动: {'✅ 是' if knowledge_driven else '❌ 否'}")
    if knowledge_doc_used:
        print(f"  - 使用文档: {knowledge_doc_used}")
    
    return knowledge_driven


async def test_performance():
    """测试性能指标"""
    print("\n" + "="*60)
    print("测试场景 4: 性能测试")
    print("="*60)
    
    import time
    
    coordinator = AgentCoordinator()
    session_id = "test_performance"
    user_message = "www.example.com无法访问"
    
    start_time = time.time()
    
    event_times = []
    first_response_time = None
    
    async for event in coordinator.stream_process_user_message(
        session_id=session_id,
        user_message=user_message,
        message_type="diagnosis_request"
    ):
        current_time = time.time() - start_time
        event_times.append((event.get('type', ''), current_time))
        
        if event.get('type') == 'classification' and first_response_time is None:
            first_response_time = current_time
        
        if event.get('type') == 'complete':
            break
    
    total_time = time.time() - start_time
    
    print(f"\n性能指标:")
    print(f"  - 首次响应时间: {first_response_time:.2f}秒")
    print(f"  - 总耗时: {total_time:.2f}秒")
    print(f"  - 总事件数: {len(event_times)}")
    
    # 性能阈值
    performance_ok = (
        first_response_time is not None and first_response_time < 10 and
        total_time < 30
    )
    
    status = "✅ PASS" if performance_ok else "❌ FAIL"
    print(f"\n{status} 性能测试 (首次响应<10s, 总耗时<30s)")
    
    return performance_ok


async def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("流程自动化诊断集成测试")
    print("="*60)
    
    results = {}
    
    # 测试1: 完整诊断流程
    try:
        results['诊断流程'] = await test_website_diagnosis_flow()
    except Exception as e:
        logger.error(f"诊断流程测试失败: {e}", exc_info=True)
        results['诊断流程'] = False
    
    # 测试2: 分类准确性
    try:
        results['分类准确性'] = await test_classification_accuracy()
    except Exception as e:
        logger.error(f"分类准确性测试失败: {e}", exc_info=True)
        results['分类准确性'] = False
    
    # 测试3: 知识库驱动
    try:
        results['知识库驱动'] = await test_knowledge_driven_flow()
    except Exception as e:
        logger.error(f"知识库驱动测试失败: {e}", exc_info=True)
        results['知识库驱动'] = False
    
    # 测试4: 性能测试
    try:
        results['性能测试'] = await test_performance()
    except Exception as e:
        logger.error(f"性能测试失败: {e}", exc_info=True)
        results['性能测试'] = False
    
    # 汇总结果
    print("\n" + "="*60)
    print("测试汇总")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*60)
    if all_passed:
        print("🎉 所有测试通过！")
    else:
        print("⚠️ 部分测试失败，请检查日志")
    print("="*60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
