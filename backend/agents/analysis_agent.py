"""
分析智能体
负责数据分析和模式识别
"""
from typing import Dict, List, Any, Optional, Tuple
import json
import re
import statistics
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask, MessagePriority
from app.core.logging import get_logger

logger = get_logger(__name__)


class AnalysisAgent(BaseAgent):
    """分析智能体"""
    
    def __init__(self):
        super().__init__(
            agent_id="analysis_agent",
            role=AgentRole.ANALYSIS,
            name="数据分析专家",
            description="专业的数据分析和模式识别专家"
        )
        
        # 注册消息处理器
        self.register_message_handler("data_analysis", self._handle_data_analysis)
        self.register_message_handler("log_analysis", self._handle_log_analysis)
        self.register_message_handler("pattern_detection", self._handle_pattern_detection)
        self.register_message_handler("trend_analysis", self._handle_trend_analysis)
        self.register_message_handler("problem_classification", self._handle_problem_classification)
        
        # 注册任务处理器
        self.register_task_processor("analyze_logs", self._analyze_logs_task)
        self.register_task_processor("detect_anomalies", self._detect_anomalies_task)
        self.register_task_processor("generate_insights", self._generate_insights_task)
        self.register_task_processor("performance_analysis", self._performance_analysis_task)
    
    async def process_message(self, message: AgentMessage) -> AgentMessage:
        """处理消息"""
        await self.receive_message(message)
        
        if message.message_type == "data_analysis":
            return await self._handle_data_analysis(message)
        elif message.message_type == "log_analysis":
            return await self._handle_log_analysis(message)
        elif message.message_type == "pattern_detection":
            return await self._handle_pattern_detection(message)
        elif message.message_type == "trend_analysis":
            return await self._handle_trend_analysis(message)
        elif message.message_type == "problem_classification":
            return await self._handle_problem_classification(message)
        else:
            response_content = "正在进行数据分析..."
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="analysis_response"
            )
    
    async def execute_task(self, task: AgentTask) -> Dict[str, Any]:
        """执行任务"""
        task_name = task.name
        
        if task_name == "analyze_logs":
            return await self._analyze_logs_task(task)
        elif task_name == "detect_anomalies":
            return await self._detect_anomalies_task(task)
        elif task_name == "generate_insights":
            return await self._generate_insights_task(task)
        elif task_name == "performance_analysis":
            return await self._performance_analysis_task(task)
        else:
            raise ValueError(f"Unknown task: {task_name}")
    
    async def _handle_data_analysis(self, message: AgentMessage) -> AgentMessage:
        """处理数据分析请求"""
        data = message.metadata.get("data", [])
        analysis_type = message.metadata.get("analysis_type", "general")
        context = message.metadata.get("context", {})
        
        try:
            analysis_result = await self._perform_data_analysis(data, analysis_type, context)
            
            response_content = self._format_analysis_result(analysis_result)
            response_metadata = {
                "analysis_result": analysis_result,
                "analysis_type": analysis_type,
                "data_points": len(data)
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="analysis_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Data analysis failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"数据分析失败: {str(e)}",
                message_type="analysis_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_log_analysis(self, message: AgentMessage) -> AgentMessage:
        """处理日志分析请求"""
        logs = message.metadata.get("logs", [])
        log_type = message.metadata.get("log_type", "system")
        time_range = message.metadata.get("time_range", {})
        
        try:
            log_analysis = await self._analyze_logs(logs, log_type, time_range)
            
            response_content = self._format_log_analysis(log_analysis)
            response_metadata = {
                "log_analysis": log_analysis,
                "log_count": len(logs),
                "log_type": log_type
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="log_analysis_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Log analysis failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"日志分析失败: {str(e)}",
                message_type="log_analysis_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_pattern_detection(self, message: AgentMessage) -> AgentMessage:
        """处理模式检测请求"""
        data_series = message.metadata.get("data_series", [])
        pattern_type = message.metadata.get("pattern_type", "anomaly")
        
        try:
            patterns = await self._detect_patterns(data_series, pattern_type)
            
            response_content = f"检测到 {len(patterns)} 个模式"
            response_metadata = {
                "patterns": patterns,
                "pattern_type": pattern_type,
                "data_points": len(data_series)
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="pattern_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Pattern detection failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"模式检测失败: {str(e)}",
                message_type="pattern_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_trend_analysis(self, message: AgentMessage) -> AgentMessage:
        """处理趋势分析请求"""
        time_series = message.metadata.get("time_series", [])
        metric_name = message.metadata.get("metric_name", "unknown")
        
        try:
            trend_analysis = await self._analyze_trends(time_series, metric_name)
            
            response_content = f"{metric_name}趋势分析完成"
            response_metadata = {
                "trend_analysis": trend_analysis,
                "metric_name": metric_name,
                "data_points": len(time_series)
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="trend_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Trend analysis failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"趋势分析失败: {str(e)}",
                message_type="trend_response",
                metadata={"error": str(e)}
            )
    
    async def _handle_problem_classification(self, message: AgentMessage) -> AgentMessage:
        """处理问题分类请求"""
        problem_description = message.content
        context = message.metadata.get("context", {})
        
        logger.info(
            "📋 [分析智能体] 处理问题分类请求",
            problem_preview=problem_description[:100] if len(problem_description) > 100 else problem_description,
            session_id=context.get("session_id")
        )
        
        try:
            # 首先从分类知识库检索相关分类规则
            classification_knowledge = await self._retrieve_classification_knowledge(problem_description)
            
            # 初始化LLM服务
            from app.services.llm.llm_service import get_llm_service
            llm_service = get_llm_service()
            
            # 调用LLM服务进行问题分类
            classification_result = await llm_service.classify_problem(
                problem_description=problem_description
            )
            
            response_content = f"问题分类结果：{classification_result.get('diagnosis_type', 'unknown')}"
            response_metadata = {
                "classification_result": classification_result,
                "diagnosis_type": classification_result.get("diagnosis_type"),
                "parameters": classification_result.get("parameters", {}),
                "confidence": classification_result.get("confidence", 0.5),
                "knowledge_sources": [doc.get("title", "") for doc in classification_knowledge] if classification_knowledge else [],
                "knowledge_count": len(classification_knowledge) if classification_knowledge else 0
            }
            
            return await self.send_message(
                receiver=message.sender,
                content=response_content,
                message_type="classification_response",
                metadata=response_metadata
            )
            
        except Exception as e:
            logger.error("Problem classification failed", error=str(e))
            return await self.send_message(
                receiver=message.sender,
                content=f"问题分类失败: {str(e)}",
                message_type="classification_response",
                metadata={"error": str(e)}
            )
    
    async def _perform_data_analysis(self, data: List[Dict], analysis_type: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行数据分析"""
        if not data:
            return {"error": "No data provided"}
        
        result = {
            "analysis_type": analysis_type,
            "summary": {},
            "insights": [],
            "recommendations": []
        }
        
        if analysis_type == "network_performance":
            result = await self._analyze_network_performance(data)
        elif analysis_type == "system_health":
            result = await self._analyze_system_health(data)
        elif analysis_type == "error_patterns":
            result = await self._analyze_error_patterns(data)
        else:
            result = await self._analyze_general_data(data)
        
        return result
    
    async def _analyze_network_performance(self, data: List[Dict]) -> Dict[str, Any]:
        """分析网络性能数据"""
        latencies = []
        packet_losses = []
        throughputs = []
        
        for item in data:
            if "latency" in item:
                latencies.append(float(item["latency"]))
            if "packet_loss" in item:
                packet_losses.append(float(item["packet_loss"]))
            if "throughput" in item:
                throughputs.append(float(item["throughput"]))
        
        analysis = {
            "analysis_type": "network_performance",
            "summary": {
                "total_measurements": len(data),
                "avg_latency": statistics.mean(latencies) if latencies else 0,
                "max_latency": max(latencies) if latencies else 0,
                "avg_packet_loss": statistics.mean(packet_losses) if packet_losses else 0,
                "avg_throughput": statistics.mean(throughputs) if throughputs else 0
            },
            "insights": [],
            "recommendations": []
        }
        
        # 生成洞察
        if latencies:
            avg_latency = analysis["summary"]["avg_latency"]
            if avg_latency > 100:
                analysis["insights"].append("网络延迟较高，可能影响用户体验")
                analysis["recommendations"].append("检查网络路径和设备配置")
        
        if packet_losses:
            avg_loss = analysis["summary"]["avg_packet_loss"]
            if avg_loss > 1:
                analysis["insights"].append("存在明显的数据包丢失")
                analysis["recommendations"].append("检查网络设备和链路质量")
        
        return analysis
    
    async def _analyze_system_health(self, data: List[Dict]) -> Dict[str, Any]:
        """分析系统健康数据"""
        cpu_usages = []
        memory_usages = []
        disk_usages = []
        
        for item in data:
            if "cpu_usage" in item:
                cpu_usages.append(float(item["cpu_usage"]))
            if "memory_usage" in item:
                memory_usages.append(float(item["memory_usage"]))
            if "disk_usage" in item:
                disk_usages.append(float(item["disk_usage"]))
        
        analysis = {
            "analysis_type": "system_health",
            "summary": {
                "measurements": len(data),
                "avg_cpu": statistics.mean(cpu_usages) if cpu_usages else 0,
                "max_cpu": max(cpu_usages) if cpu_usages else 0,
                "avg_memory": statistics.mean(memory_usages) if memory_usages else 0,
                "max_memory": max(memory_usages) if memory_usages else 0,
                "avg_disk": statistics.mean(disk_usages) if disk_usages else 0
            },
            "insights": [],
            "recommendations": []
        }
        
        # 生成洞察和建议
        if cpu_usages and max(cpu_usages) > 80:
            analysis["insights"].append("CPU使用率过高")
            analysis["recommendations"].append("检查高CPU占用进程，考虑优化或扩容")
        
        if memory_usages and max(memory_usages) > 85:
            analysis["insights"].append("内存使用率接近阈值")
            analysis["recommendations"].append("监控内存泄漏，考虑增加内存容量")
        
        return analysis
    
    async def _analyze_error_patterns(self, data: List[Dict]) -> Dict[str, Any]:
        """分析错误模式"""
        error_types = {}
        error_times = []
        
        for item in data:
            error_type = item.get("error_type", "unknown")
            error_time = item.get("timestamp")
            
            if error_type not in error_types:
                error_types[error_type] = 0
            error_types[error_type] += 1
            
            if error_time:
                error_times.append(error_time)
        
        # 找出最常见的错误类型
        most_common_error = max(error_types.items(), key=lambda x: x[1]) if error_types else ("none", 0)
        
        analysis = {
            "analysis_type": "error_patterns",
            "summary": {
                "total_errors": len(data),
                "unique_error_types": len(error_types),
                "most_common_error": most_common_error[0],
                "most_common_count": most_common_error[1],
                "error_distribution": error_types
            },
            "insights": [],
            "recommendations": []
        }
        
        # 生成洞察
        if most_common_error[1] > len(data) * 0.5:
            analysis["insights"].append(f"错误主要集中在 '{most_common_error[0]}' 类型")
            analysis["recommendations"].append(f"重点关注和修复 '{most_common_error[0]}' 相关问题")
        
        return analysis
    
    async def _analyze_general_data(self, data: List[Dict]) -> Dict[str, Any]:
        """通用数据分析"""
        numeric_fields = {}
        
        # 提取数值字段
        for item in data:
            for key, value in item.items():
                if isinstance(value, (int, float)):
                    if key not in numeric_fields:
                        numeric_fields[key] = []
                    numeric_fields[key].append(value)
        
        field_stats = {}
        for field, values in numeric_fields.items():
            if values:
                field_stats[field] = {
                    "count": len(values),
                    "mean": statistics.mean(values),
                    "median": statistics.median(values),
                    "min": min(values),
                    "max": max(values),
                    "std_dev": statistics.stdev(values) if len(values) > 1 else 0
                }
        
        return {
            "analysis_type": "general",
            "summary": {
                "total_records": len(data),
                "numeric_fields": len(numeric_fields),
                "field_statistics": field_stats
            },
            "insights": [f"数据包含 {len(data)} 条记录和 {len(numeric_fields)} 个数值字段"],
            "recommendations": ["建议进一步指定分析类型以获得更详细的洞察"]
        }
    
    async def _analyze_logs(self, logs: List[str], log_type: str, time_range: Dict) -> Dict[str, Any]:
        """分析日志数据"""
        log_levels = {"ERROR": 0, "WARN": 0, "INFO": 0, "DEBUG": 0}
        error_patterns = {}
        timestamps = []
        
        for log in logs:
            # 提取日志级别
            for level in log_levels.keys():
                if level in log.upper():
                    log_levels[level] += 1
                    break
            
            # 提取错误模式
            if "ERROR" in log.upper() or "EXCEPTION" in log.upper():
                # 简单的错误模式提取
                error_match = re.search(r'(Exception|Error): (.+)', log)
                if error_match:
                    error_type = error_match.group(2).split()[0]
                    if error_type not in error_patterns:
                        error_patterns[error_type] = 0
                    error_patterns[error_type] += 1
        
        analysis = {
            "log_type": log_type,
            "summary": {
                "total_logs": len(logs),
                "log_levels": log_levels,
                "error_rate": (log_levels["ERROR"] / len(logs) * 100) if logs else 0,
                "warning_rate": (log_levels["WARN"] / len(logs) * 100) if logs else 0
            },
            "error_patterns": error_patterns,
            "insights": [],
            "recommendations": []
        }
        
        # 生成洞察
        if analysis["summary"]["error_rate"] > 5:
            analysis["insights"].append("错误率较高，需要关注")
            analysis["recommendations"].append("重点分析错误日志，找出根本原因")
        
        if error_patterns:
            most_common = max(error_patterns.items(), key=lambda x: x[1])
            analysis["insights"].append(f"最常见的错误类型: {most_common[0]}")
        
        return analysis
    
    async def _detect_patterns(self, data_series: List[float], pattern_type: str) -> List[Dict[str, Any]]:
        """检测数据模式"""
        patterns = []
        
        if pattern_type == "anomaly":
            patterns = await self._detect_anomalies(data_series)
        elif pattern_type == "trend":
            patterns = await self._detect_trends(data_series)
        elif pattern_type == "seasonal":
            patterns = await self._detect_seasonal_patterns(data_series)
        
        return patterns
    
    async def _detect_anomalies(self, data_series: List[float]) -> List[Dict[str, Any]]:
        """检测异常值"""
        if len(data_series) < 3:
            return []
        
        mean = statistics.mean(data_series)
        std_dev = statistics.stdev(data_series)
        threshold = 2 * std_dev
        
        anomalies = []
        for i, value in enumerate(data_series):
            if abs(value - mean) > threshold:
                anomalies.append({
                    "index": i,
                    "value": value,
                    "deviation": abs(value - mean),
                    "severity": "high" if abs(value - mean) > 3 * std_dev else "medium"
                })
        
        return anomalies
    
    async def _detect_trends(self, data_series: List[float]) -> List[Dict[str, Any]]:
        """检测趋势"""
        if len(data_series) < 5:
            return []
        
        # 简单的趋势检测
        window_size = min(5, len(data_series) // 2)
        trends = []
        
        for i in range(len(data_series) - window_size + 1):
            window = data_series[i:i + window_size]
            
            # 计算线性趋势
            x = list(range(window_size))
            y = window
            
            # 简单线性回归
            n = len(x)
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xy = sum(x[i] * y[i] for i in range(n))
            sum_x2 = sum(x[i] ** 2 for i in range(n))
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2) if (n * sum_x2 - sum_x ** 2) != 0 else 0
            
            if abs(slope) > 0.1:  # 阈值
                trend_type = "increasing" if slope > 0 else "decreasing"
                trends.append({
                    "start_index": i,
                    "end_index": i + window_size - 1,
                    "trend_type": trend_type,
                    "slope": slope,
                    "strength": abs(slope)
                })
        
        return trends
    
    async def _detect_seasonal_patterns(self, data_series: List[float]) -> List[Dict[str, Any]]:
        """检测季节性模式"""
        # 简化的季节性检测
        patterns = []
        
        if len(data_series) < 12:  # 需要足够的数据点
            return patterns
        
        # 检查是否有周期性
        for period in [7, 24, 30]:  # 周、日、月周期
            if len(data_series) >= period * 2:
                correlation = await self._calculate_autocorrelation(data_series, period)
                if correlation > 0.7:
                    patterns.append({
                        "pattern_type": "seasonal",
                        "period": period,
                        "correlation": correlation,
                        "description": f"检测到 {period} 点周期性模式"
                    })
        
        return patterns
    
    async def _calculate_autocorrelation(self, data: List[float], lag: int) -> float:
        """计算自相关性"""
        if len(data) <= lag:
            return 0
        
        n = len(data) - lag
        x1 = data[:-lag] if lag > 0 else data
        x2 = data[lag:]
        
        mean1 = statistics.mean(x1)
        mean2 = statistics.mean(x2)
        
        numerator = sum((x1[i] - mean1) * (x2[i] - mean2) for i in range(n))
        
        var1 = sum((x - mean1) ** 2 for x in x1)
        var2 = sum((x - mean2) ** 2 for x in x2)
        
        denominator = (var1 * var2) ** 0.5
        
        return numerator / denominator if denominator != 0 else 0
    
    async def _analyze_trends(self, time_series: List[Dict], metric_name: str) -> Dict[str, Any]:
        """分析时间序列趋势"""
        if not time_series:
            return {"error": "No time series data provided"}
        
        values = [item.get("value", 0) for item in time_series]
        timestamps = [item.get("timestamp") for item in time_series]
        
        # 基本统计
        trend_analysis = {
            "metric_name": metric_name,
            "data_points": len(values),
            "time_range": {
                "start": min(timestamps) if timestamps else None,
                "end": max(timestamps) if timestamps else None
            },
            "statistics": {
                "min": min(values) if values else 0,
                "max": max(values) if values else 0,
                "mean": statistics.mean(values) if values else 0,
                "median": statistics.median(values) if values else 0
            },
            "trend_direction": "stable",
            "trend_strength": 0,
            "anomalies": [],
            "insights": []
        }
        
        # 趋势方向分析
        if len(values) >= 2:
            first_half = values[:len(values)//2]
            second_half = values[len(values)//2:]
            
            first_avg = statistics.mean(first_half)
            second_avg = statistics.mean(second_half)
            
            change_rate = (second_avg - first_avg) / first_avg if first_avg != 0 else 0
            
            if change_rate > 0.1:
                trend_analysis["trend_direction"] = "increasing"
                trend_analysis["trend_strength"] = change_rate
            elif change_rate < -0.1:
                trend_analysis["trend_direction"] = "decreasing"
                trend_analysis["trend_strength"] = abs(change_rate)
        
        # 异常检测
        if len(values) >= 3:
            anomalies = await self._detect_anomalies(values)
            trend_analysis["anomalies"] = anomalies
        
        # 生成洞察
        if trend_analysis["trend_direction"] != "stable":
            direction = trend_analysis["trend_direction"]
            strength = trend_analysis["trend_strength"]
            trend_analysis["insights"].append(f"{metric_name} 呈现 {direction} 趋势，变化幅度为 {strength:.2%}")
        
        if trend_analysis["anomalies"]:
            trend_analysis["insights"].append(f"检测到 {len(trend_analysis['anomalies'])} 个异常点")
        
        return trend_analysis
    
    def _format_analysis_result(self, result: Dict[str, Any]) -> str:
        """格式化分析结果"""
        if "error" in result:
            return f"分析出错: {result['error']}"
        
        formatted = f"数据分析结果 ({result.get('analysis_type', 'unknown')}):\n\n"
        
        # 摘要信息
        if "summary" in result:
            formatted += "摘要信息:\n"
            for key, value in result["summary"].items():
                formatted += f"  {key}: {value}\n"
            formatted += "\n"
        
        # 洞察
        if result.get("insights"):
            formatted += "关键洞察:\n"
            for insight in result["insights"]:
                formatted += f"  • {insight}\n"
            formatted += "\n"
        
        # 建议
        if result.get("recommendations"):
            formatted += "建议措施:\n"
            for rec in result["recommendations"]:
                formatted += f"  • {rec}\n"
        
        return formatted
    
    def _format_log_analysis(self, analysis: Dict[str, Any]) -> str:
        """格式化日志分析结果"""
        formatted = f"日志分析结果 ({analysis.get('log_type', 'unknown')}):\n\n"
        
        summary = analysis.get("summary", {})
        formatted += f"总日志数: {summary.get('total_logs', 0)}\n"
        formatted += f"错误率: {summary.get('error_rate', 0):.2f}%\n"
        formatted += f"警告率: {summary.get('warning_rate', 0):.2f}%\n\n"
        
        if analysis.get("error_patterns"):
            formatted += "错误模式:\n"
            for pattern, count in analysis["error_patterns"].items():
                formatted += f"  {pattern}: {count} 次\n"
            formatted += "\n"
        
        if analysis.get("insights"):
            formatted += "分析洞察:\n"
            for insight in analysis["insights"]:
                formatted += f"  • {insight}\n"
        
        return formatted
    
    # 任务处理器实现
    async def _analyze_logs_task(self, task: AgentTask) -> Dict[str, Any]:
        """日志分析任务"""
        input_data = task.input_data
        logs = input_data.get("logs", [])
        log_type = input_data.get("log_type", "system")
        time_range = input_data.get("time_range", {})
        
        return await self._analyze_logs(logs, log_type, time_range)
    
    async def _detect_anomalies_task(self, task: AgentTask) -> Dict[str, Any]:
        """异常检测任务"""
        input_data = task.input_data
        data_series = input_data.get("data_series", [])
        
        anomalies = await self._detect_anomalies(data_series)
        
        return {
            "anomalies": anomalies,
            "total_anomalies": len(anomalies),
            "data_points": len(data_series)
        }
    
    async def _generate_insights_task(self, task: AgentTask) -> Dict[str, Any]:
        """生成洞察任务"""
        input_data = task.input_data
        analysis_results = input_data.get("analysis_results", [])
        
        insights = []
        recommendations = []
        
        for result in analysis_results:
            if isinstance(result, dict):
                insights.extend(result.get("insights", []))
                recommendations.extend(result.get("recommendations", []))
        
        return {
            "insights": insights,
            "recommendations": recommendations,
            "insight_count": len(insights),
            "recommendation_count": len(recommendations)
        }
    
    async def _performance_analysis_task(self, task: AgentTask) -> Dict[str, Any]:
        """性能分析任务"""
        input_data = task.input_data
        metrics = input_data.get("metrics", {})
        
        performance_summary = {
            "overall_health": "good",
            "critical_metrics": [],
            "performance_score": 85
        }
        
        # 分析各项指标
        for metric_name, values in metrics.items():
            if not values:
                continue
                
            avg_value = statistics.mean(values)
            max_value = max(values)
            
            # 根据指标类型判断是否异常
            if "cpu" in metric_name.lower() and max_value > 80:
                performance_summary["critical_metrics"].append({
                    "metric": metric_name,
                    "value": max_value,
                    "threshold": 80,
                    "status": "critical"
                })
                performance_summary["performance_score"] -= 10
            elif "memory" in metric_name.lower() and max_value > 85:
                performance_summary["critical_metrics"].append({
                    "metric": metric_name,
                    "value": max_value,
                    "threshold": 85,
                    "status": "warning"
                })
                performance_summary["performance_score"] -= 5
        
        # 确定整体健康状态
        if performance_summary["performance_score"] < 60:
            performance_summary["overall_health"] = "poor"
        elif performance_summary["performance_score"] < 80:
            performance_summary["overall_health"] = "fair"
        
        return performance_summary

    async def _retrieve_classification_knowledge(self, problem_description: str) -> List[Dict[str, Any]]:
        """从分类知识库检索相关的分类规则"""
        try:
            # 检查是否有向量服务
            if not hasattr(self, 'vector_service') or not self.vector_service:
                try:
                    from app.services.vector.vector_service import get_vector_service
                    self.vector_service = await get_vector_service()
                except ImportError:
                    logger.warning("Vector service not available, skipping knowledge retrieval")
                    return []
            
            # 从分类知识库检索相关文档
            search_results = await self.vector_service.search(
                query=problem_description,
                top_k=3,  # 只检索前3个最相关的文档
                threshold=0.6,
                filters={"category": "classification_knowledge"}  # 只从分类知识库检索
            )
            
            logger.info(f"Retrieved {len(search_results)} classification knowledge documents for: {problem_description[:50]}")
            # 转换为字典格式，处理不同的返回类型
            if search_results:
                formatted_results = []
                for result in search_results:
                    if isinstance(result, dict):
                        formatted_results.append(result)
                    else:
                        # 假设 SearchResult 对象有 to_dict() 或类似的方法
                        if hasattr(result, 'to_dict'):
                            formatted_results.append(result.to_dict())
                        elif hasattr(result, '__dict__'):
                            formatted_results.append(result.__dict__)
                        else:
                            # 如果都没有，就转换为字符串表示
                            formatted_results.append({"content": str(result), "title": "Unknown"})
                return formatted_results
            else:
                return []
            
        except Exception as e:
            logger.error(f"Failed to retrieve classification knowledge: {e}")
            return []


import time