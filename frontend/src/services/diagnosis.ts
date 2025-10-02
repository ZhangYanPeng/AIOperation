import api from './api';

export interface DiagnosisSession {
  id: string;
  problem_description: string;
  status: string;
  initial_context?: any;
  summary?: string;
  solution_steps?: any[];
  created_at: string;
  updated_at: string;
}

export interface SessionMessage {
  id: string;
  session_id: string;
  message_type: string;
  content: string;
  metadata?: any;
  token_count?: number;
  model_name?: string;
  created_at: string;
}

export interface CreateSessionRequest {
  problem_description: string;
  initial_context?: any;
}

export interface StreamChatRequest {
  message: string;
  message_type?: string;
  context?: any;
}

export interface ExecutionFeedbackRequest {
  step_id: string;
  execution_type: string;
  execution_result: any;
}

export const diagnosisService = {
  // 获取会话列表
  async getSessions(page = 1, size = 20, status?: string) {
    const params = new URLSearchParams({
      page: page.toString(),
      size: size.toString(),
    });
    
    if (status) {
      params.append('status', status);
    }
    
    const response = await api.get(`/diagnosis/sessions?${params}`);
    return response.data.data;
  },

  // 创建新会话
  async createSession(data: CreateSessionRequest): Promise<DiagnosisSession> {
    const response = await api.post('/diagnosis/sessions', data);
    return response.data.data;
  },

  // 获取会话详情
  async getSession(sessionId: string) {
    const response = await api.get(`/diagnosis/sessions/${sessionId}`);
    return response.data.data;
  },

  // 流式聊天
  async streamChat(sessionId: string, data: StreamChatRequest) {
    // 返回一个EventSource用于接收流式数据
    const token = localStorage.getItem('access_token');
    const response = await fetch(`/api/v1/diagnosis/sessions/${sessionId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      throw new Error('Stream request failed');
    }

    return response;
  },

  // 提交执行反馈
  async submitFeedback(sessionId: string, feedback: ExecutionFeedbackRequest) {
    const response = await api.post(`/diagnosis/sessions/${sessionId}/feedback`, feedback);
    return response.data;
  },

  // WebSocket连接
  connectWebSocket(sessionId: string, onMessage: (data: any) => void): WebSocket {
    const token = localStorage.getItem('access_token');
    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/v1/ws/diagnosis/${sessionId}?token=${token}`;
    
    const ws = new WebSocket(wsUrl);
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data);
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    return ws;
  }
};