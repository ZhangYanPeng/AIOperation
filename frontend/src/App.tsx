import React, { useState, useEffect } from 'react';
import { Routes, Route } from 'react-router-dom';
import { Layout, message } from 'antd';
import Dashboard from './components/Dashboard';

const { Content } = Layout;

interface User {
  id: string;
  username: string;
  email?: string;
  full_name?: string;
  role: string;
  is_active: boolean;
}

const App: React.FC = () => {
  // 创建一个匿名用户，跳过认证流程
  const [user] = useState<User>({
    id: 'anonymous',
    username: '匿名用户',
    email: '',
    full_name: '匿名用户',
    role: 'user',
    is_active: true
  });
  const [loading, setLoading] = useState(false); // 不需要加载状态

  // 移除认证检查逻辑

  // 移除登录和登出处理函数，因为不再需要认证
  const handleLogout = () => {
    message.success('已退出登录');
    // 可以在这里添加其他清理逻辑，如清除本地缓存等
  };

  // 直接显示主页，不需要登录验证
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Content>
        <Routes>
          <Route 
            path="/*" 
            element={<Dashboard user={user} onLogout={handleLogout} />}
          />
        </Routes>
      </Content>
    </Layout>
  );
};

export default App;