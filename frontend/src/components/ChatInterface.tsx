import React, { useState, useEffect, useRef } from 'react';
import { Input, Button, Card, message, Empty, Spin, Tag, Alert } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { diagnosisService, DiagnosisSession, StreamChatRequest } from '../services/diagnosis';

const { TextArea } = Input;

interface Message {
  id: string;
  type: 'user' | 'assistant' | 'system' | 'thinking' | 'action_plan';
  content: string;
  timestamp: number;
  metadata?: any;
}

interface ChatInterfaceProps {
  session: DiagnosisSession | null;
  onNewSession: (session: DiagnosisSession) => void;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ session, onNewSession }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [currentStreamContent, setCurrentStreamContent] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (session) {
      loadSessionMessages();
    } else {
      setMessages([]);
    }
  }, [session]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentStreamContent]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadSessionMessages = async () => {
    if (!session) return;

    setLoading(true);
    try {
      const sessionDetail = await diagnosisService.getSession(session.id);
      const sessionMessages = sessionDetail.messages.map((msg: any) => ({
        id: msg.id,
        type: msg.message_type === 'user' ? 'user' : 'assistant',
        content: msg.content,
        timestamp: new Date(msg.created_at).getTime(),
        metadata: msg.metadata
      }));
      setMessages(sessionMessages);
    } catch (error) {
      message.error('加载会话消息失败');
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim()) {
      message.error('请输入消息内容');
      return;
    }

    if (!session) {
      message.error('请先创建或选择一个会话');
      return;
    }

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue.trim(),
      timestamp: Date.now()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setStreaming(true);
    setCurrentStreamContent('');

    try {
      const request: StreamChatRequest = {
        message: userMessage.content,
        message_type: 'user',
        context: {
          timestamp: new Date().toISOString()
        }
      };

      const response = await diagnosisService.streamChat(session.id, request);
      const reader = response.body?.getReader();
      
      if (!reader) {
        throw new Error('无法获取流式响应');
      }

      let assistantContent = '';
      let executionSteps: any[] = [];

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = new TextDecoder().decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') {
              break;
            }

            try {
              const event = JSON.parse(data);
              
              switch (event.type) {
                case 'thinking':
                  setCurrentStreamContent(`🤔 ${event.message || '正在思考...'}`);
                  break;
                  
                case 'token':
                  assistantContent += event.token || '';
                  setCurrentStreamContent(assistantContent);
                  break;
                  
                case 'action_plan':
                  if (event.execution_steps) {
                    executionSteps = event.execution_steps;
                  }
                  break;
                  
                case 'complete':
                  // 流式完成
                  break;
                  
                case 'error':
                  message.error(event.message || '处理出错');
                  break;
              }
            } catch (e) {
              console.warn('解析流式数据失败:', e);
            }
          }
        }
      }

      // 添加AI响应消息
      if (assistantContent) {
        const assistantMessage: Message = {
          id: (Date.now() + 1).toString(),
          type: 'assistant',
          content: assistantContent,
          timestamp: Date.now(),
          metadata: { execution_steps: executionSteps }
        };
        setMessages(prev => [...prev, assistantMessage]);
      }

    } catch (error: any) {
      console.error('发送消息失败:', error);
      message.error(error.message || '发送消息失败');
    } finally {
      setStreaming(false);
      setCurrentStreamContent('');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const renderMessage = (msg: Message) => {
    const isUser = msg.type === 'user';
    
    return (
      <div key={msg.id} className={`message-item ${isUser ? 'user-message' : 'assistant-message'}`}>
        <Card
          size="small"
          style={{
            maxWidth: '80%',
            marginLeft: isUser ? 'auto' : 0,
            marginRight: isUser ? 0 : 'auto',
          }}
          bodyStyle={{ padding: '8px 12px' }}
        >
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
            {isUser ? (
              <UserOutlined style={{ color: '#1890ff', marginTop: 2 }} />
            ) : (
              <RobotOutlined style={{ color: '#52c41a', marginTop: 2 }} />
            )}
            <div style={{ flex: 1 }}>
              <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                {msg.content}
              </div>
              
              {/* 显示执行步骤 */}
              {msg.metadata?.execution_steps && msg.metadata.execution_steps.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <Alert
                    message="建议执行步骤"
                    type="info"
                    showIcon
                    icon={<ThunderboltOutlined />}
                    style={{ marginBottom: 8 }}
                  />
                  {msg.metadata.execution_steps.map((step: any, index: number) => (
                    <div key={index} className="execution-step">
                      <div className="step-header">
                        步骤 {index + 1}: {step.description}
                      </div>
                      {step.command && (
                        <div className="step-command">
                          {step.command}
                        </div>
                      )}
                      <Tag color="orange" size="small">
                        {step.type || 'command'}
                      </Tag>
                    </div>
                  ))}
                </div>
              )}
              
              <div style={{ fontSize: 11, color: '#999', marginTop: 4 }}>
                {new Date(msg.timestamp).toLocaleTimeString()}
              </div>
            </div>
          </div>
        </Card>
      </div>
    );
  };

  if (!session) {
    return (
      <div style={{ 
        height: '100%', 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'center' 
      }}>
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="请选择或创建一个诊断会话开始对话"
        />
      </div>
    );
  }

  return (
    <div className="chat-container">
      <div style={{
        padding: '16px 24px',
        borderBottom: '1px solid #f0f0f0',
        background: '#fafafa'
      }}>
        <h3 style={{ margin: 0, color: '#262626' }}>
          诊断会话: {session.problem_description.substring(0, 50)}
          {session.problem_description.length > 50 ? '...' : ''}
        </h3>
        <div style={{ fontSize: 12, color: '#8c8c8c', marginTop: 4 }}>
          创建时间: {new Date(session.created_at).toLocaleString()}
        </div>
      </div>

      <div className="message-list">
        {loading ? (
          <div style={{ textAlign: 'center', padding: 40 }}>
            <Spin size="large" />
          </div>
        ) : (
          <>
            {messages.map(renderMessage)}
            
            {/* 流式输出显示 */}
            {streaming && currentStreamContent && (
              <div className="message-item assistant-message">
                <Card
                  size="small"
                  style={{ maxWidth: '80%' }}
                  bodyStyle={{ padding: '8px 12px' }}
                >
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                    <RobotOutlined style={{ color: '#52c41a', marginTop: 2 }} />
                    <div style={{ flex: 1 }}>
                      <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                        {currentStreamContent}
                      </div>
                      <div className="typing-dots" style={{ marginTop: 8 }}>
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  </div>
                </Card>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      <div style={{
        padding: '16px 24px',
        borderTop: '1px solid #f0f0f0',
        background: '#fff'
      }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end' }}>
          <TextArea
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="描述您遇到的问题或输入命令执行结果..."
            autoSize={{ minRows: 1, maxRows: 4 }}
            disabled={streaming}
            style={{ flex: 1 }}
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSendMessage}
            loading={streaming}
            disabled={!inputValue.trim()}
          >
            发送
          </Button>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;