import axios, { AxiosResponse } from 'axios';
import { getApiBaseURL, getApiTimeout } from '../config';

// 创廾axios实例 - 使用统一配置
const api = axios.create({
  baseURL: getApiBaseURL(),
  timeout: getApiTimeout(),
});

// 简化的请求拦截器 - 不再处理认证
api.interceptors.request.use(
  (config) => {
    // 移除认证相关的逻辑，直接返回配置
    console.log('🚀 发送API请求:', config.method?.toUpperCase(), config.url);
    return config;
  },
  (error) => {
    console.error('❌ 请求拦截器错误:', error);
    return Promise.reject(error);
  }
);

// 简化的响应拦截器 - 不再处理401错误和token刷新
api.interceptors.response.use(
  (response: AxiosResponse) => {
    console.log('✅ API响应成功:', response.status, response.config.url);
    return response;
  },
  (error) => {
    console.error('❌ API响应错误:', error.response?.status, error.config?.url, error.message);
    return Promise.reject(error);
  }
);

export default api;