"""
文本到接口转换协调器

本模块作为系统集成的核心组件，协调知识库检索、接口推理、API调用和结果解析等各个环节，
实现完整的文本建议到接口执行的自动化流程。
"""

import asyncio
import httpx
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

# 导入核心组件
from backend.agents.interface_inference_agent import InterfaceInferenceAgent, OperationType
from backend.services.response_parser import ResponseParser, ParsedResult, ResponseStatus

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ExecutionStep:
    """执行步骤定义"""
    step_id: str
    text_suggestion: str
    operation_type: str
    api_config: Dict[str, Any]
    execution_result: Optional[Dict[str, Any]] = None
    parsed_result: Optional[ParsedResult] = None
    execution_time: Optional[float] = None
    status: str = "pending"  # pending, executing, completed, failed


@dataclass
class CoordinatorConfig:
    """协调器配置"""
    network_manager_base_url: str = "http://localhost:8003"
    max_auto_steps: int = 10
    step_timeout: int = 30
    enable_cascading: bool = True
    auto_parameter_extraction: bool = True
    max_retry_attempts: int = 3


class HTTPClient:
    """HTTP客户端 - 负责实际的API调用"""
    
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = None
    
    async def __aenter__(self):
        self.session = httpx.AsyncClient(timeout=self.timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
    
    async def execute_api_call(self, method: str, endpoint: str, 
                             parameters: Dict[str, Any]) -> Dict[str, Any]:
        """执行API调用"""
        if not self.session:
            raise RuntimeError("HTTP客户端未初始化")
        
        # 构建完整URL
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method.upper() == "GET":
                # GET请求将参数作为查询参数
                response = await self.session.get(url, params=parameters)
            elif method.upper() == "POST":
                # POST请求将参数作为JSON体
                response = await self.session.post(url, json=parameters)
            elif method.upper() == "PUT":
                response = await self.session.put(url, json=parameters)
            elif method.upper() == "DELETE":
                response = await self.session.delete(url, params=parameters)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            # 检查响应状态
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "code": response.status_code,
                    "message": f"HTTP错误: {response.status_code}",
                    "data": None
                }
        
        except httpx.RequestError as e:
            logger.error(f"网络请求错误: {e}")
            return {
                "code": 500,
                "message": f"网络请求失败: {str(e)}",
                "data": None
            }
        except Exception as e:
            logger.error(f"API调用异常: {e}")
            return {
                "code": 500,
                "message": f"API调用异常: {str(e)}",
                "data": None
            }


