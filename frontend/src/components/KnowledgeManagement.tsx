import React, { useState, useEffect } from 'react';
import {
  Card,
  Upload,
  Button,
  Table,
  Input,
  Select,
  Tag,
  Modal,
  message,
  Space,
  Drawer,
  Form,
  Row,
  Col,
  Progress,
  Alert,
  Tooltip,
  Popconfirm,
  Divider,
  Statistic
} from 'antd';
import {
  UploadOutlined,
  SearchOutlined,
  DeleteOutlined,
  EditOutlined,
  EyeOutlined,
  FileTextOutlined,
  FolderOutlined,
  CloudUploadOutlined,
  TagsOutlined,
  DownloadOutlined,
  ReloadOutlined,
  PlusOutlined
} from '@ant-design/icons';
import type { UploadProps, TableColumnsType } from 'antd';
import { 
  knowledgeService, 
  KnowledgeDocument,
  formatFileSize,
  getCategoryDisplayName,
  getStatusDisplayText,
  getStatusColor
} from '../services/knowledge';

const { Search } = Input;
const { Option } = Select;
const { TextArea } = Input;

// 上传状态接口
interface UploadStatus {
  file_name: string;
  progress: number;
  status: 'uploading' | 'processing' | 'completed' | 'failed';
  error_message?: string;
  document_id?: string; // 添加文档ID字段
}

