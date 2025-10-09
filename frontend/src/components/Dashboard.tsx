import React, { useState, useEffect } from 'react';
import { Layout, Menu, Button, Avatar, Dropdown, message } from 'antd';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import {
  HomeOutlined,
  MessageOutlined,
  HistoryOutlined,
  BookOutlined,
  SettingOutlined,
  UserOutlined,
  LogoutOutlined
} from '@ant-design/icons';
import ChatInterface from './ChatInterface';
import SessionList from './SessionList';
import KnowledgeManagement from './KnowledgeManagement';
import { DiagnosisSession } from '../services/diagnosis';

const { Header, Sider, Content } = Layout;

interface DashboardProps {
  user: any;
  onLogout: () => void;
}

const Dashboard: React.FC<DashboardProps> = ({ user, onLogout }) => {
  const [currentSession, setCurrentSession] = useState<DiagnosisSession | null>(null);
  const [sessions, setSessions] = useState<DiagnosisSession[]>([]);
  const navigate = useNavigate();
  const location = useLocation();

  const handleSessionSelect = (session: DiagnosisSession) => {
    setCurrentSession(session);
    navigate('/'); // 导航到聊天页面
  };

  const handleNewSession = (session: DiagnosisSession) => {
    setSessions([session, ...sessions]);
    setCurrentSession(session);
  };

  // 获取当前路径对应的菜单key
  const getCurrentMenuKey = () => {
    const path = location.pathname;
    if (path === '/') return 'chat';
    if (path === '/knowledge') return 'knowledge';
    if (path === '/history') return 'history';
    if (path === '/settings') return 'settings';
    return 'chat';
  };

  const handleMenuClick = (key: string) => {
    switch (key) {
      case 'chat':
        navigate('/');
        break;
      case 'knowledge':
        navigate('/knowledge');
        break;
      case 'history':
        navigate('/history');
        break;
      case 'settings':
        navigate('/settings');
        break;
    }
  };

  const userMenu = (
    <Menu>
      <Menu.Item key="profile" icon={<UserOutlined />}>
        个人资料
      </Menu.Item>
      <Menu.Item key="settings" icon={<SettingOutlined />}>
        设置
      </Menu.Item>
      <Menu.Divider />
      <Menu.Item key="logout" icon={<LogoutOutlined />} onClick={onLogout}>
        退出登录
      </Menu.Item>
    </Menu>
  );

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: '#001529',
        padding: '0 24px'
      }}>
        <div style={{ color: 'white', fontSize: 18, fontWeight: 'bold' }}>
          运维智能诊断系统
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <span style={{ color: 'white' }}>欢迎，{user.full_name || user.username}</span>
          <Dropdown overlay={userMenu} placement="bottomRight">
            <Avatar
              style={{ backgroundColor: '#1890ff', cursor: 'pointer' }}
              icon={<UserOutlined />}
            />
          </Dropdown>
        </div>
      </Header>

      <Layout>
        <Sider width={300} style={{ background: '#fff', borderRight: '1px solid #f0f0f0' }}>
          {/* 导航菜单 */}
          <div style={{ padding: '16px 12px', borderBottom: '1px solid #f0f0f0' }}>
            <Menu
              mode="vertical"
              selectedKeys={[getCurrentMenuKey()]}
              onClick={({ key }) => handleMenuClick(key)}
              style={{ border: 'none' }}
              items={[
                {
                  key: 'chat',
                  icon: <MessageOutlined />,
                  label: '智能诊断'
                },
                {
                  key: 'knowledge',
                  icon: <BookOutlined />,
                  label: '知识库管理'
                },
                {
                  key: 'history',
                  icon: <HistoryOutlined />,
                  label: '历史记录'
                },
                {
                  key: 'settings',
                  icon: <SettingOutlined />,
                  label: '系统设置'
                }
              ]}
            />
          </div>
          
          {/* 会话列表只在聊天页面显示 */}
          {getCurrentMenuKey() === 'chat' && (
            <div style={{ padding: '16px 0' }}>
              <SessionList
                sessions={sessions}
                onSessionSelect={handleSessionSelect}
                currentSessionId={currentSession?.id}
                onSessionsChange={setSessions}
              />
            </div>
          )}
        </Sider>

        <Content style={{ background: '#fff' }}>
          <Routes>
            <Route
              path="/"
              element={
                <ChatInterface
                  session={currentSession}
                  onNewSession={handleNewSession}
                />
              }
            />
            <Route path="/history" element={<div>历史记录页面</div>} />
            <Route path="/knowledge" element={<KnowledgeManagement />} />
            <Route path="/settings" element={<div>设置页面</div>} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
};

export default Dashboard;