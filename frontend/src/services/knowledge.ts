import api from './api';

// 使用统一的API实例，不再单独创建
const knowledgeApi = api;

// 知识库文档接口
export interface KnowledgeDocument {
  id: string;
  title: string;
  file_name: string;
  category: string;
  tags: string[];
  file_size: number;
  upload_time: string;
  status: 'processing' | 'completed' | 'failed';
  content_preview?: string;
  download_url?: string;
}

// 上传文档请求接口
export interface UploadDocumentRequest {
  file: File;
  category: string;
  tags: string[];
  title?: string;
}

// 上传响应接口
export interface UploadDocumentResponse {
  document_id: string;
  status: string;
  estimated_completion_time?: string;
  message: string;
}

// 文档列表响应接口
export interface DocumentListResponse {
  documents: KnowledgeDocument[];
  total_count: number;
  page: number;
  size: number;
}

// 更新文档请求接口
export interface UpdateDocumentRequest {
  title?: string;
  category?: string;
  tags?: string[];
}

// 搜索文档请求接口
export interface SearchDocumentRequest {
  query: string;
  category?: string;
  tags?: string[];
  page?: number;
  size?: number;
}

export const knowledgeService = {
  // 获取文档列表
  async getDocuments(
    page = 1, 
    size = 20, 
    category?: string, 
    tags?: string[]
  ): Promise<DocumentListResponse> {
    const params = new URLSearchParams({
      page: page.toString(),
      size: size.toString(),
    });
    
    if (category) {
      params.append('category', category);
    }
    
    if (tags && tags.length > 0) {
      tags.forEach(tag => params.append('tags', tag));
    }
    
    const response = await knowledgeApi.get(`/knowledge/documents?${params.toString()}`);
    return response.data;
  },

  // 上传文档
  async uploadDocument(file: File, category: string, tags: string[], title?: string): Promise<UploadDocumentResponse> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    formData.append('document_type', getDocumentType(file));
    
    // 添加标签（转换为逗号分隔的字符串）
    if (tags && tags.length > 0) {
      formData.append('tags', tags.join(','));
    }
    
    // 添加标题（可选）
    if (title) {
      formData.append('title', title);
    }
    
    const response = await knowledgeApi.post('/knowledge/documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    
    return response.data;
  },

  // 获取文档详情
  async getDocument(documentId: string): Promise<KnowledgeDocument> {
    const response = await knowledgeApi.get(`/knowledge/documents/${documentId}`);
    return response.data;
  },

  // 更新文档信息
  async updateDocument(documentId: string, updates: UpdateDocumentRequest): Promise<void> {
    await knowledgeApi.put(`/knowledge/documents/${documentId}`, updates);
  },

  // 删除文档
  async deleteDocument(documentId: string): Promise<void> {
    await knowledgeApi.delete(`/knowledge/documents/${documentId}`);
  },

  // 下载文档
  async downloadDocument(documentId: string): Promise<Blob> {
    const response = await knowledgeApi.get(`/knowledge/documents/${documentId}/download`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // 搜索文档
  async searchDocuments(request: SearchDocumentRequest): Promise<DocumentListResponse> {
    const response = await knowledgeApi.post('/knowledge/documents/search', request);
    return response.data;
  },

  // 获取文档内容预览
  async getDocumentPreview(documentId: string): Promise<string> {
    const response = await knowledgeApi.get(`/knowledge/documents/${documentId}/preview`);
    return response.data.content;
  },

  // 获取可用的分类列表
  async getCategories(): Promise<string[]> {
    const response = await knowledgeApi.get('/knowledge/categories');
    // 兼容不同的API响应格式
    const categoriesData = response.data.data?.categories || response.data.categories || [];
    
    // 如果返回的是对象数组，提取name字段
    if (Array.isArray(categoriesData) && categoriesData.length > 0 && typeof categoriesData[0] === 'object') {
      return categoriesData.map((cat: any) => cat.name || cat.id || cat);
    }
    
    // 如果返回的已经是字符串数组，直接返回
    return Array.isArray(categoriesData) ? categoriesData : [];
  },

  // 获取可用的标签列表
  async getTags(): Promise<string[]> {
    const response = await knowledgeApi.get('/knowledge/tags');
    // 兼容不同的API响应格式
    return response.data.data?.tags || response.data.tags || [];
  },

  // 批量删除文档
  async batchDeleteDocuments(documentIds: string[]): Promise<void> {
    await knowledgeApi.post('/knowledge/documents/batch-delete', {
      document_ids: documentIds
    });
  },

  // 获取上传进度
  async getUploadStatus(taskId: string): Promise<{
    status: string;
    progress: number;
    message?: string;
    error_message?: string;
  }> {
    const response = await knowledgeApi.get(`/knowledge/upload-status/${taskId}`);
    return response.data;
  },

  // 获取知识库统计信息
  async getKnowledgeStats(): Promise<any> {
    const response = await knowledgeApi.get('/knowledge/stats');
    return response.data;
  }
};

// 工具函数：根据文件类型返回文档类型
function getDocumentType(file: File): string {
  const extension = file.name.split('.').pop()?.toLowerCase();
  
  switch (extension) {
    case 'md':
      return 'markdown';
    case 'docx':
      return 'word';
    case 'xlsx':
    case 'xls':
      return 'excel';
    case 'pdf':
      return 'pdf';
    case 'txt':
      return 'text';
    default:
      return 'unknown';
  }
}

// 工具函数：格式化文件大小
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 工具函数：获取分类显示名称
export function getCategoryDisplayName(category: string): string {
  const categoryMap: Record<string, string> = {
    // 新的标准分类
    diagnosis_knowledge: '诊断知识库',
    execution_knowledge: '执行知识库',
    knowledge_management: '知识管理库',
    analysis_knowledge: '分析知识库',
    classification_knowledge: '问题分类知识库',
    // 保留旧的分类映射以向后兼容
    troubleshooting: '故障排查',
    configuration: '配置管理',
    monitoring: '监控告警',
    security: '安全防护',
    performance: '性能优化',
    documentation: '文档资料',
    scripts: '脚本工具',
    best_practices: '最佳实践',
    // 另外的兼容分类
    interfaces: '接口文档',
    case_studies: '案例研究'
  };
  return categoryMap[category] || category;
}

// 工具函数：获取文档状态显示文本
export function getStatusDisplayText(status: string): string {
  const statusMap: Record<string, string> = {
    processing: '处理中',
    completed: '已完成',
    failed: '处理失败',
    pending: '等待处理'
  };
  return statusMap[status] || status;
}

// 工具函数：获取文档状态颜色
export function getStatusColor(status: string): string {
  const colorMap: Record<string, string> = {
    processing: 'processing',
    completed: 'success',
    failed: 'error',
    pending: 'default'
  };
  return colorMap[status] || 'default';
}