import React, { useState, useEffect } from 'react';
import { List, Card, Button, Input, message, Empty, Tag, Spin } from 'antd';
import { PlusOutlined, MessageOutlined, ClockCircleOutlined } from '@ant-design/icons';
import { diagnosisService, DiagnosisSession, CreateSessionRequest } from '../services/diagnosis';

const { TextArea } = Input;

interface SessionListProps {
  sessions: DiagnosisSession[];
  onSessionSelect: (session: DiagnosisSession) => void;
  currentSessionId?: string;
  onSessionsChange: (sessions: DiagnosisSession[]) => void;
}

const SessionList: React.FC<SessionListProps> = ({
  sessions,
  onSessionSelect,
  currentSessionId,
  onSessionsChange
}) => {
  const [loading, setLoading] = useState(false);
  const [showNewSession, setShowNewSession] = useState(false);
  const [problemDescription, setProblemDescription] = useState('');
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    setLoading(true);
    try {
      const response = await diagnosisService.getSessions(1, 50);
      // 根据后端的 SessionListResponse 结构，应该是 response.sessions
      onSessionsChange(response.sessions);
    } catch (error) {
      message.error('加载会话列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSession = async () => {
    const trimmedDescription = problemDescription.trim();
    
    if (!trimmedDescription) {
      message.error('请描述您遇到的问题');
      return;
    }
    
    if (trimmedDescription.length < 10) {
      message.error('问题描述至少需要10个字符，请描述得更详细一些');
      return;
    }
    
    if (trimmedDescription.length > 2000) {
      message.error('问题描述不能超过2000个字符');
      return;
    }

    setCreating(true);
    try {
      const request: CreateSessionRequest = {
        problem_description: trimmedDescription,
        initial_context: {
          created_from: 'web_interface',
          timestamp: new Date().toISOString()
        }
      };

      const newSession = await diagnosisService.createSession(request);
      console.log('🎉 创建会话成功:', newSession);
      console.log('🎉 新会话 ID:', newSession?.id);
      console.log('🎉 新会话 ID 类型:', typeof newSession?.id);
      
      onSessionsChange([newSession, ...sessions]);
      onSessionSelect(newSession);
      setProblemDescription('');
      setShowNewSession(false);
      message.success('会话创建成功');
    } catch (error: any) {
      console.error('❌ 创建会话失败:', error);
      
      // 处理422验证错误
      if (error.response?.status === 422) {
        const detail = error.response?.data?.detail;
        if (Array.isArray(detail) && detail.length > 0) {
          const firstError = detail[0];
          if (firstError.type === 'string_too_short' && firstError.loc?.includes('problem_description')) {
            message.error(`问题描述太短，至少需要${firstError.ctx?.min_length || 10}个字符`);
          } else if (firstError.type === 'string_too_long' && firstError.loc?.includes('problem_description')) {
            message.error(`问题描述太长，最多${firstError.ctx?.max_length || 2000}个字符`);
          } else {
            message.error(`输入验证失败: ${firstError.msg || '请检查输入内容'}`);
          }
        } else {
          message.error('请检查输入内容是否符合要求');
        }
      } else {
        const errorMessage = error.response?.data?.detail || error.response?.data?.message || '创建会话失败';
        message.error(errorMessage);
      }
    } finally {
      setCreating(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'blue';
      case 'completed':
        return 'green';
      case 'failed':
        return 'red';
      case 'cancelled':
        return 'default';
      default:
        return 'default';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'active':
        return '进行中';
      case 'completed':
        return '已完成';
      case 'failed':
        return '失败';
      case 'cancelled':
        return '已取消';
      default:
        return status;
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 20 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div style={{ padding: '0 16px 16px 16px' }}>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setShowNewSession(true)}
          style={{ width: '100%' }}
        >
          新建诊断会话
        </Button>
      </div>

      {showNewSession && (
        <Card
          size="small"
          title="创建新会话"
          style={{ margin: '0 16px 16px 16px' }}
          extra={
            <Button
              type="text"
              size="small"
              onClick={() => {
                setShowNewSession(false);
                setProblemDescription('');
              }}
            >
              取消
            </Button>
          }
        >
          <div style={{ marginBottom: 8 }}>
            <div style={{ 
              display: 'flex', 
              justifyContent: 'space-between', 
              alignItems: 'center',
              marginBottom: 4,
              fontSize: 12,
              color: '#666'
            }}>
              <span>请详细描述您遇到的问题（至封10个字符）</span>
              <span style={{ 
                color: problemDescription.length < 10 ? '#ff4d4f' : 
                       problemDescription.length > 2000 ? '#ff4d4f' : '#52c41a'
              }}>
                {problemDescription.length}/2000
              </span>
            </div>
          </div>
          <TextArea
            placeholder="例如：服务器CPU使用率过高，响应时间超过10秒..."
            value={problemDescription}
            onChange={(e) => setProblemDescription(e.target.value)}
            rows={4}
            style={{ 
              marginBottom: 12,
              borderColor: problemDescription.length > 0 && problemDescription.length < 10 ? '#ff4d4f' : undefined
            }}
            status={problemDescription.length > 0 && problemDescription.length < 10 ? 'error' : undefined}
          />
          <Button
            type="primary"
            size="small"
            loading={creating}
            onClick={handleCreateSession}
            disabled={problemDescription.trim().length < 10 || problemDescription.length > 2000}
            style={{ width: '100%' }}
          >
            创建会话
          </Button>
        </Card>
      )}

      <div style={{ flex: 1, overflow: 'auto' }}>
        {sessions.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="暂无诊断会话"
            style={{ marginTop: 60 }}
          />
        ) : (
          <List
            dataSource={sessions}
            rowKey="id"
            renderItem={(session) => (
              <List.Item
                style={{
                  padding: '8px 16px',
                  cursor: 'pointer',
                  backgroundColor: currentSessionId === session.id ? '#e6f7ff' : 'transparent',
                  borderLeft: currentSessionId === session.id ? '3px solid #1890ff' : 'none',
                }}
                onClick={() => onSessionSelect(session)}
              >
                <div style={{ width: '100%' }}>
                  <div style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    marginBottom: 4
                  }}>
                    <MessageOutlined style={{ color: '#1890ff' }} />
                    <Tag color={getStatusColor(session.status)}>
                      {getStatusText(session.status)}
                    </Tag>
                  </div>
                  
                  <div
                    style={{
                      fontSize: 13,
                      color: '#262626',
                      lineHeight: 1.4,
                      marginBottom: 4,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      display: '-webkit-box',
                      WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical',
                    }}
                  >
                    {session.problem_description || '新建会话'}
                  </div>
                  
                  <div style={{
                    fontSize: 11,
                    color: '#8c8c8c',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 4
                  }}>
                    <ClockCircleOutlined />
                    {session.created_at ? new Date(session.created_at).toLocaleString() : '未知'}
                  </div>
                </div>
              </List.Item>
            )}
          />
        )}
      </div>
    </div>
  );
};

export default SessionList;