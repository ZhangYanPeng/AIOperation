import api from './api';

export interface DiagnosisSession {
  id?: string; // 新的后端格式
  session_id?: string; // 旧的后端格式
  problem_description?: string; // 新的后端格式
  problem_summary?: string; // 旧的后端格式
  status: string;
  initial_context?: any;
  initial_thoughts?: string; // 旧的后端格式
  summary?: string;
  solution_steps?: any[];
  next_steps?: any[]; // 旧的后端格式
  created_at?: string;
  updated_at?: string;
  last_activity?: string; // 旧的后窯格式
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

// 辅助函数：统一处理不同后端格式
function normalizeSession(session: any): DiagnosisSession {
  return {
    // 首先尝试新格式，然后回退到旧格式
    id: session.id || session.session_id,
    session_id: session.session_id || session.id,
    problem_description: session.problem_description || session.problem_summary,
    problem_summary: session.problem_summary || session.problem_description,
    status: session.status || 'unknown',
    initial_context: session.initial_context,
    initial_thoughts: session.initial_thoughts,
    summary: session.summary,
    solution_steps: session.solution_steps,
    next_steps: session.next_steps,
    created_at: session.created_at,
    updated_at: session.updated_at,
    last_activity: session.last_activity
  };
}

// 自动认证函数
async function ensureAuthentication(): Promise<string> {
  let token = localStorage.getItem('access_token');
  
  if (!token) {
    console.log('🚑 没有token，尝试创建默认用户并登录...');
    try {
      // 尝试注册一个默认用户
      const registerResponse = await fetch('http://localhost:8001/api/v1/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: 'admin',
          password: 'admin123',
          email: 'admin@example.com',
          full_name: 'Administrator'
        })
      });
      
      if (registerResponse.ok) {
        console.log('✅ 默认用户创建成功');
      } else {
        console.log('⚠️ 默认用户可能已存在');
      }
      
      // 尝试登录
      const loginResponse = await fetch('http://localhost:8001/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: 'admin',
          password: 'admin123'
        })
      });
      
      if (loginResponse.ok) {
        const loginData = await loginResponse.json();
        localStorage.setItem('access_token', loginData.access_token);
        localStorage.setItem('refresh_token', loginData.refresh_token);
        token = loginData.access_token;
        console.log('✅ 自动登录成功');
      } else {
        console.error('❌ 自动登录失败');
        throw new Error('请先登录系统');
      }
    } catch (error) {
      console.error('❌ 自动认证失败:', error);
      throw new Error('请先登录系统');
    }
  }
  if (!token) {
    throw new Error('无法获取访问令牌');
  }
  
  return token;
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
    const data = response.data;
    
    // 处理两种不同的响应格式
    if (data.sessions) {
      // 新格式: { sessions: [...], total: ..., page: ..., size: ... }
      return {
        sessions: data.sessions.map(normalizeSession),
        total: data.total,
        page: data.page,
        size: data.size
      };
    } else if (Array.isArray(data)) {
      // 旧格式: 直接返回数组
      return {
        sessions: data.map(normalizeSession),
        total: data.length,
        page: page,
        size: size
      };
    } else {
      // 未知格式
      console.warn('未知的会话列表响应格式:', data);
      return {
        sessions: [],
        total: 0,
        page: page,
        size: size
      };
    }
  },

  // 创建新会话
  async createSession(data: CreateSessionRequest): Promise<DiagnosisSession> {
    const response = await api.post('/diagnosis/sessions', data);
    const sessionData = response.data;
    
    // 统一处理不同的响应格式
    return normalizeSession(sessionData);
  },

  // 获取会话详情
  async getSession(sessionId: string) {
    try {
      console.log('🔍 请求会话详情，ID:', sessionId);
      const response = await api.get(`/diagnosis/sessions/${sessionId}`);
      console.log('📨 会话详情响应:', response.data);
      // 后端直接返回 DiagnosisSessionDetail，不需要嵌套 data
      return response.data;
    } catch (error: any) {
      console.error('❌ 获取会话详情失败:', error);
      // 提供更详细的错误信息
      if (error.response?.status === 404) {
        throw new Error('会话不存在或已被删除');
      } else if (error.response?.status === 401) {
        throw new Error('未授权访问，请重新登录');
      } else if (error.response?.status === 403) {
        throw new Error('没有权限访问此会话');
      } else {
        const errorMessage = error.response?.data?.detail || error.response?.data?.message || '获取会话详情失败';
        throw new Error(errorMessage);
      }
    }
  },

  // 流式聊天
  async streamChat(sessionId: string, data: StreamChatRequest) {
    console.log('🚀 streamChat方法被调用');
    console.log('🎯 sessionId:', sessionId);
    console.log('📦 data:', data);
    
    // 确保已认证
    const token = await ensureAuthentication();
    console.log('🔑 获取到token:', token ? '存在' : '不存在');
    
    const url = `http://localhost:8001/api/v1/diagnosis/sessions/${sessionId}/stream`;
    console.log('🔗 直接请求URL(绕过代理):', url);
    
    // 先测试基本连接
    console.log('🔍 正在测试基本连接...');
    try {
      const testResponse = await fetch('http://localhost:8001/api/v1/health', {
        method: 'GET',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      console.log('✅ 基本连接测试:', testResponse.status);
    } catch (testError) {
      console.error('❌ 基本连接失败:', testError);
    }
    
    const requestOptions = {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
      },
      body: JSON.stringify(data),
    };
    console.log('📝 请求选项:', requestOptions);
    
    console.log('⏳ 正在发送fetch请求...');
    let response: Response;
    try {
      response = await Promise.race([
        fetch(url, requestOptions),
        new Promise((_, reject) => 
          setTimeout(() => reject(new Error('请求超时 (5分钟)')), 300000)  // 增加到5分钟
        )
      ]) as Response;
      console.log('📨 fetch响应:', response);
      console.log('📊 响应状态:', response.status, response.statusText);
      console.log('📋 响应头:', Object.fromEntries(response.headers.entries()));
    } catch (fetchError: any) {
      console.error('❌ fetch请求失败:', fetchError);
      // 更详细的错误处理
      if (fetchError.message?.includes('ReadTimeout') || fetchError.message?.includes('timeout')) {
        throw new Error('服务器处理超时，请稍后重试');
      } else if (fetchError.message?.includes('Network')) {
        throw new Error('网络连接失败，请检查网络状态');
      } else {
        throw fetchError;
      }
    }

    if (!response.ok) {
      console.error('❌ 请求失败:', response.status, response.statusText);
      throw new Error('Stream request failed');
    }

    return response;
  },

  // 提交执行反馈
  async submitFeedback(sessionId: string, feedback: ExecutionFeedbackRequest) {
    const response = await api.post(`/diagnosis/sessions/${sessionId}/feedback`, feedback);
    return response.data;
  },

  // 测试诊断功能
  async testDiagnosis(sessionId: string, message: string) {
    const response = await api.post(`/diagnosis/sessions/${sessionId}/test`, {
      message: message,
      message_type: 'user',
      context: { timestamp: new Date().toISOString() }
    });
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