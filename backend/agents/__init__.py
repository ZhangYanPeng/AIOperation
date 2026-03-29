"""
智能体模块
"""
from agents.base_agent import BaseAgent, AgentRole, AgentMessage, AgentTask
from agents.diagnosis_agent import DiagnosisAgent
from agents.coordinator import AgentCoordinator, get_agent_coordinator

__all__ = [
    "BaseAgent",
    "AgentRole", 
    "AgentMessage",
    "AgentTask",
    "DiagnosisAgent",
    "AgentCoordinator",
    "get_agent_coordinator"
]