class TextToInterfaceCoordinator:
    """文本到接口转换协调器 - 核心集成组件"""
    
    def __init__(self, config: CoordinatorConfig = None):
        self.config = config or CoordinatorConfig()
        self.inference_agent = InterfaceInferenceAgent()
        self.response_parser = ResponseParser()
        
        # 执行历史和上下文
        self.execution_history: List[ExecutionStep] = []
        self.context_data: Dict[str, Any] = {}
        self.accumulated_results: List[Dict[str, Any]] = []
    
    async def process_text_suggestions(
        self, 
        suggestions: List[str], 
        user_input: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        处理多个文本建议，执行完整的诊断流程
        
        Args:
            suggestions: 文本建议列表
            user_input: 用户原始输入
            context: 初始上下文信息
            
        Returns:
            执行结果汇总
        """
        logger.info(f"开始处理{len(suggestions)}个文本建议")
        
        # 初始化上下文
        self.context_data.update(context or {})
        self.context_data["user_input"] = user_input
        self.context_data["start_time"] = datetime.now()
        
        execution_summary = {
            "session_id": f"session_{int(datetime.now().timestamp())}",
            "total_suggestions": len(suggestions),
            "completed_steps": 0,
            "failed_steps": 0,
            "execution_time": 0,
            "overall_status": "running",
            "steps": [],
            "final_results": {},
            "recommendations": []
        }
        
        start_time = asyncio.get_event_loop().time()
        
        async with HTTPClient(self.config.network_manager_base_url) as http_client:
            for i, suggestion in enumerate(suggestions, 1):
                try:
                    logger.info(f"执行第{i}步: {suggestion[:50]}...")
                    
                    step_result = await self._execute_single_step(
                        step_id=f"step_{i}",
                        text_suggestion=suggestion,
                        http_client=http_client
                    )
                    
                    execution_summary["steps"].append(step_result)
                    
                    if step_result["status"] == "completed":
                        execution_summary["completed_steps"] += 1
                        logger.info(f"✅ 第{i}步执行成功")
                    else:
                        execution_summary["failed_steps"] += 1
                        logger.warning(f"❌ 第{i}步执行失败: {step_result.get('error', '未知错误')}")
                        
                        # 根据配置决定是否继续执行
                        if not self.config.enable_cascading:
                            break
                
                except Exception as e:
                    logger.error(f"第{i}步执行异常: {e}")
                    execution_summary["failed_steps"] += 1
                    execution_summary["steps"].append({
                        "step_id": f"step_{i}",
                        "suggestion": suggestion,
                        "status": "failed",
                        "error": str(e)
                    })
        
        # 计算总执行时间
        execution_summary["execution_time"] = asyncio.get_event_loop().time() - start_time
        
        # 确定总体状态
        if execution_summary["failed_steps"] == 0:
            execution_summary["overall_status"] = "success"
        elif execution_summary["completed_steps"] > 0:
            execution_summary["overall_status"] = "partial_success"
        else:
            execution_summary["overall_status"] = "failed"
        
        # 生成最终结果和建议
        execution_summary["final_results"] = self._generate_final_results()
        execution_summary["recommendations"] = self._generate_recommendations()
        
        logger.info(f"处理完成: {execution_summary['completed_steps']}/{execution_summary['total_suggestions']} 步骤成功")
        
        return execution_summary
    
    async def _execute_single_step(
        self, 
        step_id: str, 
        text_suggestion: str, 
        http_client: HTTPClient
    ) -> Dict[str, Any]:
        """执行单个步骤"""
        
        step_start_time = asyncio.get_event_loop().time()
        
        step_result = {
            "step_id": step_id,
            "suggestion": text_suggestion,
            "status": "pending",
            "operation_type": None,
            "api_call": None,
            "execution_result": None,
            "parsed_result": None,
            "execution_time": 0,
            "error": None
        }
        
        try:
            # 1. 文本分析和接口推理
            logger.debug(f"[{step_id}] 开始文本分析...")
            api_config = self.inference_agent.process_text_suggestion(
                text_suggestion,
                self.context_data.get("user_input", ""),
                self.context_data,
                self.accumulated_results
            )
            
            step_result["operation_type"] = api_config["operation_type"]
            step_result["api_call"] = api_config["api_call"]
            
            logger.debug(f"[{step_id}] 推理结果: {api_config['operation_type']}")
            
            # 2. 执行API调用
            logger.debug(f"[{step_id}] 执行API调用...")
            api_response = await http_client.execute_api_call(
                api_config["api_call"]["method"],
                api_config["api_call"]["endpoint"],
                api_config["api_call"]["parameters"]
            )
            
            step_result["execution_result"] = api_response
            logger.debug(f"[{step_id}] API响应: {api_response.get('code', 'N/A')}")
            
            # 3. 结果解析
            logger.debug(f"[{step_id}] 解析响应...")
            parsed_result = self.response_parser.parse_response(
                api_config["operation_type"],
                api_response,
                api_config["api_call"]["parameters"]
            )
            
            step_result["parsed_result"] = {
                "status": parsed_result.status.value,
                "business_message": parsed_result.business_message,
                "key_data": parsed_result.key_data,
                "next_step_params": parsed_result.next_step_params,
                "suggestions": parsed_result.suggestions
            }
            
            # 4. 更新累积结果（用于后续步骤的参数生成）
            self.accumulated_results.append(parsed_result.key_data)
            self.context_data.update(parsed_result.next_step_params)
            
            # 5. 创建执行步骤记录
            execution_step = ExecutionStep(
                step_id=step_id,
                text_suggestion=text_suggestion,
                operation_type=api_config["operation_type"],
                api_config=api_config,
                execution_result=api_response,
                parsed_result=parsed_result,
                status="completed"
            )
            
            self.execution_history.append(execution_step)
            
            step_result["status"] = "completed"
            logger.debug(f"[{step_id}] 步骤完成: {parsed_result.business_message}")
        
        except Exception as e:
            step_result["status"] = "failed"
            step_result["error"] = str(e)
            logger.error(f"[{step_id}] 执行失败: {e}")
        
        finally:
            step_result["execution_time"] = asyncio.get_event_loop().time() - step_start_time
        
        return step_result
    
    def _generate_final_results(self) -> Dict[str, Any]:
        """生成最终结果汇总"""
        if not self.execution_history:
            return {}
        
        # 收集所有关键数据
        all_key_data = {}
        for step in self.execution_history:
            if step.parsed_result and step.parsed_result.key_data:
                all_key_data.update(step.parsed_result.key_data)
        
        # 生成诊断结论
        successful_operations = [s for s in self.execution_history if s.status == "completed"]
        failed_operations = [s for s in self.execution_history if s.status == "failed"]
        
        diagnosis_conclusion = self._generate_diagnosis_conclusion(successful_operations, failed_operations)
        
        return {
            "key_findings": all_key_data,
            "diagnosis_conclusion": diagnosis_conclusion,
            "execution_statistics": {
                "total_steps": len(self.execution_history),
                "successful_steps": len(successful_operations),
                "failed_steps": len(failed_operations)
            }
        }
    
    def _generate_diagnosis_conclusion(self, successful_ops: List[ExecutionStep], 
                                     failed_ops: List[ExecutionStep]) -> str:
        """生成诊断结论"""
        
        if not successful_ops:
            return "诊断过程中未能成功执行任何检查步骤，建议检查系统配置和网络连接。"
        
        # 基于成功执行的操作类型生成结论
        operation_types = [op.operation_type for op in successful_ops]
        
        conclusion_parts = []
        
        if "dns_resolve" in operation_types:
            dns_step = next(op for op in successful_ops if op.operation_type == "dns_resolve")
            if dns_step.parsed_result.status == ResponseStatus.SUCCESS:
                conclusion_parts.append("DNS解析正常")
            else:
                conclusion_parts.append("DNS解析存在问题")
        
        if "connectivity_test" in operation_types:
            ping_step = next(op for op in successful_ops if op.operation_type == "connectivity_test")
            connectivity_status = ping_step.parsed_result.key_data.get("connectivity_status", "unknown")
            if connectivity_status == "fully_reachable":
                conclusion_parts.append("网络连通性正常")
            elif connectivity_status in ["reachable_with_loss", "barely_reachable"]:
                conclusion_parts.append("网络连通性存在问题")
            else:
                conclusion_parts.append("网络连接失败")
        
        if "http_check" in operation_types:
            http_step = next(op for op in successful_ops if op.operation_type == "http_check")
            availability = http_step.parsed_result.key_data.get("availability_status", "unknown")
            if availability == "available":
                conclusion_parts.append("Web服务正常")
            else:
                conclusion_parts.append("Web服务不可用")
        
        if "device_status" in operation_types:
            device_step = next(op for op in successful_ops if op.operation_type == "device_status")
            health_score = device_step.parsed_result.key_data.get("health_score", 0)
            if health_score >= 80:
                conclusion_parts.append("设备状态良好")
            elif health_score >= 60:
                conclusion_parts.append("设备状态一般")
            else:
                conclusion_parts.append("设备状态异常")
        
        base_conclusion = "，".join(conclusion_parts)
        
        if failed_ops:
            return f"{base_conclusion}。检查过程中有{len(failed_ops)}个步骤执行失败，建议进一步排查。"
        else:
            return f"{base_conclusion}。所有检查步骤执行成功。"
    
    def _generate_recommendations(self) -> List[str]:
        """生成后续建议"""
        recommendations = []
        
        # 从所有解析结果中收集建议
        for step in self.execution_history:
            if step.parsed_result and step.parsed_result.suggestions:
                recommendations.extend(step.parsed_result.suggestions)
        
        # 去重并排序
        unique_recommendations = list(set(recommendations))
        
        # 如果没有具体建议，提供通用建议
        if not unique_recommendations:
            unique_recommendations = [
                "建议定期监控系统状态",
                "如问题持续存在，请联系技术支持"
            ]
        
        return unique_recommendations
    
    def get_execution_context(self) -> Dict[str, Any]:
        """获取当前执行上下文"""
        return {
            "context_data": self.context_data.copy(),
            "accumulated_results": self.accumulated_results.copy(),
            "execution_history_count": len(self.execution_history)
        }
    
    def clear_execution_context(self):
        """清除执行上下文"""
        self.execution_history.clear()
        self.context_data.clear()
        self.accumulated_results.clear()
        self.inference_agent.clear_context()


# 便捷的工厂函数
def create_coordinator(network_manager_url: str = "http://localhost:8003") -> TextToInterfaceCoordinator:
    """创建协调器实例"""
    config = CoordinatorConfig(network_manager_base_url=network_manager_url)
    return TextToInterfaceCoordinator(config)


# 使用示例
async def demo_usage():
    """演示如何使用协调器"""
    
    # 创建协调器
    coordinator = create_coordinator()
    
    # 定义诊断场景
    suggestions = [
        "查询网站域名的DNS解析记录，确认域名是否能正确解析到IP地址",
        "测试与网站服务器的网络连通性，检查数据包传输情况",
        "验证网站的HTTP服务是否正常响应，检查Web服务器状态"
    ]
    
    user_input = "我的网站www.example.com无法访问"
    
    # 执行诊断流程
    try:
        result = await coordinator.process_text_suggestions(
            suggestions, 
            user_input,
            context={"priority": "high", "reported_by": "user"}
        )
        
        print("=== 诊断结果 ===")
        print(f"总体状态: {result['overall_status']}")
        print(f"完成步骤: {result['completed_steps']}/{result['total_suggestions']}")
        print(f"执行时间: {result['execution_time']:.2f}秒")
        print(f"诊断结论: {result['final_results']['diagnosis_conclusion']}")
        print(f"建议: {', '.join(result['recommendations'])}")
        
        return result
    
    except Exception as e:
        print(f"诊断执行失败: {e}")
        return None


if __name__ == "__main__":
    asyncio.run(demo_usage())