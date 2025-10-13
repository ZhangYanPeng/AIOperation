// 前端配置文件
// 所有环境变量配置都集中在这里，避免硬编码

export interface ApiConfig {
  baseURL: string;
  wsURL: string;
  timeout: number;
}

export interface AppConfig {
  api: ApiConfig;
  frontend: {
    port: number;
  };
}

// 从环境变量获取配置，提供默认值
const getConfig = (): AppConfig => {
  // 开发环境使用相对路径（通过proxy代理），生产环境使用绝对路径
  const isDevelopment = process.env.NODE_ENV === 'development';
  
  // API服务配置
  const apiBaseURL = isDevelopment 
    ? '/api/v1'  // 开发环境使用相对路径，通过package.json的proxy代理到后端
    : (process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1');
  
  const wsBaseURL = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/api/v1/ws';
  const apiTimeout = parseInt(process.env.REACT_APP_API_TIMEOUT || '300000'); // 默认5分钟
  
  // 前端配置
  const frontendPort = parseInt(process.env.PORT || '3000');

  return {
    api: {
      baseURL: apiBaseURL,
      wsURL: wsBaseURL,
      timeout: apiTimeout,
    },
    frontend: {
      port: frontendPort,
    },
  };
};

// 导出配置实例
export const config = getConfig();

// 导出便捷方法
export const getApiBaseURL = () => config.api.baseURL;
export const getWebSocketURL = () => config.api.wsURL;
export const getApiTimeout = () => config.api.timeout;

// 开发环境下打印配置信息
if (process.env.NODE_ENV === 'development') {
  console.log('🔧 前端配置信息:');
  console.log('  - API基础URL:', config.api.baseURL);
  console.log('  - WebSocket URL:', config.api.wsURL);
  console.log('  - API超时时间:', config.api.timeout, 'ms');
  console.log('  - 前端端口:', config.frontend.port);
}