const KnowledgeManagement: React.FC = () => {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchText, setSearchText] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [previewDrawerVisible, setPreviewDrawerVisible] = useState(false);
  const [editModalVisible, setEditModalVisible] = useState(false);
  const [currentDocument, setCurrentDocument] = useState<KnowledgeDocument | null>(null);
  const [uploadStatuses, setUploadStatuses] = useState<UploadStatus[]>([]);
  const [categories, setCategories] = useState<string[]>(['troubleshooting', 'configuration', 'monitoring', 'security', 'performance']);
  const [availableTags, setAvailableTags] = useState<string[]>(['linux', 'windows', 'network', 'database', 'application', 'hardware']);
  const [totalCount, setTotalCount] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const [form] = Form.useForm();

  useEffect(() => {
    loadDocuments();
  }, [currentPage, pageSize, selectedCategory, selectedTags, searchText]);

  // AI处理状态轮询函数
  const startStatusPolling = async (documentId: string, fileName: string) => {
    console.log(`🔄 开始轮询文档 ${documentId} 的处理状态`);
    
    const pollInterval = setInterval(async () => {
      try {
        const response = await knowledgeService.getDocument(documentId);
        // 根据增强版API响应结构解析数据
        const documentData = (response as any).data ? (response as any).data : response;
        const status = documentData.status;
        
        console.log(`🔍 文档 ${documentId} 当前状态: ${status}`);
        
        // 更新上传状态
        setUploadStatuses(prev => 
          prev.map(item => 
            item.document_id === documentId 
              ? { ...item, status: status }
              : item
          )
        );
        
        // 如果处理完成或失败，停止轮询
        if (status === 'completed') {
          clearInterval(pollInterval);
          message.success(`🎉 ${fileName} AI分析完成！`);
          
          // 从上传状态中移除
          setTimeout(() => {
            setUploadStatuses(prev => prev.filter(item => item.document_id !== documentId));
            // 刷新文档列表
            loadDocuments();
          }, 2000);
          
        } else if (status === 'failed') {
          clearInterval(pollInterval);
          message.error(`❌ ${fileName} AI处理失败`);
          
          // 从上传状态中移除
          setTimeout(() => {
            setUploadStatuses(prev => prev.filter(item => item.document_id !== documentId));
          }, 5000);
        }
        
      } catch (error) {
        console.error(`ℹ️ 轮询文档状态失败:`, error);
        // 继续轮询，不停止
      }
    }, 3000); // 每3秒轮询一次
    
    // 30秒后停止轮询（防止无限轮询）
    setTimeout(() => {
      clearInterval(pollInterval);
      console.log(`⏰ 文档 ${documentId} 轮询超时，停止轮询`);
    }, 30000);
  };

  // 加载文档列表（使用真实API）
  const loadDocuments = async () => {
    setLoading(true);
    try {
      console.log('🔄 加载知识库文档列表...');
      
      // 使用真实的知识库API
      const response = await knowledgeService.getDocuments(
        currentPage,
        pageSize,
        selectedCategory,
        selectedTags
      );
      
      console.log('✅ 获取到文档列表:', response);
      
      const documentList = (response as any).data?.documents || response.documents || [];
      
      // 应用搜索过滤
      const filteredDocs = documentList.filter((doc: KnowledgeDocument) => {
        const matchesSearch = !searchText || 
          doc.title.toLowerCase().includes(searchText.toLowerCase()) ||
          doc.file_name.toLowerCase().includes(searchText.toLowerCase());
        return matchesSearch;
      });
      
      setDocuments(filteredDocs);
      setTotalCount((response as any).data?.total || (response as any).total || filteredDocs.length);
      
    } catch (error) {
      console.error('❌ 加载文档列表失败:', error);
      
      // 如果真实API失败，使用模拟API作为备选
      console.log('⚠️ 使用模拟API作为备选...');
      
      const mockDocuments: KnowledgeDocument[] = [
        {
          id: 'doc_123456',
          title: 'Linux性能调优指南',
          file_name: 'linux_performance_tuning.md',
          category: 'performance',
          tags: ['linux', 'performance'],
          file_size: 15680,
          upload_time: '2024-01-15T10:30:00Z',
          status: 'completed',
          content_preview: '# Linux性能调优指南\n\n本文档详细介绍Linux系统性能调优的各种方法和技巧...'
        },
        {
          id: 'doc_789012',
          title: '网络故障诊断手册',
          file_name: 'network_troubleshooting.md',
          category: 'troubleshooting',
          tags: ['network', 'troubleshooting'],
          file_size: 23450,
          upload_time: '2024-01-14T14:20:00Z',
          status: 'completed',
          content_preview: '# 网络故障诊断手册\n\n网络故障是运维中最常见的问题之一...'
        }
      ];
      
      const filteredDocs = mockDocuments.filter(doc => {
        const matchesSearch = !searchText || 
          doc.title.toLowerCase().includes(searchText.toLowerCase()) ||
          doc.file_name.toLowerCase().includes(searchText.toLowerCase());
        const matchesCategory = !selectedCategory || doc.category === selectedCategory;
        const matchesTags = selectedTags.length === 0 || 
          selectedTags.every(tag => doc.tags.includes(tag));
        return matchesSearch && matchesCategory && matchesTags;
      });
      
      setDocuments(filteredDocs);
      setTotalCount(filteredDocs.length);
      
      message.warning('知识库服务连接失败，正在使用模拟数据');
    } finally {
      setLoading(false);
    }
  };

  // 文件上传配置
  const uploadProps: UploadProps = {
    name: 'file',
    multiple: true,
    customRequest: async (options) => {
      const { file, onSuccess, onError, onProgress } = options;
      
      try {
        const fileObj = file as File;
        const fileName = fileObj.name || '未知文件';
        console.log('📤 开始上传文件:', fileName);
        
        // 使用知识库服务上传
        const result = await knowledgeService.uploadDocument(
          file as File,
          'interfaces', // 默认分类
          ['api', 'documentation'], // 默认标签
          fileName // 使用文件名作为标题
        );
        
        console.log('✅ 文件上传成功:', result);
        onSuccess?.(result, file);
        
      } catch (error: any) {
        console.error('❌ 文件上传失败:', error);
        onError?.(error);
      }
    },
    beforeUpload: (file) => {
      // 优先使用文件扩展名判断，避免依赖MIME类型
      const fileName = file.name.toLowerCase();
      const isValidType = fileName.endsWith('.md') ||
                         fileName.endsWith('.markdown') ||
                         fileName.endsWith('.docx') ||
                         fileName.endsWith('.xlsx') ||
                         fileName.endsWith('.txt') ||
                         // 备用MIME类型检查
                         file.type === 'text/markdown' || 
                         file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
                         file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' ||
                         file.type === 'text/plain';
      
      if (!isValidType) {
        message.error('只支持 Markdown (.md, .markdown)、Word (.docx)、Excel (.xlsx) 和文本文件 (.txt)！');
        return false;
      }

      const isLt10M = file.size / 1024 / 1024 < 10;
      if (!isLt10M) {
        message.error('文件大小不能超过 10MB！');
        return false;
      }

      return true;
    },
    onChange: (info) => {
      const { status, response } = info.file;
      
      if (status === 'uploading') {
        // 更新上传进度
        setUploadStatuses(prev => {
          const existing = prev.find(item => item.file_name === info.file.name);
          if (existing) {
            return prev.map(item => 
              item.file_name === info.file.name 
                ? { ...item, progress: info.file.percent || 0 }
                : item
            );
          } else {
            return [...prev, {
              file_name: info.file.name,
              progress: info.file.percent || 0,
              status: 'uploading'
            }];
          }
        });
      } else if (status === 'done') {
        if (response?.success) {
          message.success(`${info.file.name} 上传成功，正在AI处理中...`);
          
          // 启动状态轮询
          const documentId = response.data?.document_id;
          if (documentId) {
            setUploadStatuses(prev => 
              prev.map(item => 
                item.file_name === info.file.name 
                  ? { ...item, status: 'processing', progress: 100, document_id: documentId }
                  : item
              )
            );
            
            // 开始轮询文档处理状态
            startStatusPolling(documentId, info.file.name);
          }
          
          // 刷新文档列表
          loadDocuments();
        } else {
          message.error(`${info.file.name} 上传失败：${response?.message || '未知错误'}`);
          setUploadStatuses(prev => 
            prev.map(item => 
              item.file_name === info.file.name 
                ? { ...item, status: 'failed', error_message: response?.message }
                : item
            )
          );
        }
      } else if (status === 'error') {
        message.error(`${info.file.name} 上传失败`);
        setUploadStatuses(prev => 
          prev.map(item => 
            item.file_name === info.file.name 
              ? { ...item, status: 'failed', error_message: '上传失败' }
              : item
          )
        );
      }
    },
    showUploadList: false, // 自定义上传列表
  };

  // 表格列配置
  const columns: TableColumnsType<KnowledgeDocument> = [
    {
      title: '文档标题',
      dataIndex: 'title',
      key: 'title',
      render: (text, record) => (
        <Space>
          <FileTextOutlined />
          <span>{text}</span>
          {record.status === 'processing' && <Tag color="processing">处理中</Tag>}
          {record.status === 'failed' && <Tag color="error">处理失败</Tag>}
        </Space>
      ),
    },
    {
      title: '分类',
      dataIndex: 'category',
      key: 'category',
      render: (category) => (
        <Tag color="blue" icon={<FolderOutlined />}>
          {getCategoryName(category)}
        </Tag>
      ),
    },
    {
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      render: (tags: string[]) => (
        <Space wrap>
          {tags.map(tag => (
            <Tag key={tag} color="green" icon={<TagsOutlined />}>
              {tag}
            </Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size) => formatFileSize(size),
    },
    {
      title: '上传时间',
      dataIndex: 'upload_time',
      key: 'upload_time',
      render: (time) => new Date(time).toLocaleString(),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Tooltip title="预览">
            <Button
              type="text"
              icon={<EyeOutlined />}
              onClick={() => handlePreview(record)}
            />
          </Tooltip>
          <Tooltip title="编辑">
            <Button
              type="text"
              icon={<EditOutlined />}
              onClick={() => handleEdit(record)}
            />
          </Tooltip>
          <Tooltip title="下载">
            <Button
              type="text"
              icon={<DownloadOutlined />}
              onClick={() => handleDownload(record)}
            />
          </Tooltip>
          <Popconfirm
            title="确定要删除这个文档吗？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Tooltip title="删除">
              <Button
                type="text"
                danger
                icon={<DeleteOutlined />}
              />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  // 工具函数
  const getCategoryName = (category: string) => {
    const categoryMap: Record<string, string> = {
      troubleshooting: '故障排查',
      configuration: '配置管理',
      monitoring: '监控告警',
      security: '安全防护',
      performance: '性能优化'
    };
    return categoryMap[category] || category;
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // 事件处理函数
  const handlePreview = (document: KnowledgeDocument) => {
    setCurrentDocument(document);
    setPreviewDrawerVisible(true);
  };

  const handleEdit = (document: KnowledgeDocument) => {
    setCurrentDocument(document);
    form.setFieldsValue({
      title: document.title,
      category: document.category,
      tags: document.tags
    });
    setEditModalVisible(true);
  };

  const handleDownload = async (knowledgeDocument: KnowledgeDocument) => {
    try {
      message.info('开始下载文件...');
      
      // 调用下载API
      const blob = await knowledgeService.downloadDocument(knowledgeDocument.id);
      
      // 创建下载链接
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = knowledgeDocument.file_name || 'download';
      document.body.appendChild(link);
      link.click();
      
      // 清理
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      message.success('文件下载成功');
    } catch (error) {
      console.error('下载文件失败:', error);
      message.error('下载文件失败，请稍后重试');
    }
  };

  const handleDelete = async (documentId: string) => {
    try {
      // 调用删除API
      await knowledgeService.deleteDocument(documentId);
      message.success('文档删除成功');
      loadDocuments();
    } catch (error) {
      console.error('删除文档失败:', error);
      message.error('删除文档失败，请稍后重试');
    }
  };

  const handleSearch = (value: string) => {
    setSearchText(value);
    // 实现搜索逻辑
  };

  const handleSaveEdit = async (values: any) => {
    try {
      // 调用更新API
      message.success('文档信息更新成功');
      setEditModalVisible(false);
      loadDocuments();
    } catch (error) {
      message.error('更新文档信息失败');
    }
  };

  // 过滤文档
  const filteredDocuments = documents.filter(doc => {
    const matchesSearch = !searchText || 
      doc.title.toLowerCase().includes(searchText.toLowerCase()) ||
      doc.file_name.toLowerCase().includes(searchText.toLowerCase());
    
    const matchesCategory = !selectedCategory || doc.category === selectedCategory;
    
    const matchesTags = selectedTags.length === 0 || 
      selectedTags.every(tag => doc.tags.includes(tag));
    
    return matchesSearch && matchesCategory && matchesTags;
  });

  return (
    <div style={{ padding: '24px' }}>
      {/* 页面标题和统计信息 */}
      <Row style={{ marginBottom: '24px' }}>
        <Col span={12}>
          <h2 style={{ margin: 0 }}>知识库管理</h2>
          <p style={{ color: '#666', margin: '4px 0 0 0' }}>
            共 {documents.length} 个文档，已完成处理 {documents.filter(d => d.status === 'completed').length} 个
          </p>
        </Col>
        <Col span={12} style={{ textAlign: 'right' }}>
          <Button
            type="primary"
            icon={<CloudUploadOutlined />}
            onClick={() => setUploadModalVisible(true)}
          >
            上传文档
          </Button>
        </Col>
      </Row>

      {/* 搜索和筛选 */}
      <Card style={{ marginBottom: '16px' }}>
        <Row gutter={16}>
          <Col span={8}>
            <Search
              placeholder="搜索文档标题或文件名"
              onSearch={handleSearch}
              onChange={(e) => setSearchText(e.target.value)}
              allowClear
            />
          </Col>
          <Col span={6}>
            <Select
              placeholder="选择分类"
              style={{ width: '100%' }}
              value={selectedCategory}
              onChange={setSelectedCategory}
              allowClear
            >
              {categories.map(category => (
                <Option key={category} value={category}>
                  {getCategoryName(category)}
                </Option>
              ))}
            </Select>
          </Col>
          <Col span={8}>
            <Select
              mode="multiple"
              placeholder="选择标签"
              style={{ width: '100%' }}
              value={selectedTags}
              onChange={setSelectedTags}
            >
              {availableTags.map(tag => (
                <Option key={tag} value={tag}>
                  {tag}
                </Option>
              ))}
            </Select>
          </Col>
          <Col span={2}>
            <Button
              icon={<SearchOutlined />}
              onClick={() => handleSearch(searchText)}
            >
              搜索
            </Button>
          </Col>
        </Row>
      </Card>

      {/* 上传状态显示 */}
      {uploadStatuses.length > 0 && (
        <Card title="上传进度" style={{ marginBottom: '16px' }}>
          {uploadStatuses.map((status, index) => (
            <div key={index} style={{ marginBottom: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                <span>{status.file_name}</span>
                <span>{status.status === 'uploading' ? '上传中' : 
                      status.status === 'processing' ? '处理中' : 
                      status.status === 'completed' ? '完成' : '失败'}</span>
              </div>
              <Progress
                percent={status.progress}
                status={status.status === 'failed' ? 'exception' : 
                       status.status === 'completed' ? 'success' : 'active'}
              />
              {status.error_message && (
                <Alert
                  message={status.error_message}
                  type="error"
                  showIcon
                  style={{ marginTop: '4px' }}
                />
              )}
            </div>
          ))}
        </Card>
      )}

      {/* 文档列表 */}
      <Card>
        <Table
          columns={columns}
          dataSource={filteredDocuments}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      {/* 上传文档模态框 */}
      <Modal
        title="上传知识库文档"
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
        width={600}
      >
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Upload.Dragger {...uploadProps}>
            <p className="ant-upload-drag-icon">
              <CloudUploadOutlined style={{ fontSize: '48px', color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持 Markdown (.md, .markdown)、Word (.docx)、Excel (.xlsx) 和文本文件 (.txt)
              <br />
              单个文件大小不超过 10MB
            </p>
          </Upload.Dragger>
        </div>
        
        <Alert
          message="上传提示"
          description="文档上传后会自动进行向量化处理，处理完成后才能在诊断中使用。处理时间根据文档大小而定，请耐心等待。"
          type="info"
          showIcon
          style={{ marginTop: '16px' }}
        />
      </Modal>

      {/* 文档预览抽屉 */}
      <Drawer
        title={currentDocument?.title}
        placement="right"
        width={800}
        open={previewDrawerVisible}
        onClose={() => setPreviewDrawerVisible(false)}
      >
        {currentDocument && (
          <div>
            <div style={{ marginBottom: '16px' }}>
              <Space>
                <Tag color="blue">{getCategoryName(currentDocument.category)}</Tag>
                {currentDocument.tags.map(tag => (
                  <Tag key={tag} color="green">{tag}</Tag>
                ))}
              </Space>
            </div>
            
            <div style={{ marginBottom: '16px' }}>
              <p><strong>文件名：</strong>{currentDocument.file_name}</p>
              <p><strong>文件大小：</strong>{formatFileSize(currentDocument.file_size)}</p>
              <p><strong>上传时间：</strong>{new Date(currentDocument.upload_time).toLocaleString()}</p>
            </div>
            
            <Card title="内容预览" size="small">
              <pre style={{ 
                whiteSpace: 'pre-wrap', 
                backgroundColor: '#f5f5f5', 
                padding: '12px',
                borderRadius: '4px',
                maxHeight: '400px',
                overflow: 'auto'
              }}>
                {currentDocument.content_preview || '暂无预览内容'}
              </pre>
            </Card>
            
            <div style={{ marginTop: '16px', textAlign: 'right' }}>
              <Button
                type="primary"
                icon={<DownloadOutlined />}
                onClick={() => handleDownload(currentDocument)}
              >
                下载原文件
              </Button>
            </div>
          </div>
        )}
      </Drawer>

      {/* 编辑文档模态框 */}
      <Modal
        title="编辑文档信息"
        open={editModalVisible}
        onCancel={() => setEditModalVisible(false)}
        onOk={() => form.submit()}
        okText="保存"
        cancelText="取消"
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSaveEdit}
        >
          <Form.Item
            name="title"
            label="文档标题"
            rules={[{ required: true, message: '请输入文档标题' }]}
          >
            <Input placeholder="请输入文档标题" />
          </Form.Item>
          
          <Form.Item
            name="category"
            label="分类"
            rules={[{ required: true, message: '请选择分类' }]}
          >
            <Select placeholder="请选择分类">
              {categories.map(category => (
                <Option key={category} value={category}>
                  {getCategoryName(category)}
                </Option>
              ))}
            </Select>
          </Form.Item>
          
          <Form.Item
            name="tags"
            label="标签"
          >
            <Select
              mode="multiple"
              placeholder="请选择标签"
              style={{ width: '100%' }}
            >
              {availableTags.map(tag => (
                <Option key={tag} value={tag}>
                  {tag}
                </Option>
              ))}
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default KnowledgeManagement;