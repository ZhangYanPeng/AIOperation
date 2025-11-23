# Elasticsearch 访问指南

## 🎯 快速检查

随时检查Elasticsearch数据库状态，只需运行：

```bash
python check_es.py
```

这会显示：
- ✅ 连接状态
- 📊 集群健康状态
- 📋 索引信息和文档数量
- 📄 最近的文档列表

## 📚 客户端使用

### 导入统一客户端

```python
from elasticsearch_simple_client import get_elasticsearch_client

# 获取客户端实例（异步）
client = await get_elasticsearch_client()
```

### 基本操作示例

#### 1. 获取所有文档
```python
documents = await client.get_documents()
print(f"共有 {len(documents)} 个文档")

for doc in documents:
    print(f"标题: {doc['title']}")
    print(f"分类: {doc['category']}")
```

#### 2. 搜索文档
```python
# 向量相似度搜索
results = await client.search_similar(
    query="网站诊断",
    max_results=10,
    min_score=0.3
)

for result in results:
    print(f"标题: {result['title']}")
    print(f"相似度: {result['similarity_score']}")
```

#### 3. 获取单个文档
```python
doc = await client.get_document("doc_12345")
if doc:
    print(f"内容: {doc['content']}")
```

#### 4. 添加文档
```python
from datetime import datetime

metadata = {
    "title": "新文档",
    "filename": "new_doc.md",
    "category": "troubleshooting",
    "tags": ["network", "diagnosis"],
    "upload_time": datetime.now().isoformat(),
    "file_size": 1024,
    "status": "processing"
}

content = "这是文档内容..."

success = await client.add_document(
    doc_id="doc_new_001",
    metadata=metadata,
    content=content
)
```

#### 5. 更新文档
```python
success = await client.update_document(
    doc_id="doc_12345",
    update_data={"status": "completed", "tags": ["updated"]}
)
```

#### 6. 删除文档
```python
success = await client.delete_document("doc_12345")
```

#### 7. 获取索引信息
```python
info = await client.get_index_info()
print(f"文档总数: {info['documents_count']}")
print(f"索引大小: {info['index_size']} bytes")
```

## 🔧 常用操作

### 启动Elasticsearch
```bash
start_elasticsearch.bat
```

### 停止Elasticsearch
```bash
stop_elasticsearch.bat
```

### 检查ES状态
```bash
python check_es.py
```

### 创建索引别名（如需要）
```bash
python fix_es_access.py
```

### 完整验证
```bash
python verify_es_merge.py
```

## 📊 索引结构

### 主索引
- **名称**: `aioperation_documents`
- **别名**: `knowledge_base`
- **用途**: 存储所有知识库文档

### 文档字段
```json
{
  "title": "文档标题",
  "filename": "文件名.md",
  "content": "完整内容",
  "category": "分类",
  "tags": ["标签1", "标签2"],
  "upload_time": "2025-10-14T10:00:00",
  "file_size": 1024,
  "status": "completed",
  "chunks": [
    {
      "content": "分块内容",
      "chunk_id": "doc_xxx_chunk_0"
    }
  ],
  "chunks_count": 3
}
```

## 🏗️ 在API服务中使用

### enhanced_api_server_v2.py

API服务器使用 `ElasticsearchVectorStore` 包装器：

```python
from enhanced_api_server_v2 import ElasticsearchVectorStore

# 初始化向量存储
vector_store = ElasticsearchVectorStore()
await vector_store.initialize()

# 搜索
results = await vector_store.search_similar_documents(
    query="诊断",
    max_results=10,
    min_similarity=0.3
)
```

### 后端向量服务

```python
from backend.app.services.vector.vector_service import EnhancedVectorService

# 初始化向量服务
vector_service = EnhancedVectorService()
await vector_service.initialize()

# 向量服务会自动构建知识图谱
print(f"知识图谱节点数: {len(vector_service.knowledge_graph)}")
```

## 🐛 故障排查

### 问题1: 无法连接到Elasticsearch

**症状**: 
```
❌ Elasticsearch连接失败: ConnectionError
```

**解决方法**:
1. 检查Docker Desktop是否运行
2. 检查容器状态: `docker ps | findstr elasticsearch`
3. 启动服务: `start_elasticsearch.bat`
4. 检查端口: `netstat -ano | findstr :9200`

### 问题2: 索引不存在

**症状**:
```
❌ knowledge_base: 不存在
```

**解决方法**:
```bash
python fix_es_access.py
```

这会创建索引别名: `knowledge_base -> aioperation_documents`

### 问题3: 文档数量为0

**症状**:
```
aioperation_documents: 0 个文档
```

**解决方法**:
1. 检查是否已上传文档
2. 通过API上传知识库文档
3. 使用 `python upload_web_diagnosis.py` 上传示例文档

### 问题4: 搜索无结果

**可能原因**:
- 查询词与文档内容不匹配
- min_score 设置过高
- 索引中没有相关文档

**解决方法**:
```python
# 降低最小分数要求
results = await client.search_similar(
    query="your query",
    max_results=10,
    min_score=0.0  # 不过滤低分结果
)
```

## 📈 性能优化

### 1. 批量操作
```python
# 批量添加文档
for doc in documents:
    await client.add_document(doc['id'], doc['metadata'], doc['content'])
```

### 2. 搜索优化
```python
# 限制返回文档数量
results = await client.search_similar(
    query="诊断",
    max_results=5,  # 只返回前5个
    min_score=0.5   # 只返回高质量结果
)
```

### 3. 连接复用
```python
# 获取全局客户端实例（自动复用连接）
client = await get_elasticsearch_client()
```

## 🔒 安全注意事项

1. **生产环境配置**
   - 启用身份认证
   - 使用HTTPS连接
   - 限制网络访问

2. **数据备份**
   - 定期备份索引数据
   - 使用Elasticsearch快照功能

3. **访问控制**
   - 限制API访问权限
   - 验证输入数据
   - 防止注入攻击

## 📝 相关文件

- `elasticsearch_simple_client.py` - 统一ES客户端
- `check_es.py` - 快速状态检查
- `fix_es_access.py` - 索引别名修复
- `verify_es_merge.py` - 合并验证
- `ELASTICSEARCH_CLIENT_MERGE_REPORT.md` - 合并报告

## 💡 最佳实践

1. **使用异步操作**
   - 所有ES操作都是异步的
   - 使用 `await` 等待操作完成

2. **错误处理**
   ```python
   try:
       doc = await client.get_document(doc_id)
   except Exception as e:
       logger.error(f"获取文档失败: {e}")
   ```

3. **关闭连接**
   ```python
   await client.close()
   ```

4. **复用客户端实例**
   - 使用 `get_elasticsearch_client()` 获取全局实例
   - 避免重复创建连接

## 🎓 学习资源

- [Elasticsearch官方文档](https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html)
- [Python Elasticsearch客户端](https://elasticsearch-py.readthedocs.io/)
- 项目文档: `ELASTICSEARCH_CLIENT_MERGE_REPORT.md`

---

**更新日期**: 2025-10-14  
**适用版本**: v3.0.0  
**维护者**: AI Operation Team
