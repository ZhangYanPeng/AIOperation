import api from './api';

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: {
    id: string;
    username: string;
    email?: string;
    full_name?: string;
    role: string;
    is_active: boolean;
  };
}

export interface RegisterRequest {
  username: string;
  password: string;
  email?: string;
  full_name?: string;
}

export const authService = {
  // 登录
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const response = await api.post('/auth/login', credentials);
    const data = response.data; // 后端直接返回数据，不需要.data
    
    // 保存token
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);
    
    return data;
  },

  // 注册
  async register(userData: RegisterRequest) {
    const response = await api.post('/auth/register', userData);
    return response.data; // 后端直接返回数据
  },

  // 获取当前用户信息
  async getCurrentUser() {
    const response = await api.get('/auth/me');
    return response.data; // 后端直接返回数据
  },

  // 登出
  logout() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  },

  // 检查是否已登录
  isAuthenticated(): boolean {
    return !!localStorage.getItem('access_token');
  },

  // 获取token
  getToken(): string | null {
    return localStorage.getItem('access_token');
  }
};