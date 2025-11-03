"""
测试自动接口调用功能
验证诊断智能体能否识别到域名解析步骤并自动调用网管接口
"""
import asyncio
import sys
import time
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from backend.agents.diagnosis_agent import DiagnosisAgent
from backend.agents.knowledge_agent import KnowledgeAgent
from backend.agents.execution_agent import ExecutionAgent
from backend.agents.base_agent import AgentMessage


async def test_auto_dns_resolution():
    """测试自动DNS解析功能"""
    print("\n" + "="*80)
    print("测试场景：网站无法访问 - 自动调用DNS解析接口")
    print("="*80 + "\n")
    
    # 初始化智能体
    diagnosis_agent = DiagnosisAgent()
    knowledge_agent = KnowledgeAgent()
    execution_agent = ExecutionAgent()
    
    # 建立协作关系
    diagnosis_agent.add_collaborator(knowledge_agent)
    diagnosis_agent.add_collaborator(execution_agent)
    
    # 启动消息处理器
    await diagnosis_agent.start_message_processor()
    await knowledge_agent.start_message_processor()
    await execution_agent.start_message_processor()
    
    # 测试问题
    problem = "用户反馈 www.example.com 网站无法访问"
    session_id = "test_session_001"
    
    print(f"问题描述: {problem}\n")
    print("-"*80)
    
    try:
        # 创建诊断请求消息
        message = AgentMessage(
            id=f"test_msg_{session_id}",
            sender="user",
            receiver="diagnosis_agent",
            content=problem,
            message_type="diagnosis_request",
            metadata={
                "session_id": session_id,
                "problem_description": problem,
                "context": {}
            },
            timestamp=time.time()
        )
        
        # 发送消息给诊断智能体
        response = await diagnosis_agent.process_message(message)
        
        print("\n" + "="*80)
        print("诊断结果:")
        print("="*80)
        
        # 打印结果
        if response and response.metadata:
            result = response.metadata.get("diagnosis_result", {})
            print(f"\n类型: {result.get('type')}")
            print(f"\n分析: {result.get('analysis')}")
            
            step = result.get('step', {})
            if step:
                print(f"\n步骤描述: {step.get('description')}")
                print(f"执行类型: {step.get('execution_type')}")
                print(f"接口名称: {step.get('interface_name', 'N/A')}")
                print(f"参数: {step.get('parameters', 'N/A')}")
            
            execution_result = result.get('execution_result')
            if execution_result:
                print("\n" + "-"*80)
                print("执行结果:")
                print("-"*80)
                print(f"状态: {execution_result.get('status')}")
                print(f"HTTP状态码: {execution_result.get('http_status')}")
                print(f"响应时间: {execution_result.get('response_time_ms')}ms")
                print(f"提取的数据: {execution_result.get('extracted_data')}")
                print(f"消息: {execution_result.get('message')}")
            
            print(f"\n置信度: {result.get('confidence')}")
            print(f"状态: {result.get('status')}")
            print(f"\n摘要: {result.get('summary')}")
        else:
            print("未获取到诊断结果")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*80 + "\n")


async def test_step_by_step_diagnosis():
    """测试逐步诊断流程"""
    print("\n" + "="*80)
    print("测试场景：逐步诊断 - 多步骤自动执行")
    print("="*80 + "\n")
    
    # 初始化智能体
    diagnosis_agent = DiagnosisAgent()
    knowledge_agent = KnowledgeAgent()
    execution_agent = ExecutionAgent()
    
    # 建立协作关系
    diagnosis_agent.add_collaborator(knowledge_agent)
    diagnosis_agent.add_collaborator(execution_agent)
    
    # 启动消息处理器
    await diagnosis_agent.start_message_processor()
    await knowledge_agent.start_message_processor()
    await execution_agent.start_message_processor()
    
    problem = "www.baidu.com 无法访问"
    session_id = "test_session_002"
    
    print(f"问题描述: {problem}\n")
    print("-"*80)
    
    try:
        # 第一步：初始诊断
        print("\n【第一步】初始诊断...\n")
        message1 = AgentMessage(
            id=f"test_msg1_{session_id}",
            sender="user",
            receiver="diagnosis_agent",
            content=problem,
            message_type="diagnosis_request",
            metadata={
                "session_id": session_id,
                "problem_description": problem,
                "context": {}
            },
            timestamp=time.time()
        )
        
        response1 = await diagnosis_agent.process_message(message1)
        
        if response1 and response1.metadata:
            result1 = response1.metadata.get("diagnosis_result", {})
            print(f"第一步分析: {result1.get('analysis')}")
            print(f"第一步摘要: {result1.get('summary')}")
            
            # 检查是否自动执行了DNS解析
            if result1.get('type') == 'auto_executed':
                print("\n✅ 自动执行了DNS解析接口！")
                exec_result = result1.get('execution_result', {})
                print(f"执行状态: {exec_result.get('status')}")
                print(f"提取的数据: {exec_result.get('extracted_data')}")
                
                # 第二步：基于DNS解析结果继续诊断
                print("\n【第二步】基于DNS解析结果继续诊断...\n")
                
                context2 = {
                    "previous_steps": [
                        {
                            "step_number": 1,
                            "description": "DNS解析",
                            "action": "自动调用DNS解析接口"
                        }
                    ],
                    "last_execution_result": {
                        "content": f"DNS解析结果: {exec_result.get('extracted_data')}"
                    },
                    "previous_results": exec_result.get('extracted_data', {})
                }
                
                message2 = AgentMessage(
                    id=f"test_msg2_{session_id}",
                    sender="user",
                    receiver="diagnosis_agent",
                    content=problem,
                    message_type="diagnosis_request",
                    metadata={
                        "session_id": session_id,
                        "problem_description": problem,
                        "context": context2
                    },
                    timestamp=time.time()
                )
                
                response2 = await diagnosis_agent.process_message(message2)
                
                if response2 and response2.metadata:
                    result2 = response2.metadata.get("diagnosis_result", {})
                    print(f"第二步分析: {result2.get('analysis')}")
                    print(f"第二步摘要: {result2.get('summary')}")
                    
                    # 检查是否自动执行了ping测试
                    if result2.get('type') == 'auto_executed':
                        print("\n✅ 自动执行了ping测试接口！")
                        exec_result2 = result2.get('execution_result', {})
                        print(f"执行状态: {exec_result2.get('status')}")
                        print(f"提取的数据: {exec_result2.get('extracted_data')}")
            else:
                print("\n⚠️ 未自动执行DNS解析接口")
                print(f"返回类型: {result1.get('type')}")
            
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*80 + "\n")


async def main():
    """主测试函数"""
    print("\n🧪 开始测试自动接口调用功能\n")
    
    # 测试1：自动DNS解析
    await test_auto_dns_resolution()
    
    # 测试2：逐步诊断流程
    # await test_step_by_step_diagnosis()
    
    print("\n✅ 测试完成\n")


if __name__ == "__main__":
    asyncio.run(main())
