import React, { useState, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout, message } from 'antd';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import { authService } from './services/auth';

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
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // 检查是否已登录
    const token = localStorage.getItem('access_token');
    if (token) {
      // 验证token并获取用户信息
      authService.getCurrentUser()
        .then((userData) => {
          setUser(userData);
        })
        .catch(() => {
          // token无效，清除本地存储
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
        })
        .finally(() => {
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, []);

  const handleLogin = (userData: User) => {
    console.log('🎆 App.tsx 收到登录回调:', userData);
    setUser(userData);
    console.log('🔄 用户状态已更新，应该触发路由跳转');
    message.success('登录成功！');
  };

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
    message.success('已退出登录');
  };

  if (loading) {
    return (
      <Layout style={{ minHeight: '100vh', justifyContent: 'center', alignItems: 'center' }}>
        <div>加载中...</div>
      </Layout>
    );
  }

  // 添加调试日志
  console.log('🗺️ 渲染路由, 当前用户状态:', user);

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Content>
        <Routes>
          <Route 
            path="/login" 
            element={
              user ? (
                <>
                  {(() => {
                    console.log('🚫 用户已登录，重定向到主页');
                    return null;
                  })()}
                  <Navigate to="/" replace />
                </>
              ) : (
                <>
                  {(() => {
                    console.log('🔑 显示登录页面');
                    return null;
                  })()}
                  <Login onLogin={handleLogin} />
                </>
              )
            } 
          />
          <Route 
            path="/*" 
            element={
              user ? (
                <>
                  {(() => {
                    console.log('🏠 用户已登录，显示主页');
                    return null;
                  })()}
                  <Dashboard user={user} onLogout={handleLogout} />
                </>
              ) : (
                <>
                  {(() => {
                    console.log('🚫 用户未登录，重定向到登录页');
                    return null;
                  })()}
                  <Navigate to="/login" replace />
                </>
              )
            } 
          />
        </Routes>
      </Content>
    </Layout>
  );
};

export default App;