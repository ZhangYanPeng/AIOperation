import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Input, Button, Card, message, Empty, Spin, Tag, Alert, Progress, Space, Typography } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined, ThunderboltOutlined, SyncOutlined, CheckCircleOutlined, ExclamationCircleOutlined } from '@ant-design/icons';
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
  streamingState?: {
    phase: 'thinking' | 'searching' | 'analyzing' | 'generating' | 'complete';
    progress: number;
    currentStep?: string;
    details?: string;
  };
}

interface ChatInterfaceProps {
  session: DiagnosisSession | null;
  onNewSession: (session: DiagnosisSession) => void;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ session, onNewSession }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  
  // 存储待执行的自动执行信息
  const pendingAutoExecution = useRef<{
    nextStep: any;
    messageId: string;
    timestamp: number;
  } | null>(null);
  
  // 格式化旧的action_plan响应为显示内容
  const formatActionPlanContent = (event: any): string => {
    const analysis = event.analysis || '正在分析问题...';
    const nextSteps = event.next_steps || [];
    
    let content = `🔍 问题分析：${analysis}\n\n`;
    
    if (nextSteps.length > 0) {
      // 为适应逐步引导式诊断，只显示第一个步骤
      const firstStep = nextSteps[0];
      content += '🎯 下一步操作：\n';
      const desc = firstStep.description || '未知步骤';
      const actionType = firstStep.action_type === 'auto_execution' ? '⚙️ 自动执行' : '📝 手动执行';
      content += `${desc}\n\n`;
      content += `${actionType}`;
      if (firstStep.command) {
        content += `

💻 执行命令：
\`\`\`
${firstStep.command}
\`\`\`
`;
      }
      if (firstStep.tips) {
        content += `\n💡 提示：${firstStep.tips}\n`;
      }
      content += '\n👉 **请按照上述步骤执行，然后输入执行结果或新问题**';
    }
    
    return content;
  };
  
  const formatNextStepContent = (event: any): string => {
    const analysis = event.analysis || '正在分析问题...';
    const nextStep = event.next_step || {};
    
    let content = `🔍 问题分析：${analysis}\n\n`;
    
    if (nextStep.description) {
      content += '🎯 下一步操作：\n';
      content += `${nextStep.description}\n\n`;
      
      // 显示执行类型
      if (nextStep.execution_type === 'auto') {
        content += '⚙️ **自动执行**\n';
        
        // 如果有API调用，显示详情
        if (nextStep.api_call) {
          const apiCall = nextStep.api_call;
          content += `\n📡 **API调用**: ${apiCall.method || 'POST'} ${apiCall.endpoint || ''}`;
          
          if (apiCall.payload && Object.keys(apiCall.payload).length > 0) {
            content += `

📋 **请求参数**:
\`\`\`json
${JSON.stringify(apiCall.payload, null, 2)}
\`\`\``;
          }
          
          content += '\n\n⏳ 系统将自动执行该API调用，请稍等...';
        }
      } else {
        content += '📝 **手动执行**';
        
        if (nextStep.command) {
          content += `

💻 执行命令：
\`\`\`
${nextStep.command}
\`\`\``;
        }
        
        content += '\n\n👉 **请按照上述步骤执行，然后输入执行结果或新问题**';
      }
      
      if (nextStep.tips) {
        content += `\n\n💡 提示：${nextStep.tips}`;
      }
    }
    
    return content;
  };

  // 智能识别执行结果（简化版：已有会话中的后续输入都是执行结果）
  const detectExecutionResult = (content: string, messages: Message[]): boolean => {
    // 获取最后一个助手消息
    const lastAssistantMessage = messages.filter(m => m.type === 'assistant').pop();
    
    // 如果没有助手消息，说明是第一次交互，不是执行结果
    if (!lastAssistantMessage) {
      return false;
    }
    
    // 检查助手消息是否包含步骤指导
    const hasStepGuidance = lastAssistantMessage.content.includes('👉 **请按照上述步骤执行') ||
                           lastAssistantMessage.content.includes('下一步操作') ||
                           lastAssistantMessage.content.includes('执行命令');
    
    console.log('🔍 执行结果检测:', {
      userInput: content,
      hasAssistantMessage: !!lastAssistantMessage,
      hasStepGuidance: hasStepGuidance,
      result: hasStepGuidance // 简化逻辑：有步骤指导就认为后续输入是执行结果
    });
    
    // 简化逻辑：如果上一条消息包含步骤指导，就认为用户输入是执行结果
    return hasStepGuidance;
  };
  
  // 构建会话上下文
  const buildSessionContext = (messages: Message[], lastAssistantMessage?: Message) => {
    const userMessages = messages.filter(m => m.type === 'user');
    const assistantMessages = messages.filter(m => m.type === 'assistant');
    
    return {
      step_count: assistantMessages.length, // 当前步骤数
      original_problem: userMessages[0]?.content || '', // 初始问题
      previous_steps: assistantMessages.map((msg, index) => ({
        step_number: index + 1,
        analysis: msg.content.split('\n\n')[0] || '',
        action: msg.content,
        timestamp: msg.timestamp
      })),
      last_step_metadata: lastAssistantMessage?.metadata || {},
      conversation_length: messages.length
    };
  };

  // 自动执行处理函数 - 修复以支持next_step事件
  const handleAutoExecution = async (responseContent: string, messageId: string) => {
    console.log('🚀 检查是否需要自动执行:', responseContent.substring(0, 100) + '...');
    
    try {
      // 延迟一下以确保消息状态已更新
      setTimeout(async () => {
        const currentMessage = messages.find(msg => msg.id === messageId);
        if (currentMessage?.metadata?.next_step) {
          const nextStepEvent = currentMessage.metadata.next_step;
          console.log('📋 从消息元数据检测到next_step事件:', nextStepEvent);
          
          const nextStep = nextStepEvent.next_step;
          if (nextStep && nextStep.execution_type === 'auto' && nextStep.api_call) {
            console.log('🎆 检测到自动执行API调用:', nextStep.api_call);
            await executeAutoApiCall(nextStep, messageId);
            return;
          }
          
          console.log('🔍 next_step不是自动执行类型或缺少api_call');
          return;
        }
        
        console.log('🔍 消息元数据中未找到next_step事件，尝试传统方式');
        
        // 备用逻辑：尝试从响应内容中提取JSON（兼容旧格式）
        const jsonStart = responseContent.indexOf('{');
        const jsonEnd = responseContent.lastIndexOf('}') + 1;
        
        if (jsonStart === -1 || jsonEnd <= jsonStart) {
          console.log('🔍 未找到JSON格式，跳过自动执行');
          return;
        }
        
        const jsonStr = responseContent.substring(jsonStart, jsonEnd);
        const diagnosis = JSON.parse(jsonStr);
        
        console.log('📊 解析诊断结果:', diagnosis);
        
        const nextStep = diagnosis.next_step;
        if (!nextStep || nextStep.execution_type !== 'auto' || !nextStep.auto_command) {
          console.log('🔍 不是自动执行类型，跳过');
          return;
        }
        
        console.log('🎆 检测到自动执行命令:', nextStep.auto_command);
        await executeAutoCommand(nextStep.auto_command, messageId);
        
      }, 500); // 500ms延迟
      
    } catch (error) {
      console.error('❌ 自动执行检查失败:', error);
    }
  };
  
  // 执行自动API调用（新版本）
  const executeAutoApiCall = async (nextStep: any, messageId: string) => {
    console.log('🚀 [executeAutoApiCall] 开始自动执行');
    console.log('🚀 [executeAutoApiCall] nextStep:', nextStep);
    console.log('🚀 [executeAutoApiCall] messageId:', messageId);
    
    const apiCall = nextStep.api_call;
    
    if (!apiCall) {
      console.error('❌ [executeAutoApiCall] api_call 为空,放弃执行');
      return;
    }
    
    console.log('📊 [executeAutoApiCall] api_call:', apiCall);
    
    // 显示执行状态
    const executionStatusMessage: Message = {
      id: `execution-status-${Date.now()}`,
      type: 'assistant',
      content: `🚀 **正在自动执行**

📍 **执行说明**: ${nextStep.description}

📡 **API调用**: ${apiCall.method} ${apiCall.endpoint}

📋 **参数**: 
\`\`\`json
${JSON.stringify(apiCall.payload, null, 2)}
\`\`\`

⏳ 正在执行中...`,
      timestamp: Date.now(),
      isStreaming: false
    };
    
    setMessages(prev => [...prev, executionStatusMessage]);
    
    try {
      console.log('🎯 [executeAutoApiCall] 开始调用callRealAPI');
      // 执行API调用
      const executionResult = await callRealAPI(apiCall);
      console.log('✅ [executeAutoApiCall] callRealAPI返回结果:', executionResult);
      
      // 显示执行结果
      const executionResultMessage: Message = {
        id: `execution-result-${Date.now()}`,
        type: 'assistant',
        content: `✅ **自动执行完成**

📊 **执行结果**:
\`\`\`json
${JSON.stringify(executionResult, null, 2)}
\`\`\`

🎁 **结果分析**: ${executionResult.success ? '执行成功' : '执行失败'}

👉 **下一步**: 正在基于执行结果生成后续建议...`,
        timestamp: Date.now(),
        isStreaming: false
      };
      
      setMessages(prev => [...prev, executionResultMessage]);
      
      console.log('🔄 [executeAutoApiCall] 准备反馈执行结果');
      // 自动反馈执行结果给AI进行后续分析
      setTimeout(() => {
        console.log('🔄 [executeAutoApiCall] 开始调用handleAutoFeedback');
        handleAutoFeedback(executionResult, { next_step: nextStep });
      }, 1000);
      
    } catch (error) {
      console.error('❌ [executeAutoApiCall] API调用执行失败:', error);
      
      const errorMessage: Message = {
        id: `execution-error-${Date.now()}`,
        type: 'assistant',
        content: `❌ **自动执行失败**

⚠️ **错误信息**: ${error}

👉 请手动执行或提供更多信息。`,
        timestamp: Date.now(),
        isStreaming: false
      };
      
      setMessages(prev => [...prev, errorMessage]);
    }
  };
  
  // 调用真实API（替换模拟逻辑）
  const callRealAPI = async (apiCall: any) => {
    console.log('🚀 调用真实API:', apiCall);
    
    const { method, endpoint, payload } = apiCall;
    
    // 构造完整的URL - 如果endpoint是相对路径，则添加模拟网管系统的基础URL
    const baseUrl = 'http://localhost:8080';
    const fullUrl = endpoint.startsWith('http') ? endpoint : `${baseUrl}${endpoint.startsWith('/api/v1/') ? endpoint : '/api/v1' + endpoint}`;
    
    console.log('🌐 完整URL:', fullUrl);
    
    try {
      const response = await fetch(fullUrl, {
        method: method,
        headers: {
          'Content-Type': 'application/json',
        },
        body: method !== 'GET' ? JSON.stringify(payload) : undefined,
      });
      
      const result = await response.json();
      
      return {
        success: response.ok,
        status_code: response.status,
        data: result,
        timestamp: new Date().toISOString(),
        api_endpoint: fullUrl,
        method: method
      };
      
    } catch (error) {
      return {
        success: false,
        error: String(error),
        timestamp: new Date().toISOString(),
        api_endpoint: fullUrl,
        method: method
      };
    }
  };
  
  // 执行自动命令（旧版本兼容）
  const executeAutoCommand = async (autoCommand: any, messageId: string) => {
    console.log('🚀 执行自动命令（旧版本）:', autoCommand);
    
    // 模拟等待时间
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    // 模拟不同API的执行结果
    const endpoint = autoCommand.api_endpoint.toLowerCase();
    const targetIp = autoCommand.parameters?.target_ip || '192.168.1.100';
    
    if (endpoint.includes('smb')) {
      return {
        status: 'success',
        target_ip: targetIp,
        timestamp: new Date().toISOString(),
        test_results: {
          connectivity: {
            reachable: true,
            latency: '8ms',
            status: 'ok'
          },
          smb_service: {
            running: false,
            port_445_open: false,
            service_name: 'Server',
            status: 'stopped'
          },
          firewall: {
            smb_allowed: false,
            port_445_blocked: true,
            status: 'blocking'
          }
        },
        diagnosis: 'SMB服务未启动且防火墙阻止445端口访问',
        recommendations: ['启动SMB服务', '配置防火墙允许端口45'],
        auto_fix_available: true
      };
    } else if (endpoint.includes('connectivity')) {
      return {
        status: 'success',
        target_ip: targetIp,
        timestamp: new Date().toISOString(),
        connectivity_tests: {
          ping: {
            reachable: true,
            avg_latency: '12ms',
            packet_loss: '0%'
          },
          traceroute: {
            hops: 3,
            path: ['192.168.1.1', '192.168.1.50', targetIp]
          }
        },
        diagnosis: '网络连通性正常',
        next_check: '检查目标服务是否正常运行'
      };
    } else {
      // 通用的成功响应
      return {
        status: 'success',
        target_ip: targetIp,
        timestamp: new Date().toISOString(),
        message: 'API调用成功',
        data: autoCommand.parameters
      };
    }
  };
  
  // 自动反馈执行结果
  const handleAutoFeedback = async (executionResult: any, originalDiagnosis: any) => {
    console.log('🔄 [handleAutoFeedback] 开始自动反馈执行结果');
    console.log('🔄 [handleAutoFeedback] executionResult:', executionResult);
    console.log('🔄 [handleAutoFeedback] originalDiagnosis:', originalDiagnosis);
    
    if (!session) {
      console.error('❌ [handleAutoFeedback] 无法反馈，缺少会话信息');
      return;
    }
    
    const feedbackContent = `执行结果反馈：

原始诊断：${originalDiagnosis.analysis || '无'}

执行结果：
${JSON.stringify(executionResult, null, 2)}

请基于上述执行结果给出下一步的处理建议。`;
    
    try {
      // 发送反馈给AI - 直接调用现有的流式发送逻辑
      const sessionId = session.id || session.session_id;
      if (!sessionId) {
        console.error('❌ [handleAutoFeedback] 无法发送反馈，会话 ID 为空');
        return;
      }
      
      console.log('🔄 [handleAutoFeedback] 正在发送执行结果反馈给AI...');
      console.log('🔄 [handleAutoFeedback] session_id:', sessionId);
      console.log('🔄 [handleAutoFeedback] message_type: execution_result');
      console.log('🔄 [handleAutoFeedback] execution_data:', executionResult);
      
      // 直接调用 diagnosisService.streamChat
      const request: StreamChatRequest = {
        message: feedbackContent,
        message_type: 'execution_result',
        context: {
          timestamp: new Date().toISOString(),
          is_execution_result: true,
          execution_data: executionResult,
          original_diagnosis: originalDiagnosis
        }
      };
      
      console.log('📦 [handleAutoFeedback] 请求包:', JSON.stringify(request, null, 2));
      
      // 显示反馈状态
      const feedbackStatusMessage: Message = {
        id: `feedback-status-${Date.now()}`,
        type: 'assistant',
        content: '🔄 **正在基于执行结果生成后续建议...**\n\n⏳ 请稍候，正在分析执行结果...',
        timestamp: Date.now(),
        isStreaming: false
      };
      
      setMessages(prev => [...prev, feedbackStatusMessage]);
      
      // 发送反馈请求
      const response = await diagnosisService.streamChat(sessionId, request);
      
      // 创建新的流式消息
      const followupStreamingMessageId = `followup-streaming-${Date.now()}`;
      setStreamingMessageId(followupStreamingMessageId);
      setStreamingContent('🤔 正在分析执行结果...');
      setStreaming(true);
      
      // 添加新的流式消息
      const followupMessage: Message = {
        id: followupStreamingMessageId,
        type: 'assistant',
        content: '🤔 正在分析执行结果...',
        timestamp: Date.now(),
        isStreaming: true
      };
      
      setMessages(prev => [...prev, followupMessage]);
      
      // 处理流式响应
      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('无法获取流式响应读取器');
      }
      
      let followupContent = '';
      const decoder = new TextDecoder();
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          console.log('🔄 反馈流式响应完成');
          break;
        }
        
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');
        
        for (const line of lines) {
          if (line.startsWith('data: ') && line.trim() !== 'data: [DONE]') {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'token') {
                followupContent += data.token || '';
                setStreamingContent(followupContent);
                setMessages(prev => 
                  prev.map(msg => 
                    msg.id === followupStreamingMessageId
                      ? { ...msg, content: followupContent }
                      : msg
                  )
                );
              } else if (data.type === 'complete') {
                console.log('✅ 后续建议生成完成');
                
                // 检查后续建议是否需要自动执行
                await handleAutoExecution(followupContent, followupStreamingMessageId);
                
                setMessages(prev => 
                  prev.map(msg => 
                    msg.id === followupStreamingMessageId
                      ? { ...msg, isStreaming: false, content: followupContent }
                      : msg
                  )
                );
                break;
              } else if (data.type === 'error') {
                throw new Error(data.message || '处理反馈时出错');
              }
            } catch (e) {
              console.warn('⚠️ 解析反馈流式数据失败:', e);
            }
          }
        }
      }
      
    } catch (error) {
      console.error('❌ 反馈失败:', error);
      
      const errorMessage: Message = {
        id: `feedback-error-${Date.now()}`,
        type: 'assistant',
        content: `❌ **反馈失败**

⚠️ **错误信息**: ${error}

请手动输入后续问题或重新开始诊断。`,
        timestamp: Date.now(),
        isStreaming: false
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setStreaming(false);
      setStreamingContent('');
      setStreamingMessageId('');
    }
  };
  const [streaming, setStreaming] = useState(false);
  const [forceUpdate, setForceUpdate] = useState(0); // 强制重新渲染
  const [streamingContent, setStreamingContent] = useState<string>(''); // 流式内容
  const [streamingMessageId, setStreamingMessageId] = useState<string>(''); // 流式消息ID
  const [inputDisabled, setInputDisabled] = useState(false); // 明确的输入框禁用状态
  const [currentStreamingState, setCurrentStreamingState] = useState<{
    phase: 'thinking' | 'searching' | 'analyzing' | 'generating' | 'complete';
    progress: number;
    currentStep?: string;
    details?: string;
  } | null>(null); // 当前流式状态
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<any>(null); // 输入框引用

  // 状态监听和自动恢复机制
  useEffect(() => {
    const checkStates = () => {
      const isBlocked = streaming || loading;
      setInputDisabled(isBlocked);
      
      if (!isBlocked && inputRef.current) {
        // 确保输入框可用
        inputRef.current.focus();
      }
      
      // 移除频繁的状态检查日志以避免控制台污染
      // console.log('🔍 状态检查:', { streaming, loading, inputDisabled: isBlocked });
    };
    
    // 每500ms检查一次状态
    const interval = setInterval(checkStates, 500);
    
    return () => clearInterval(interval);
  }, [streaming, loading]);
  
  // 专门监听消息变化，检测AI回复完成
  useEffect(() => {
    const lastMessage = messages[messages.length - 1];
    if (lastMessage && lastMessage.type === 'assistant' && !lastMessage.isStreaming) {
      console.log('🎯 检测到AI回复完成，确保状态重置');
      
      // 延迟检查并重置状态
      setTimeout(() => {
        if (streaming || loading) {
          console.log('⚠️ 检测到状态异常，自动修复');
          setStreaming(false);
          setLoading(false);
          setStreamingContent('');
          setStreamingMessageId('');
          setInputDisabled(false);
        }
      }, 1000); // 1秒后检查
    }
  }, [messages, streaming, loading]);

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

  const handleTestOllamaStream = async () => {
    console.log('🧪 开始测试Ollama直接流式响应');
    setLoading(true);
    setStreaming(true);
    
    // 清空当前的流式内容
    setStreamingContent('');
    const testMessageId = 'ollama-test-' + Date.now();
    setStreamingMessageId(testMessageId);
    
    // 添加测试消息
    const testMessage: Message = {
      id: testMessageId,
      type: 'assistant',
      content: '🧪 开始Ollama直接测试...',
      timestamp: Date.now(),
      isStreaming: true
    };
    
    setMessages(prev => [...prev, testMessage]);
    
    try {
      const response = await fetch('http://localhost:8000/api/v1/diagnosis/test-ollama-stream', {
        method: 'GET',
        headers: {
          'Accept': 'text/event-stream',
          'Cache-Control': 'no-cache'
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('无法获取流式响应读取器');
      }
      
      let testContent = '';
      const decoder = new TextDecoder();
      
      console.log('🧪 开始读取Ollama流式响应...');
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          console.log('🧪 Ollama流式响应完成');
          break;
        }
        
        const chunk = decoder.decode(value, { stream: true });
        console.log('🧪 收到chunk:', chunk);
        
        // 处理SSE数据
        const lines = chunk.split('\n');
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              console.log('🧪 解析SSE数据:', data);
              
              if (data.type === 'token') {
                testContent += data.token;
                setStreamingContent(testContent);
                // 实时更新消息
                setMessages(prev => 
                  prev.map(msg => 
                    msg.id === testMessageId
                      ? { ...msg, content: testContent }
                      : msg
                  )
                );
              } else if (data.type === 'complete') {
                console.log('🧪 Ollama测试完成:', data);
                const finalContent = testContent + `

✅ 测试完成！
- 总耗时: ${data.total_time?.toFixed(2)}s
- 首个token时间: ${data.time_to_first_token?.toFixed(2)}s
- 总token数: ${data.total_tokens}`;
                setStreamingContent(finalContent);
                setMessages(prev => 
                  prev.map(msg => 
                    msg.id === testMessageId
                      ? { ...msg, content: finalContent, isStreaming: false }
                      : msg
                  )
                );
              } else if (data.type === 'error') {
                throw new Error(data.message);
              }
            } catch (e) {
              console.log('🧪 非JSON行，忽略:', line);
            }
          }
        }
      }
      
    } catch (error: any) {
      console.error('🧪 Ollama测试失败:', error);
      const errorContent = `❌ Ollama测试失败: ${error.message}`;
      setStreamingContent(errorContent);
      setMessages(prev => 
        prev.map(msg => 
          msg.id === testMessageId
            ? { ...msg, content: errorContent, isStreaming: false }
            : msg
        )
      );
    } finally {
      console.log('🧪 Ollama测试状态重置');
      setLoading(false);
      setStreaming(false);
      setStreamingMessageId('');
      setStreamingContent('');
      
      // 延迟确保状态重置
      setTimeout(() => {
        setStreaming(false);
        setLoading(false);
      }, 100);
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
    
    let noDataTimeout: NodeJS.Timeout | null = null;  // 在函数开始处声明
    let streamCompleted = false;  // 提前声明完成标志

    try {
      // 智能识别消息类型和上下文
      const isExecutionResult = detectExecutionResult(userMessage.content, messages);
      const lastAssistantMessage = messages.filter(m => m.type === 'assistant').pop();
      const sessionContext = buildSessionContext(messages, lastAssistantMessage);
      
      console.log('🧠 消息类型识别结果:', {
        userInput: userMessage.content,
        isExecutionResult: isExecutionResult,
        messageType: isExecutionResult ? 'execution_result' : 'user',
        sessionContext: sessionContext
      });
      
      const request: StreamChatRequest = {
        message: userMessage.content,
        message_type: isExecutionResult ? 'execution_result' : 'user',
        context: {
          timestamp: new Date().toISOString(),
          is_execution_result: isExecutionResult,
          session_context: sessionContext,
          last_step: lastAssistantMessage?.metadata?.next_step || null,
          step_count: sessionContext.step_count || 0
        }
      };

      console.log('📞 发送请求:', request);
      console.log('🎯 会话ID:', sessionId);
      console.log('🔗 请求URL:', `/api/v1/diagnosis/sessions/${sessionId}/stream`);
      
      // 直接尝试流式端点，曾时跳过测试端点
      console.log('⏳ 正在发送流式请求...');
      // 使用强化的fetch reader，减少缓冲问题
      console.log('⏳ 使用强化的fetch处理流式请求...');
      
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
      let isThinking = true;
      let tokenCount = 0;
      let lastChunkTime = Date.now();
      
      // 设置超时检查，如果30秒内没有数据，自动结束
      const resetTimeout = () => {
        if (noDataTimeout) clearTimeout(noDataTimeout);
        noDataTimeout = setTimeout(() => {
          console.log('⏰ 流式响应超时，强制结束');
          streamCompleted = true;
        }, 600000);  // 10分钟超时（适配Ollama首次加载模型的时间）
      };
      
      resetTimeout();  // 初始设置超时

      console.log('🔄 开始读取流式数据...');
      
      while (true && !streamCompleted) {
        console.log('🔁 等待下一个chunk...');
        
        try {
          const { done, value } = await reader.read();
          
          const currentTime = Date.now();
          const timeSinceLastChunk = currentTime - lastChunkTime;
          console.log(`⏱️ 上次chunk距现在: ${timeSinceLastChunk}ms`);
          lastChunkTime = currentTime;
          resetTimeout();  // 每次收到数据时重置超时
          
          if (done) {
            console.log('✅ 流式数据读取完成');
            streamCompleted = true;
            break;
          }

          const chunk = new TextDecoder().decode(value);
          chunkBuffer += chunk;
          // 已删除无意义的数据块日志打印
          
          // 即时处理可能跨越多个chunk的完整行
          const lines = chunkBuffer.split('\n');
          chunkBuffer = lines.pop() || '';

          let currentEvent = '';
          for (const line of lines) {
            // 忽略空行和注释行（心跳）
            if (!line.trim() || line.startsWith(':')) {
              continue;
            }
            
            if (line.startsWith('event: ')) {
              // 记录事件类型
              currentEvent = line.slice(7).trim();
              console.log('📌 收到SSE事件类型:', currentEvent);
            } else if (line.startsWith('data: ')) {
              const data = line.slice(6);
              if (data === '[DONE]') {
                console.log('🏁 收到完成信号');
                streamCompleted = true;
                break;
              }

              try {
                const event = JSON.parse(data);
                // 如果有事件类型，添加到事件对象中（但不覆盖已有的type）
                if (currentEvent && !event.type) {
                  event.type = currentEvent;
                }
                
                // 如果没有type但有status字段，说明这是thinking事件
                if (!event.type && event.status) {
                  event.type = 'thinking';
                }
                
                // 记录所有事件以便调试
                console.log(`📦 收到事件: ${event.type || '未知'}`, event);
                
                switch (event.type) {
                  case 'heartbeat':
                    // 处理心跳事件 - 更新等待提示
                    console.log(`💓 心跳: ${event.message}`);
                    setStreamingContent(prev => {
                      const baseMessage = prev.split('\n')[0]; // 保留基础消息
                      return `${baseMessage}\n\n⏳ ${event.message}`;
                    });
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: streamingContent }
                          : msg
                      )
                    );
                    break;
                    
                  case 'agent_call':
                    // 显示智能体调用信息
                    const agentCallMessage = `🤖 **调用智能体**: ${event.agent_name || event.agent_id}

🎯 **正在执行**: ${event.action || '处理中'}

${event.message || ''}`;
                    
                    setStreamingContent(agentCallMessage);
                    setCurrentStreamingState({
                      phase: 'analyzing',
                      progress: event.progress || 30,
                      currentStep: `🤖 ${event.agent_name}`,
                      details: event.action || '处理中'
                    });
                    
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: agentCallMessage, streamingState: currentStreamingState || undefined }
                          : msg
                      )
                    );
                    break;
                    
                  case 'step_update':
                    // 显示步骤更新信息
                    const stepUpdateMessage = `✅ **${event.step}**

${event.message || ''}`;
                    
                    setStreamingContent(stepUpdateMessage);
                    setCurrentStreamingState({
                      phase: 'analyzing',
                      progress: event.progress || 50,
                      currentStep: event.step || '处理中',
                      details: event.message || ''
                    });
                    
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: stepUpdateMessage, streamingState: currentStreamingState || undefined }
                          : msg
                      )
                    );
                    break;
                    
                  case 'classification':
                    // 显示问题分类结果
                    const classificationMessage = `🎯 **问题分类完成**

📊 **诊断类型**: ${event.diagnosis_type || '通用诊断'}
🎯 **置信度**: ${((event.confidence || 0) * 100).toFixed(1)}%

📝 **分析原因**: ${event.reasoning || '无'}`;
                    
                    setStreamingContent(classificationMessage);
                    setCurrentStreamingState({
                      phase: 'analyzing',
                      progress: 35,
                      currentStep: '🎯 问题分类完成',
                      details: `类型: ${event.diagnosis_type}`
                    });
                    
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: classificationMessage, streamingState: currentStreamingState || undefined }
                          : msg
                      )
                    );
                    break;
                  
                  case 'thinking':
                    // 增强的思考状态显示
                    const status = event.status;
                    const progress = event.progress || 0;
                    const thinkingMessage = event.message || '正在思考...';
                    
                    // 根据不同状态设置处理阶段
                    let phase: 'thinking' | 'searching' | 'analyzing' | 'generating' | 'complete' = 'thinking';
                    let currentStep = thinkingMessage;
                    let details = '';
                    
                    if (status === 'knowledge_search') {
                      phase = 'searching';
                      currentStep = '🔍 正在检索知识库...';
                      details = '查找相关的诊断文档和知识';
                    } else if (status === 'knowledge_found') {
                      phase = 'analyzing';
                      currentStep = '📚 知识库检索完成';
                      details = '找到相关文档，正在分析内容';
                    } else if (status === 'no_knowledge') {
                      phase = 'analyzing';
                      currentStep = '🤔 使用通用知识进行分析';
                      details = '未找到相关知识文档，使用AI通用能力';
                    } else if (status === 'ai_analyzing') {
                      phase = 'generating';
                      currentStep = '🤖 AI正在生成建议...';
                      details = '调用大语言模型进行深度分析';
                    } else {
                      currentStep = `🤔 ${thinkingMessage}`;
                    }
                    
                    // 更新流式状态
                    const streamingState = {
                      phase,
                      progress,
                      currentStep,
                      details
                    };
                    
                    setCurrentStreamingState(streamingState);
                    
                    // 构建思考阶段的显示内容
                    const thinkingContent = `${currentStep}${details ? `\n\n📝 ${details}` : ''}`;
                    
                    setStreamingContent(thinkingContent);
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: thinkingContent, streamingState }
                          : msg
                      )
                    );
                    break;
                    
                  case 'token':
                    tokenCount++;
                    // 只在token数量达到某些里程碑时打印
                    if (tokenCount % 50 === 0 || tokenCount === 1) {
                      console.log(`🔢 已接收${tokenCount}个token，累计内容长度:`, assistantContent.length + (event.token?.length || 0));
                    }
                    
                    if (isThinking) {
                      console.log('🔄 切换到token输出阶段');
                      isThinking = false;
                      assistantContent = '';
                      
                      // 更新为生成阶段
                      setCurrentStreamingState({
                        phase: 'generating',
                        progress: 50,
                        currentStep: '📝 AI正在生成回答...',
                        details: '正在逐字生成详细的诊断建议'
                      });
                    }
                    
                    assistantContent += event.token || '';
                    
                    // 更新生成进度（基于token数量估算）
                    const estimatedProgress = Math.min(50 + Math.floor(tokenCount / 10), 95);
                    setCurrentStreamingState(prev => prev ? {
                      ...prev,
                      progress: estimatedProgress,
                      details: `已生成 ${tokenCount} 个字符，继续中...`
                    } : null);
                    
                    setStreamingContent(assistantContent);
                    setMessages(prev => {
                      const updated = prev.map(msg => {
                        if (msg.id === currentStreamingMessageId) {
                          return { 
                            ...msg, 
                            content: assistantContent,
                            streamingState: currentStreamingState || undefined
                          };
                        }
                        return msg;
                      });
                      return updated;
                    });
                    break;
                    
                  case 'action_plan':
                    console.log('🎯 收到完整计划:', event.action_plan || event);
                    // 为兼容性，处理旧的action_plan格式
                    const actionPlanContent = formatActionPlanContent(event);
                    assistantContent = actionPlanContent;
                    setStreamingContent(assistantContent); // 更新流式内容
                    // 也处理执行步骤
                    if (event.next_steps && Array.isArray(event.next_steps)) {
                      event.next_steps.forEach((step: any) => {
                        executionSteps.push({
                          step_id: step.step_id || `step_${Date.now()}`,
                          description: step.description || '未知步骤',
                          command: step.command || '',
                          type: step.action_type || 'manual',
                          tips: step.tips || ''
                        });
                      });
                    }
                    break;

                case 'next_step':
                    console.log('🎯 收到下一步建议:', event.analysis, event.next_step?.description);
                    console.log('🔍 next_step事件完整数据:', JSON.stringify(event, null, 2));
                    console.log('🔍 next_step.execution_type:', event.next_step?.execution_type);
                    console.log('🔍 next_step.api_call:', event.next_step?.api_call);
                    
                    // 根据逐步引导式诊断架构，显示下一步具体操作
                    const nextStepContent = formatNextStepContent(event);
                    
                    // 更新消息内容为下一步建议
                    assistantContent = nextStepContent;
                    setStreamingContent(assistantContent);
                    
                    // 存储next_step事件信息以供后续自动执行使用
                    const nextStepEvent = {
                      ...event,
                      _stored_at: Date.now() // 添加时间戳用于调试
                    };
                    
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { 
                              ...msg, 
                              content: assistantContent,
                              metadata: { 
                                next_step: nextStepEvent,  // 存储完整的next_step事件数据
                                step_count: event.session_context?.step_count || 1
                              }
                            }
                          : msg
                      )
                    );
                    
                    // 检查是否需要自动执行
                    if (event.next_step?.execution_type === 'auto' && event.next_step?.api_call) {
                      console.log('📍 检测到自动执行API调用，将在complete事件后触发');
                      console.log('📍 API调用详情:', event.next_step.api_call);
                      // 存储自动执行信息以供后续使用
                      pendingAutoExecution.current = {
                        nextStep: event.next_step,
                        messageId: currentStreamingMessageId,
                        timestamp: Date.now()
                      };
                    } else {
                      console.log('❌ 不需要自动执行：');
                      console.log('  - execution_type:', event.next_step?.execution_type);
                      console.log('  - api_call 存在:', !!event.next_step?.api_call);
                      if (event.next_step?.api_call) {
                        console.log('  - api_call 内容:', event.next_step.api_call);
                      }
                    }
                    break;
                    
                  case 'complete':
                    console.log('✅ 模型输出完成，总token数:', tokenCount, '最终内容长度:', assistantContent.length);
                    streamCompleted = true;  // 设置完成标志
                    
                    // 更新为完成状态
                    setCurrentStreamingState({
                      phase: 'complete',
                      progress: 100,
                      currentStep: '✅ 诊断完成',
                      details: `共生成 ${tokenCount} 个字符的详细建议`
                    });
                    
                    // 检查是否有待执行的自动执行
                    if (pendingAutoExecution.current) {
                      console.log('🚀 发现待执行的自动执行，立即执行');
                      const { nextStep, messageId } = pendingAutoExecution.current;
                      // 清理待执行信息
                      pendingAutoExecution.current = null;
                      // 立即执行自动API调用
                      setTimeout(() => executeAutoApiCall(nextStep, messageId), 100);
                    } else {
                      // 如果没有待执行的自动执行，尝试传统方式
                      await handleAutoExecution(assistantContent, currentStreamingMessageId);
                    }
                    
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { 
                              ...msg, 
                              isStreaming: false,
                              content: assistantContent || msg.content,
                              metadata: executionSteps.length > 0 ? { execution_steps: executionSteps } : undefined,
                              streamingState: {
                                phase: 'complete',
                                progress: 100,
                                currentStep: '✅ 诊断完成',
                                details: `共生成 ${tokenCount} 个字符的详细建议`
                              }
                            }
                          : msg
                      )
                    );
                    break;
                    
                  case 'error':
                    console.error('❌ 收到错误:', event.message);
                    streamCompleted = true;  // 错误时也要结束流
                    message.error(event.message || '处理出错');
                    setMessages(prev => 
                      prev.map(msg => 
                        msg.id === currentStreamingMessageId
                          ? { ...msg, content: `❌ 错误: ${event.message || '处理失败'}`, isStreaming: false }
                          : msg
                      )
                    );
                    break;
                    
                  default:
                    // 处理没有type字段的原始token数据
                    if (event.content && typeof event.content === 'string') {
                      // 已删除原始token的详细日志
                      // 将其视为token流数据处理
                      assistantContent += event.content;
                      setStreamingContent(assistantContent);
                    } else if (event.type) {
                      // 只有在明确有type字段且不在已知类型中时才打印警告
                      console.warn('⚠️ 未知事件类型:', event.type, event);
                    }
                    // 如果既没有type也没有content，静默忽略（可能是心跳或其他控制消息）
                    break;
                }
                
                // 在处理完数据后重置事件类型，准备处理下一个事件
                currentEvent = '';
                
              } catch (e) {
                console.warn('⚠️ 解析流式数据失败 (实时):', e, '原始数据:', data);
              }
            } else if (line.trim()) {
              // 非data行，通常是event行或空行，可以忽略
            }
          }
        } catch (readError) {
          console.error('❌ 读取流式数据时出错:', readError);
          streamCompleted = true;
          break;
        }
        
        // 每次处理完数据后，强制等待一小段时间再继续，确保响应式更新
        await new Promise(resolve => setTimeout(resolve, 10));
      }
      
      console.log('🏁 流式处理循环结束，总token数:', tokenCount, 'streamCompleted:', streamCompleted);
      
      // 处理缓存中剩余的数据
      if (chunkBuffer.trim()) {
        console.log('📋 处理剩余数据长度:', chunkBuffer.length);
      }

      // 确保消息被标记为完成
      setMessages(prev => 
        prev.map(msg => 
          msg.id === currentStreamingMessageId && msg.isStreaming
            ? { 
                ...msg, 
                isStreaming: false,
                content: assistantContent || msg.content,
                metadata: executionSteps.length > 0 ? { execution_steps: executionSteps } : undefined
              }
            : msg
        )
      );

      console.log('💬 最终模型输出完成，内容长度:', assistantContent.length, '字符');

    } catch (error: any) {
      console.error('发送消息失败:', error);
      message.error(error.message || '发送消息失败');
    } finally {
      console.log('🛠️ 强制重置所有状态');
      if (noDataTimeout) clearTimeout(noDataTimeout);  // 清理超时器
      
      // 立即重置状态
      setStreaming(false);
      setLoading(false);  // 确保加载状态也被重置
      setStreamingContent(''); // 清空流式内容
      setStreamingMessageId(''); // 清空流式消息ID
      setCurrentStreamingState(null); // 清空流式状态
      
      // 多次重置以确保状态更新生效
      setTimeout(() => {
        console.log('🔄 延迟重置状态确认 - 第1次');
        setStreaming(false);
        setLoading(false);
        setCurrentStreamingState(null);
      }, 50);
      
      setTimeout(() => {
        console.log('🔄 延迟重置状态确认 - 第2次');
        setStreaming(false);
        setLoading(false);
        setStreamingContent('');
        setStreamingMessageId('');
        setCurrentStreamingState(null);
      }, 200);
      
      setTimeout(() => {
        console.log('🔄 延迟重置状态确认 - 最终');
        setStreaming(false);
        setLoading(false);
        setCurrentStreamingState(null);
        // 强制重新渲染
        setForceUpdate(prev => prev + 1);
      }, 500);
    }
  };

  const handleForceReset = () => {
    console.log('🔄 用户手动重置状态');
    setStreaming(false);
    setLoading(false);
    setStreamingContent('');
    setStreamingMessageId('');
    setInputDisabled(false);
    setCurrentStreamingState(null);
    
    // 立即聚焦输入框
    setTimeout(() => {
      if (inputRef.current) {
        inputRef.current.focus();
      }
    }, 100);
    
    message.success('界面状态已重置，可以继续输入');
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
              {/* 流式状态显示 */}
              {msg.isStreaming && (msg.streamingState || currentStreamingState) && (
                <div style={{ marginBottom: 12 }}>
                  <Space direction="vertical" style={{ width: '100%' }} size="small">
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      {(msg.streamingState?.phase || currentStreamingState?.phase) !== 'complete' ? (
                        <SyncOutlined spin style={{ color: '#1890ff' }} />
                      ) : (
                        <CheckCircleOutlined style={{ color: '#52c41a' }} />
                      )}
                      <Typography.Text strong style={{ fontSize: 12 }}>
                        {msg.streamingState?.currentStep || currentStreamingState?.currentStep}
                      </Typography.Text>
                    </div>
                    <Progress 
                      percent={msg.streamingState?.progress || currentStreamingState?.progress || 0}
                      size="small"
                      strokeColor={{
                        '0%': '#108ee9',
                        '100%': '#87d068',
                      }}
                      format={(percent) => (
                        <span style={{ fontSize: 10 }}>{percent}%</span>
                      )}
                    />
                    {(msg.streamingState?.details || currentStreamingState?.details) && (
                      <Typography.Text type="secondary" style={{ fontSize: 11 }}>
                        {msg.streamingState?.details || currentStreamingState?.details}
                      </Typography.Text>
                    )}
                  </Space>
                </div>
              )}
              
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
          {(streaming || loading) && (
            <span style={{ marginLeft: 8, color: '#1890ff' }}>
              {streaming ? '💬 正在对话...' : '🔄 加载中...'}
            </span>
          )}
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
            ref={inputRef}
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="描述您遇到的问题或输入命令执行结果..."
            autoSize={{ minRows: 1, maxRows: 4 }}
            disabled={inputDisabled}
            style={{ 
              flex: 1,
              backgroundColor: inputDisabled ? '#f5f5f5' : 'white',
              cursor: inputDisabled ? 'not-allowed' : 'text'
            }}
          />
          <Button
            type="default"
            icon={<ThunderboltOutlined />}
            onClick={handleTestOllamaStream}
            loading={streaming}
            disabled={streaming}
            size="small"
            style={{ height: 32 }}
          >
            测试Ollama
          </Button>
          <Button
            type="default"
            danger
            onClick={handleForceReset}
            disabled={!streaming && !loading && !inputDisabled}
            size="small"
            style={{ height: 32 }}
            title="如果界面卡住，点击重置"
          >
            {(streaming || loading || inputDisabled) ? '重置' : '正常'}
          </Button>
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSendMessage}
            loading={streaming || loading}
            disabled={!inputValue.trim() || inputDisabled}
          >
            {streaming ? '发送中...' : '发送'}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;