import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Input, Button, Card, message, Empty, Spin, Tag, Alert } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { diagnosisService, DiagnosisSession, StreamChatRequest } from '../services/diagnosis';

const { TextArea } = Input;

// 添加打字机光标动画样式
const typingCursorStyle = `
  @keyframes blink {
    0%, 50% { opacity: 1; }
    51%, 100% { opacity: 0; }
  }
  .typing-cursor {
    animation: blink 1s infinite;
  }
`;

// 动态添加样式到页面
if (typeof document !== 'undefined') {
  const style = document.createElement('style');
  style.textContent = typingCursorStyle;
  document.head.appendChild(style);
}

interface Message {
  id: string;
  type: 'user' | 'assistant' | 'system' | 'thinking' | 'action_plan';
  content: string;
  timestamp: number;
  metadata?: any;
  isStreaming?: boolean;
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
  const [forceUpdate, setForceUpdate] = useState(0); // 强制重新渲染
  const [streamingContent, setStreamingContent] = useState<string>(''); // 流式内容
  const [streamingMessageId, setStreamingMessageId] = useState<string>(''); // 流式消息ID
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (session) {
      // 为新创建的会话添加小延迟，确保数据库事务已提交
      const isNewSession = !session.created_at || 
        (new Date().getTime() - new Date(session.created_at).getTime()) < 5000;
      
      if (isNewSession) {
        // 新会话延迟 500ms 再加载消息
        setTimeout(() => {
          loadSessionMessages();
        }, 500);
      } else {
        loadSessionMessages();
      }
    } else {
      setMessages([]);
    }
  }, [session]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent]); // 添加streamingContent依赖

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadSessionMessages = async (retryCount = 0) => {
    if (!session) return;

    // 防御性编程：安全获取session ID
    const sessionId = session.id || session.session_id;
    if (!sessionId) {
      console.error('❌ 无法加载消息，会话 ID 为空');
      return;
    }

    setLoading(true);
    try {
      console.log('🔄 开始加载会话消息，会话ID:', sessionId, '重试次数:', retryCount);
      const sessionDetail = await diagnosisService.getSession(sessionId);
      console.log('📨 收到会话详情:', sessionDetail);
      
      // 根据后端的 DiagnosisSessionDetail 结构，应该直接使用 sessionDetail.session 和 sessionDetail.messages
      const sessionMessages = (sessionDetail.messages || []).map((msg: any) => ({
        id: msg.id,
        type: msg.message_type === 'user' ? 'user' : 'assistant',
        content: msg.content,
        timestamp: new Date(msg.created_at).getTime(),
        metadata: msg.metadata
      }));
      
      console.log('✅ 成功加载消息数量:', sessionMessages.length);
      setMessages(sessionMessages);
      
      // 如果是新建会话且没有消息，显示欢迎信息
      if (sessionMessages.length === 0) {
        console.log('ℹ️ 新建会话，显示欢迎消息');
        const welcomeMessage: Message = {
          id: 'welcome-' + Date.now(),
          type: 'assistant',
          content: '您好！我是运维智能诊断助手。请描述您遇到的问题，我会为您提供专业的诊断建议。',
          timestamp: Date.now()
        };
        setMessages([welcomeMessage]);
      }
    } catch (error: any) {
      console.error('❌ 加载会话消息失败:', error);
      const errorMessage = error.response?.data?.detail || error.response?.data?.message || error.message || '加载会话消息失败';
      
      // 根据不同的错误类型给出不同的提示
      if (error.response?.status === 404) {
        // 对于404错误，如果是新创建的会话，尝试重试
        const isNewSession = !session.created_at || 
          (new Date().getTime() - new Date(session.created_at).getTime()) < 10000;
        
        if (isNewSession && retryCount < 3) {
          console.log('🔄 新会话404错误，1秒后重试...', '重试次数:', retryCount + 1);
          setTimeout(() => {
            loadSessionMessages(retryCount + 1);
          }, 1000);
          return;
        } else {
          message.error('会话不存在，请重新创建会话');
        }
      } else if (error.response?.status === 401) {
        message.error('登录已过期，请重新登录');
      } else {
        message.error(errorMessage);
      }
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

    console.log('📤 开始发送消息:', inputValue.trim());
    console.log('🎯 会话对象:', session);
    console.log('🎯 会话 ID:', session?.id);
    console.log('🎯 会话 ID 类型:', typeof session?.id);
    
    // 检查token
    const token = localStorage.getItem('access_token');
    console.log('🔑 当前token:', token ? '存在' : '不存在');
    if (token) {
      console.log('🔑 token预览:', token.substring(0, 50) + '...');
    }

    // 防御性编程：检查 session.id 是否存在
    const sessionId = session.id || session.session_id;
    if (!sessionId) {
      console.error('❌ 会话 ID 为空:', session);
      message.error('会话 ID 异常，请重新创建会话');
      return;
    }

    console.log('🎯 使用会话 ID:', sessionId);

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue.trim(),
      timestamp: Date.now()
    };

    // 创建流式响应消息的唯一ID
    const currentStreamingMessageId = 'streaming-' + Date.now();
    setStreamingMessageId(currentStreamingMessageId);
    setStreamingContent('🤔 正在思考...');
    
    // 先添加用户消息，然后添加空的助手消息作为占位符
    setMessages(prev => [
      ...prev, 
      userMessage,
      {
        id: currentStreamingMessageId,
        type: 'assistant',
        content: '🤔 正在思考...',
        timestamp: Date.now(),
        isStreaming: true
      }
    ]);
    
    setInputValue('');
    setStreaming(true);

    try {
      const request: StreamChatRequest = {
        message: userMessage.content,
        message_type: 'user',
        context: {
          timestamp: new Date().toISOString()
        }
      };

      console.log('📞 发送请求:', request);
      console.log('🎯 会话ID:', sessionId);
      console.log('🔗 请求URL:', `/api/v1/diagnosis/sessions/${sessionId}/stream`);
      
      // 直接尝试流式端点，曾时跳过测试端点
      console.log('⏳ 正在发送流式请求...');
      const response = await diagnosisService.streamChat(sessionId, request);
      console.log('📨 收到响应:', response);
      console.log('📊 响应状态:', response.status, response.statusText);
      console.log('📋 响应头:', Object.fromEntries(response.headers.entries()));
      
      if (!response.ok) {
        console.error('❌ 响应不正常:', response.status, response.statusText);
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      const reader = response.body?.getReader();
      console.log('🗖 Reader对象:', reader);
      
      if (!reader) {
        console.error('❌ 无法获取流式响应reader');
        throw new Error('无法获取流式响应');
      }

      let assistantContent = '';
      let executionSteps: any[] = [];
      let chunkBuffer = '';
      let isThinking = true; // 标记是否还在思考阶段

      console.log('🔄 开始读取流式数据...');
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          console.log('✅ 流式数据读取完成');
          break;
        }

        const chunk = new TextDecoder().decode(value);
        chunkBuffer += chunk;
        console.log('📦 收到数据块:', chunk);
        
        // 处理可能跨越多个chunk的完整行
        const lines = chunkBuffer.split('\n');
        chunkBuffer = lines.pop() || ''; // 保留最后一个可能不完整的行

        for (const line of lines) {
          console.log('📝 处理行:', line);
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') {
              console.log('🏁 收到完成信号');
              break;
            }

            try {
              const event = JSON.parse(data);
              console.log('📋 解析事件:', event);
              
              switch (event.type) {
                case 'thinking':
                  console.log('🤔 思考中:', event.message);
                  const thinkingText = `🤔 ${event.message || '正在思考...'}`;
                  
                  // 更新流式内容状态
                  setStreamingContent(thinkingText);
                  
                  // 更新流式消息显示思考状态
                  setMessages(prev => 
                    prev.map(msg => 
                      msg.id === streamingMessageId
                        ? { ...msg, content: thinkingText }
                        : msg
                    )
                  );
                  break;
                  
                case 'token':
                  console.log('🔢 收到token:', event.token);
                  console.log('🔢 当前assistantContent长度:', assistantContent.length);
                  
                  // 第一次收到token时，表示思考阶段结束
                  if (isThinking) {
                    console.log('🔄 切换到token输出阶段');
                    isThinking = false;
                    assistantContent = ''; // 清空内容，开始输出实际回复
                  }
                  
                  assistantContent += event.token || '';
                  console.log('🔢 更新后assistantContent:', assistantContent);
                  
                  // 同时更新流式内容状态
                  setStreamingContent(assistantContent);
                  
                  // 实时更新流式消息的内容
                  setMessages(prev => {
                    const updated = prev.map(msg => {
                      if (msg.id === streamingMessageId) {
                        console.log('🔢 找到并更新流式消息:', msg.id, '新内容长度:', assistantContent.length);
                        return { ...msg, content: assistantContent };
                      }
                      return msg;
                    });
                    return updated;
                  });
                  break;
                  
                case 'action_plan':
                  console.log('📅 收到执行计划:', event.execution_steps);
                  if (event.execution_steps) {
                    executionSteps = event.execution_steps;
                  }
                  break;
                  
                case 'complete':
                  console.log('✅ 流式完成');
                  // 流式完成，将消息标记为非流式状态，并添加元数据
                  setMessages(prev => 
                    prev.map(msg => 
                      msg.id === streamingMessageId
                        ? { 
                            ...msg, 
                            isStreaming: false,
                            content: assistantContent || msg.content,
                            metadata: executionSteps.length > 0 ? { execution_steps: executionSteps } : undefined
                          }
                        : msg
                    )
                  );
                  break;
                  
                case 'error':
                  console.error('❌ 收到错误:', event.message);
                  message.error(event.message || '处理出错');
                  // 更新流式消息显示错误
                  setMessages(prev => 
                    prev.map(msg => 
                      msg.id === streamingMessageId
                        ? { ...msg, content: `❌ 错误: ${event.message || '处理失败'}`, isStreaming: false }
                        : msg
                    )
                  );
                  break;
                  
                default:
                  console.warn('⚠️ 未知事件类型:', event.type, event);
              }
            } catch (e) {
              console.warn('⚠️ 解析流式数据失败:', e, '原始数据:', data);
            }
          } else if (line.trim()) {
            console.log('🔍 非数据行:', line);
          }
        }
      }
      
      // 处理缓存中剩余的数据
      if (chunkBuffer.trim()) {
        console.log('📋 处理剩余数据:', chunkBuffer);
      }

      // 确保消息被标记为完成（防止某些情况下没有收到complete事件）
      setMessages(prev => 
        prev.map(msg => 
          msg.id === streamingMessageId && msg.isStreaming
            ? { 
                ...msg, 
                isStreaming: false,
                content: assistantContent || msg.content,
                metadata: executionSteps.length > 0 ? { execution_steps: executionSteps } : undefined
              }
            : msg
        )
      );

      console.log('💬 最终助手内容:', assistantContent);

    } catch (error: any) {
      console.error('发送消息失败:', error);
      message.error(error.message || '发送消息失败');
    } finally {
      setStreaming(false);
      setStreamingContent(''); // 清空流式内容
      setStreamingMessageId(''); // 清空流式消息ID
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
    
    // 如果是流式消息，使用实时的流式内容
    const content = (msg.isStreaming && msg.id === streamingMessageId) 
      ? streamingContent 
      : msg.content;
    
    // 调试信息
    if (msg.isStreaming && msg.id === streamingMessageId) {
      console.log('🎨 渲染流式消息:', {
        messageId: msg.id,
        streamingMessageId,
        content,
        streamingContent,
        isStreaming: msg.isStreaming
      });
    }
    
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
                {content}
                {/* 为流式消息添加打字机动画 */}
                {msg.isStreaming && (
                  <span style={{ 
                    marginLeft: 2, 
                    animation: 'blink 1s infinite',
                    fontWeight: 'bold',
                    color: '#52c41a'
                  }}>|</span>
                )}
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
                      <Tag color="orange">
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
          诊断会话: {session.problem_description ? session.problem_description.substring(0, 50) : '新建会话'}
          {session.problem_description && session.problem_description.length > 50 ? '...' : ''}
        </h3>
        <div style={{ fontSize: 12, color: '#8c8c8c', marginTop: 4 }}>
          创建时间: {session.created_at ? new Date(session.created_at).toLocaleString() : '未知'}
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