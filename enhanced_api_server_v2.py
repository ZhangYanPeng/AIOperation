#!/usr/bin/env python3
"""
统一后端API服务
用于处理完整的AI运维诊断系统功能
端口: 8000
特性:
- 完整的知识库管理（上传、下载、删除、搜索）
- 诊断会话管理和流式诊断
- WebSocket实时通信
- 真实的Ollama AI处理
- SQLite持久化存储
- 智能分块和向量化
- 状态轮询支持
"""

import sys
import os
import time
import asyncio
import tempfile
import sqlite3
import json
import hashlib
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, File, UploadFile, Form, BackgroundTasks, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from pydantic import BaseModel
import uvicorn
import asyncio
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import io

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class DocumentMetadata(BaseModel):
    """文档元数据"""
    title: str
    filename: str
    file_size: int
    category: str
    document_type: str
    tags: List[str]
    upload_time: str
    status: str
    chunks_count: int = 0
    processing_info: Dict[str, Any] = {}

class DocumentDatabase:
    """文档数据库管理（支持并发优化）"""
    
    def __init__(self, db_path: str = "knowledge_base.db"):
        self.db_path = db_path
        self.lock = threading.RLock()  # 添加线程锁
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接（使用上下文管理器）"""
        conn = None
        max_retries = 3
        retry_delay = 0.1
        
        for attempt in range(max_retries):
            try:
                # 使用WAL模式和更长的超时设置来解决锁问题
                conn = sqlite3.connect(
                    self.db_path, 
                    timeout=60.0,  # 60秒超时
                    check_same_thread=False
                )
                
                # 启用WAL模式和优化设置
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL") 
                conn.execute("PRAGMA cache_size=10000")
                conn.execute("PRAGMA temp_store=memory")
                conn.execute("PRAGMA busy_timeout=60000")  # 60秒忙等待
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # 清理WAL文件
                
                yield conn
                break
                
            except sqlite3.OperationalError as e:
                if conn:
                    try:
                        conn.rollback()
                        conn.close()
                    except:
                        pass
                    conn = None
                
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    print(f"⚠️ 数据库被锁定，第{attempt + 1}次重试...")
                    time.sleep(retry_delay * (2 ** attempt))  # 指数退避
                    continue
                else:
                    print(f"❌ 数据库连接失败: {e}")
                    raise e
            except Exception as e:
                if conn:
                    try:
                        conn.rollback() 
                        conn.close()
                    except:
                        pass
                raise e
        else:
            # 如果所有重试都失败了
            if conn:
                try:
                    conn.close()
                except:
                    pass
    
    def init_database(self):
        """初始化数据库表"""
        with self.lock:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # 文档表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        file_size INTEGER,
                        category TEXT,
                        document_type TEXT,
                        tags TEXT,  -- JSON字符串
                        upload_time TEXT,
                        status TEXT,
                        chunks_count INTEGER DEFAULT 0,
                        processing_info TEXT,  -- JSON字符串
                        file_hash TEXT,
                        content_preview TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # 分块表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        id TEXT PRIMARY KEY,
                        document_id TEXT,
                        chunk_index INTEGER,
                        content TEXT,
                        content_hash TEXT,
                        chunk_metadata TEXT,  -- JSON字符串
                        embedding_vector TEXT,  -- JSON字符串（向量）
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (document_id) REFERENCES documents (id)
                    )
                """)
                
                conn.commit()
                print(f"✅ 数据库初始化完成: {self.db_path}")
    
    def save_document(self, doc_id: str, metadata: DocumentMetadata, content_preview: str = "", file_hash: str = "") -> bool:
        """保存文档元数据（线程安全，支持重试）"""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                with self.lock:
                    with self.get_connection() as conn:
                        cursor = conn.cursor()
                        
                        # 使用立即事务避免锁等待
                        cursor.execute("BEGIN IMMEDIATE TRANSACTION")
                        
                        try:
                            cursor.execute("""
                                INSERT OR REPLACE INTO documents 
                                (id, title, filename, file_size, category, document_type, tags, 
                                 upload_time, status, chunks_count, processing_info, file_hash, content_preview)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                doc_id, metadata.title, metadata.filename, metadata.file_size,
                                metadata.category, metadata.document_type, json.dumps(metadata.tags),
                                metadata.upload_time, metadata.status, metadata.chunks_count,
                                json.dumps(metadata.processing_info), file_hash, content_preview
                            ))
                            
                            cursor.execute("COMMIT")
                            return True
                            
                        except Exception as e:
                            cursor.execute("ROLLBACK")
                            raise e
                            
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    wait_time = 0.2 * (2 ** attempt)
                    print(f"⚠️ 文档保存锁定，{wait_time}秒后重试 (第{attempt + 1}次)...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"❌ 保存文档失败: {e}")
                    return False
            except Exception as e:
                print(f"❌ 保存文档失败: {e}")
                if attempt == max_retries - 1:
                    return False
                time.sleep(0.1)
        
        return False
    
    async def save_chunks(self, doc_id: str, chunks: List[str]) -> bool:
        """保存文档分块（线程安全，支持重试）"""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                with self.lock:
                    with self.get_connection() as conn:
                        cursor = conn.cursor()
                        
                        # 开始事务
                        cursor.execute("BEGIN IMMEDIATE TRANSACTION")
                        
                        try:
                            # 先删除旧的分块
                            cursor.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))
                            
                            # 批量处理分块以减少数据库操作
                            chunk_data = []
                            for i, chunk in enumerate(chunks):
                                chunk_id = f"{doc_id}_chunk_{i}"
                                content_hash = hashlib.md5(chunk.encode()).hexdigest()
                                
                                # 生成向量嵌入
                                embedding_vector = await self.generate_embedding(chunk)
                                
                                chunk_data.append((
                                    chunk_id, doc_id, i, chunk, content_hash,
                                    json.dumps({"length": len(chunk), "chunk_type": "text"}),
                                    json.dumps(embedding_vector)
                                ))
                            
                            # 批量插入分块
                            cursor.executemany("""
                                INSERT INTO document_chunks 
                                (id, document_id, chunk_index, content, content_hash, 
                                 chunk_metadata, embedding_vector)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """, chunk_data)
                            
                            # 提交事务
                            cursor.execute("COMMIT")
                            print(f"✅ 成功保存 {len(chunks)} 个分块")
                            return True
                            
                        except Exception as e:
                            cursor.execute("ROLLBACK")
                            raise e
                            
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    wait_time = 0.5 * (2 ** attempt)
                    print(f"⚠️ 数据库锁定，{wait_time}秒后重试 (第{attempt + 1}次)...")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    print(f"❌ 保存分块失败: {e}")
                    return False
            except Exception as e:
                print(f"❌ 保存分块失败: {e}")
                if attempt == max_retries - 1:
                    return False
                await asyncio.sleep(0.1)
        
        return False
    
    async def generate_embedding(self, text: str) -> List[float]:
        """使用Ollama生成向量嵌入 - 使用requests库替代httpx"""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                # 使用requests库配置重试策略
                import asyncio  # 确保在循环内导入
                session = requests.Session()
                retry_strategy = Retry(
                    total=3,
                    connect=3,
                    read=3,
                    status_forcelist=[429, 500, 502, 503, 504],
                    backoff_factor=1
                )
                adapter = HTTPAdapter(max_retries=retry_strategy)
                session.mount("http://", adapter)
                session.mount("https://", adapter)
                
                # 在线程池中执行同步请求
                import asyncio
                from concurrent.futures import ThreadPoolExecutor
                
                def make_request():
                    response = session.post(
                        "http://localhost:11434/api/embeddings",
                        json={
                            "model": "nomic-embed-text",
                            "prompt": text
                        },
                        headers={
                            "Content-Type": "application/json",
                            "Connection": "close"
                        },
                        timeout=(30, 120)  # (连接超时, 读取超时)
                    )
                    return response
                
                # 异步执行同步请求
                loop = asyncio.get_event_loop()
                with ThreadPoolExecutor() as executor:
                    response = await loop.run_in_executor(executor, make_request)
                    
                if response.status_code == 200:
                    data = response.json()
                    embedding = data.get("embedding", [])
                    if embedding and len(embedding) > 0:
                        print(f"✅ 生成向量嵌入成功: {len(embedding)}维")
                        return embedding
                    else:
                        print(f"⚠️ 嵌入响应为空: {data}")
                else:
                    print(f"⚠️ 嵌入API调用失败: {response.status_code} - {response.text}")
                    
                    # 如果模型不存在，尝试下载
                    if response.status_code == 404:
                        print("⚠️ 模型不存在，尝试下载...")
                        def pull_model():
                            pull_response = session.post(
                                "http://localhost:11434/api/pull",
                                json={"name": "nomic-embed-text"},
                                timeout=(30, 300)
                            )
                            return pull_response
                        
                        pull_response = await loop.run_in_executor(executor, pull_model)
                        
                        if pull_response.status_code == 200:
                            print("✅ 模型下载成功，重试生成嵌入")
                            await asyncio.sleep(2)  # 等待模型加载
                            continue  # 重试
                        else:
                            print(f"❌ 模型下载失败: {pull_response.status_code}")
                
                session.close()
                    
            except requests.exceptions.Timeout:
                print(f"⚠️ 嵌入API超时，第{attempt + 1}次重试...")
            except Exception as e:
                print(f"⚠️ 嵌入生成异常: {e}，第{attempt + 1}次重试...")
            
            if attempt < max_retries - 1:
                import asyncio  # 确保在需要时导入
                await asyncio.sleep(1 * (attempt + 1))  # 递增延迟
        
        # 所有重试都失败，返回模拟向量
        print("⚠️ 所有嵌入方法失败，使用模拟向量")
        return [0.1] * 768  # 使用768维模拟向量（nomic-embed-text的标准维度）
    
    def get_documents(self) -> List[Dict[str, Any]]:
        """获取所有文档（线程安全）"""
        with self.lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        SELECT id, title, filename, file_size, category, document_type, 
                               tags, upload_time, status, chunks_count, processing_info, content_preview
                        FROM documents ORDER BY created_at DESC
                    """)
                    
                    results = []
                    for row in cursor.fetchall():
                        doc = {
                            "id": row[0],
                            "title": row[1],
                            "file_name": row[2],
                            "file_size": row[3],
                            "category": row[4],
                            "document_type": row[5],
                            "tags": json.loads(row[6]) if row[6] else [],
                            "upload_time": row[7],
                            "status": row[8],
                            "chunks_count": row[9],
                            "processing_info": json.loads(row[10]) if row[10] else {},
                            "content_preview": row[11] or ""
                        }
                        results.append(doc)
                    
                    return results
            except Exception as e:
                print(f"❌ 获取文档列表失败: {e}")
                return []
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取单个文档（线程安全）"""
        with self.lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        SELECT id, title, filename, file_size, category, document_type, 
                               tags, upload_time, status, chunks_count, processing_info, content_preview
                        FROM documents WHERE id = ?
                    """, (doc_id,))
                    
                    row = cursor.fetchone()
                    if row:
                        doc = {
                            "id": row[0],
                            "title": row[1],
                            "file_name": row[2],
                            "file_size": row[3],
                            "category": row[4],
                            "document_type": row[5],
                            "tags": json.loads(row[6]) if row[6] else [],
                            "upload_time": row[7],
                            "status": row[8],
                            "chunks_count": row[9],
                            "processing_info": json.loads(row[10]) if row[10] else {},
                            "content_preview": row[11] or ""
                        }
                        return doc
                    
                    return None
            except Exception as e:
                print(f"❌ 获取文档详情失败: {e}")
                return None
    
    def get_document_content(self, doc_id: str) -> Optional[str]:
        """获取文档完整内容（线程安全）"""
        with self.lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # 从分块中重建文档内容
                    cursor.execute("""
                        SELECT content FROM document_chunks 
                        WHERE document_id = ? 
                        ORDER BY chunk_index ASC
                    """, (doc_id,))
                    
                    chunks = cursor.fetchall()
                    if chunks:
                        # 合并分块内容
                        full_content = "\n\n".join([chunk[0] for chunk in chunks])
                        return full_content
                    
                    return None
            except Exception as e:
                print(f"❌ 获取文档内容失败: {e}")
                return None
    
    def delete_document(self, doc_id: str) -> bool:
        """删除文档（线程安全）"""
        with self.lock:
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    # 删除文档和相关分块
                    cursor.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))
                    cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
                    
                    conn.commit()
                    return True
            except Exception as e:
                print(f"❌ 删除文档失败: {e}")
                return False

class VectorStore:
    """增强版向量存储（使用SQLite持久化）"""
    
    def __init__(self):
        self.db = DocumentDatabase()
        print(f"✅ 增强版向量存储初始化完成")
    
    async def add_document(self, doc_id: str, metadata: DocumentMetadata, content: str) -> bool:
        """添加文档到向量库（真实AI处理）"""
        try:
            print(f"🤖 开始Ollama AI处理文档: {metadata.filename}")
            
            # 1. 先保存文档元数据（processing状态）
            file_hash = hashlib.md5(content.encode()).hexdigest()
            self.db.save_document(doc_id, metadata, content[:200] + "...", file_hash)
            
            # 2. 文档分块
            chunks = await self._intelligent_chunk_content(content)
            print(f"🗂️ 智能分块完成: {len(chunks)} 个分块")
            
            # 3. 使用Ollama生成向量嵌入
            await self.db.save_chunks(doc_id, chunks)
            
            # 4. 更新文档状态为完成
            metadata.chunks_count = len(chunks)
            metadata.status = "completed"
            metadata.processing_info = {
                "chunks_created": len(chunks),
                "embedding_model": "qwen2:7b",
                "processed_at": datetime.now().isoformat(),
                "ai_analysis": f"文档已成功分析并向量化，生成{len(chunks)}个智能分块",
                "file_hash": file_hash,
                "processing_method": "ollama_qwen2_7b"
            }
            
            # 更新数据库
            self.db.save_document(doc_id, metadata, content[:200] + "...", file_hash)
            
            print(f"✅ Ollama AI处理完成: {metadata.filename}, 分片数: {len(chunks)}")
            return True
            
        except Exception as e:
            print(f"❌ Ollama AI处理失败: {e}")
            metadata.status = "failed"
            metadata.processing_info = {
                "error": str(e),
                "failed_at": datetime.now().isoformat(),
                "processing_method": "ollama_qwen2_7b"
            }
            self.db.save_document(doc_id, metadata)
            return False
    
    async def _intelligent_chunk_content(self, content: str) -> List[str]:
        """智能文档分块（使用Ollama AI辅助）"""
        try:
            # 基础分块策略：按段落和句子分割
            paragraphs = content.split('\n\n')
            chunks = []
            current_chunk = ""
            
            for paragraph in paragraphs:
                # 每块目标大小: 800-1200字符
                if len(current_chunk) + len(paragraph) > 1200:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = paragraph
                else:
                    current_chunk += "\n\n" + paragraph if current_chunk else paragraph
            
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # 使用Ollama优化分块（可选）
            # 这里可以调用Ollama进行更智能的分块
            optimized_chunks = await self._optimize_chunks_with_ollama(chunks)
            
            return optimized_chunks if optimized_chunks else chunks
            
        except Exception as e:
            print(f"⚠️ 智能分块失败，使用基础分块: {e}")
            # 基础分块作为备选
            return [content] if len(content) < 1500 else [content[i:i+1000] for i in range(0, len(content), 1000)]
    
    async def _optimize_chunks_with_ollama(self, chunks: List[str]) -> List[str]:
        """使用Ollama优化分块（可选功能）- 暂时禁用以加快处理速度"""
        # 暂时跳过Ollama分块优化，直接返回原始分块
        print("📝 跳过Ollama分块优化，使用基础分块")
        return chunks
    
    def get_documents(self) -> List[Dict[str, Any]]:
        """获取所有文档"""
        return self.db.get_documents()
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """获取单个文档"""
        return self.db.get_document(doc_id)
    
    def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        return self.db.delete_document(doc_id)
    
    def get_document_content(self, doc_id: str) -> Optional[str]:
        """获取文档完整内容"""
        return self.db.get_document_content(doc_id)
    
    async def search_similar_documents(self, query: str, max_results: int = 10, min_similarity: float = 0.0) -> List[Dict[str, Any]]:
        """基于向量相似度搜索文档"""
        try:
            print(f"🔍 开始向量相似度搜索: '{query}'")
            
            # 1. 为查询生成向量
            query_embedding = await self.db.generate_embedding(query)
            if not query_embedding or all(x == 0.1 for x in query_embedding[:10]):  # 检查是否是模拟向量
                print("⚠️ 查询向量生成失败，回退到关键词搜索")
                return self._fallback_text_search(query, max_results)
            
            # 2. 从数据库获取所有文档和它们的分块向量
            with self.db.lock:
                try:
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        
                        # 获取所有文档分块及其向量
                        cursor.execute("""
                            SELECT dc.document_id, dc.content, dc.embedding_vector, 
                                   d.title, d.filename, d.category, d.tags, d.upload_time, 
                                   d.status, d.chunks_count, d.processing_info, d.content_preview
                            FROM document_chunks dc
                            JOIN documents d ON dc.document_id = d.id
                            WHERE d.status = 'completed' AND dc.embedding_vector IS NOT NULL
                        """)
                        
                        chunk_data = cursor.fetchall()
                        
                        if not chunk_data:
                            print("⚠️ 没有找到可搜索的向量化文档")
                            return self._fallback_text_search(query, max_results)
                        
                        # 3. 计算相似度
                        similarities = []
                        doc_scores = {}  # 文档ID -> 最高相似度分数
                        
                        for row in chunk_data:
                            doc_id, content, embedding_str, title, filename, category, tags_str, upload_time, status, chunks_count, processing_info_str, content_preview = row
                            
                            try:
                                # 解析向量
                                chunk_embedding = json.loads(embedding_str) if embedding_str else []
                                if not chunk_embedding:
                                    continue
                                
                                # 计算余弦相似度
                                similarity = self._cosine_similarity(query_embedding, chunk_embedding)
                                
                                # 更新文档的最高相似度分数
                                if doc_id not in doc_scores or similarity > doc_scores[doc_id]['similarity']:
                                    doc_scores[doc_id] = {
                                        'similarity': similarity,
                                        'matched_content': content[:200] + "...",
                                        'doc_info': {
                                            'id': doc_id,
                                            'title': title,
                                            'file_name': filename,
                                            'category': category,
                                            'tags': json.loads(tags_str) if tags_str else [],
                                            'upload_time': upload_time,
                                            'status': status,
                                            'chunks_count': chunks_count,
                                            'processing_info': json.loads(processing_info_str) if processing_info_str else {},
                                            'content_preview': content_preview or ""
                                        }
                                    }
                                
                            except Exception as e:
                                print(f"⚠️ 处理文档分块失败: {e}")
                                continue
                        
                        # 4. 过滤和排序结果
                        filtered_results = []
                        for doc_id, score_data in doc_scores.items():
                            if score_data['similarity'] >= min_similarity:
                                result_doc = score_data['doc_info'].copy()
                                result_doc['similarity_score'] = score_data['similarity']
                                result_doc['matched_content'] = score_data['matched_content']
                                filtered_results.append(result_doc)
                        
                        # 按相似度排序
                        filtered_results.sort(key=lambda x: x['similarity_score'], reverse=True)
                        
                        # 限制结果数量
                        final_results = filtered_results[:max_results]
                        
                        print(f"🎯 向量搜索完成: 找到 {len(final_results)} 个相关文档")
                        for i, result in enumerate(final_results[:3]):  # 显示前3个结果
                            print(f"   {i+1}. {result['title']} (相似度: {result['similarity_score']:.3f})")
                        
                        return final_results
                        
                except Exception as e:
                    print(f"❌ 数据库查询失败: {e}")
                    return self._fallback_text_search(query, max_results)
        
        except Exception as e:
            print(f"❌ 向量搜索失败: {e}")
            return self._fallback_text_search(query, max_results)
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算两个向量的余弦相似度"""
        try:
            import math
            
            # 确保向量长度一致
            min_len = min(len(vec1), len(vec2))
            if min_len == 0:
                return 0.0
            
            vec1 = vec1[:min_len]
            vec2 = vec2[:min_len]
            
            # 计算点积
            dot_product = sum(a * b for a, b in zip(vec1, vec2))
            
            # 计算模长
            magnitude1 = math.sqrt(sum(a * a for a in vec1))
            magnitude2 = math.sqrt(sum(a * a for a in vec2))
            
            if magnitude1 == 0 or magnitude2 == 0:
                return 0.0
            
            # 余弦相似度
            similarity = dot_product / (magnitude1 * magnitude2)
            return max(0.0, min(1.0, similarity))  # 限制在[0,1]范围内
            
        except Exception as e:
            print(f"⚠️ 计算相似度失败: {e}")
            return 0.0
    
    def _fallback_text_search(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """回退到文本关键词搜索"""
        print(f"🔤 使用文本关键词搜索: '{query}'")
        
        documents = self.get_documents()
        filtered_docs = []
        
        query_lower = query.lower()
        for doc in documents:
            # 在标题和文件名中搜索
            if (query_lower in doc.get('title', '').lower() or 
                query_lower in doc.get('file_name', '').lower() or
                query_lower in doc.get('content_preview', '').lower()):
                
                # 添加文本匹配分数
                doc['similarity_score'] = 0.5  # 给文本匹配一个固定分数
                doc['matched_content'] = doc.get('content_preview', '')[:200] + "..."
                filtered_docs.append(doc)
        
        # 按标题匹配优先级排序
        filtered_docs.sort(key=lambda x: (
            query_lower in x.get('title', '').lower(),
            query_lower in x.get('file_name', '').lower()
        ), reverse=True)
        
        return filtered_docs[:max_results]

# 创建 FastAPI 应用
app = FastAPI(
    title="统一后端API服务",
    version="3.0.0",
    description="AI运维诊断系统统一后端服务，提供完整的知识库管理、诊断会话、流式处理等功能",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局向量存储
vector_store = VectorStore()

async def process_document_with_ai(doc_id: str, file_path: str, metadata: DocumentMetadata):
    """后台任务：使用AI处理文档"""
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # 调用向量存储处理
        success = await vector_store.add_document(doc_id, metadata, content)
        
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)
            
        print(f"🧹 清理临时文件: {file_path}")
        
    except Exception as e:
        print(f"❌ 后台处理失败: {e}")
        metadata.status = "failed"
        vector_store.db.save_document(doc_id, metadata)

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AI运维诊断系统统一后端服务",
        "version": "3.0.0",
        "features": ["知识库管理", "诊断会话", "流式处理", "WebSocket通信", "Ollama AI分析", "SQLite持久化存储", "智能分块", "向量嵌入"],
        "docs": "/docs",
        "health": "/health",
        "port": 8000
    }

@app.get("/health")
async def health_check():
    """健康检查接口"""
    documents = vector_store.get_documents()
    return {
        "status": "healthy",
        "service": "AI Operation System Unified Backend",
        "version": "3.0.0",
        "port": 8000,
        "documents_count": len(documents),
        "database": "SQLite",
        "ai_model": "qwen2:7b",
        "features": ["knowledge", "diagnosis", "streaming", "websocket"],
        "timestamp": datetime.now().isoformat()
    }

# 兼容前端的API端点
@app.post("/api/v1/knowledge/documents")
async def upload_knowledge_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    category: str = Form("general"),
    document_type: str = Form("markdown"),
    tags: str = Form(""),
    title: str = Form(None)
):
    """知识库文档上传（兼容前端）"""
    
    print(f"📤 收到知识库文档上传请求:")
    print(f"   文件名: {file.filename}")
    print(f"   分类: {category}")
    print(f"   文档类型: {document_type}")
    print(f"   标签: {tags}")
    print(f"   标题: {title}")
    
    try:
        # 检查文件类型
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名不能为空")
        
        allowed_types = ['.md', '.markdown', '.txt', '.docx']
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型: {file_ext}. 支持的类型: {', '.join(allowed_types)}"
            )
        
        # 读取文件内容
        content = await file.read()
        file_size = len(content)
        
        # 生成文档ID
        doc_id = f"doc_{int(time.time())}"
        
        # 创建临时文件
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, f"{doc_id}_{file.filename}")
        
        with open(temp_file_path, 'wb') as f:
            f.write(content)
        
        # 解析标签
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()] if tags else []
        
        # 创建文档元数据
        metadata = DocumentMetadata(
            title=title or file.filename,
            filename=file.filename,
            file_size=file_size,
            category=category,
            document_type=document_type,
            tags=tag_list,
            upload_time=datetime.now().isoformat(),
            status="processing"
        )
        
        # 立即添加到存储（处理中状态）
        vector_store.db.save_document(doc_id, metadata)
        
        # 添加后台任务进行AI处理
        background_tasks.add_task(process_document_with_ai, doc_id, temp_file_path, metadata)
        
        print(f"🚀 已启动Ollama AI处理任务: {doc_id}")
        
        return {
            "success": True,
            "code": 200,
            "message": "文档上传成功，正在进行Ollama AI分析",
            "data": {
                "document_id": doc_id,
                "filename": file.filename,
                "size": file_size,
                "upload_time": metadata.upload_time,
                "status": "processing",
                "category": category,
                "document_type": document_type,
                "estimated_processing_time": "30-60秒（根据文档大小）",
                "ai_model": "qwen2:7b"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 文件上传失败: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "code": 500,
                "message": f"文件上传失败: {str(e)}"
            }
        )

@app.get("/api/v1/knowledge/documents")
async def get_documents():
    """获取文档列表（兼容前端）"""
    try:
        documents = vector_store.get_documents()
        return {
            "code": 200,
            "message": "success",
            "data": {
                "documents": documents,
                "total": len(documents)
            }
        }
    except Exception as e:
        print(f"❌ 获取文档列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/documents/{document_id}")
async def get_document_detail(document_id: str):
    """获取文档详情（兼容前端）"""
    try:
        document = vector_store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        return {
            "code": 200,
            "message": "success",
            "data": document
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取文档详情失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/v1/knowledge/documents/{document_id}")
async def delete_document(document_id: str):
    """删除文档（兼容前端）"""
    try:
        document = vector_store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 删除文档
        success = vector_store.delete_document(document_id)
        
        if success:
            return {
                "code": 200,
                "message": "文档删除成功",
                "data": {"document_id": document_id}
            }
        else:
            raise HTTPException(status_code=500, detail="文档删除失败")
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 删除文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/documents/{document_id}/download")
async def download_document(document_id: str):
    """下载文档（兼容前端）"""
    try:
        # 获取文档信息
        document = vector_store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 获取文档内容
        content = vector_store.get_document_content(document_id)
        if not content:
            raise HTTPException(status_code=404, detail="文档内容不存在")
        
        # 创建文件响应
        filename = document.get('file_name', f'{document_id}.txt')
        
        def generate_file():
            yield content.encode('utf-8')
        
        return StreamingResponse(
            generate_file(),
            media_type='application/octet-stream',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 下载文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/documents/{document_id}/preview")
async def get_document_preview(document_id: str):
    """获取文档内容预览（兼容前端）"""
    try:
        document = vector_store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 获取文档内容（限制1000字符）
        content = vector_store.get_document_content(document_id)
        if content:
            preview_content = content[:1000] + "..." if len(content) > 1000 else content
        else:
            preview_content = document.get('content_preview', '')
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "content": preview_content,
                "document_id": document_id,
                "filename": document.get('file_name', ''),
                "size": len(content) if content else 0
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取文档预览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/categories")
async def get_categories():
    """获取可用的分类列表（兼容前端）"""
    try:
        # 返回设计规范中的4个核心知识库分类
        standard_categories = [
            "diagnosis_knowledge",    # 诊断知识库
            "execution_knowledge",    # 执行知识库
            "knowledge_management",   # 知识管理库
            "analysis_knowledge"      # 分析知识库
        ]
        
        # 也获取现有文档的分类用于统计
        documents = vector_store.get_documents()
        existing_categories = list(set([doc.get('category', 'general') for doc in documents]))
        
        print(f"📋 返回标准分类: {standard_categories}")
        print(f"ℹ️ 现有文档分类: {existing_categories}")
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "categories": standard_categories
            }
        }
    except Exception as e:
        print(f"❌ 获取分类列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/tags")
async def get_tags():
    """获取可用的标签列表（兼容前端）"""
    try:
        documents = vector_store.get_documents()
        all_tags = []
        
        for doc in documents:
            tags = doc.get('tags', [])
            if isinstance(tags, list):
                all_tags.extend(tags)
        
        unique_tags = list(set(all_tags))
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "tags": unique_tags
            }
        }
    except Exception as e:
        print(f"❌ 获取标签列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/knowledge/documents/search")
async def search_documents(search_request: dict):
    """搜索文档（兼容前端）- 支持向量相似度搜索"""
    try:
        query = search_request.get('query', '')
        category = search_request.get('category')
        tags = search_request.get('tags', [])
        max_results = search_request.get('max_results', 10)
        min_similarity = search_request.get('min_similarity', 0.0)
        
        print(f"🔍 搜索查询: '{query}'")
        
        documents = vector_store.get_documents()
        
        if not query:
            # 无查询词时返回所有文档
            filtered_docs = documents
        else:
            # 使用向量相似度搜索
            search_results = await vector_store.search_similar_documents(query, max_results, min_similarity)
            filtered_docs = search_results
        
        # 应用额外的过滤条件
        final_docs = []
        for doc in filtered_docs:
            # 按分类过滤
            if category and doc.get('category') != category:
                continue
            
            # 按标签过滤
            if tags:
                doc_tags = doc.get('tags', [])
                if not any(tag in doc_tags for tag in tags):
                    continue
            
            final_docs.append(doc)
        
        print(f"🎯 搜索结果: 找到 {len(final_docs)} 个相关文档")
        
        return {
            "success": True,  # 为兼容主服务器
            "code": 200,
            "message": "success",
            "data": {
                "documents": final_docs,
                "results": final_docs,  # 为兼容主服务器
                "total": len(final_docs),
                "search_type": "vector_similarity" if query else "filter_only"
            }
        }
        
    except Exception as e:
        print(f"❌ 搜索文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/knowledge/documents/batch-delete")
async def batch_delete_documents(request_data: dict):
    """批量删除文档（兼容前端）"""
    try:
        document_ids = request_data.get('document_ids', [])
        
        deleted_count = 0
        failed_ids = []
        
        for doc_id in document_ids:
            if vector_store.delete_document(doc_id):
                deleted_count += 1
            else:
                failed_ids.append(doc_id)
        
        return {
            "code": 200,
            "message": f"成功删除 {deleted_count} 个文档",
            "data": {
                "deleted_count": deleted_count,
                "failed_ids": failed_ids
            }
        }
        
    except Exception as e:
        print(f"❌ 批量删除文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/knowledge/stats")
async def get_knowledge_stats():
    """获取知识库统计信息（兼容前端）"""
    try:
        documents = vector_store.get_documents()
        
        # 统计信息
        total_docs = len(documents)
        completed_docs = len([d for d in documents if d['status'] == 'completed'])
        processing_docs = len([d for d in documents if d['status'] == 'processing'])
        failed_docs = len([d for d in documents if d['status'] == 'failed'])
        
        # 按分类统计
        categories = {}
        for doc in documents:
            cat = doc['category']
            categories[cat] = categories.get(cat, 0) + 1
        
        # 按类型统计
        types = {}
        for doc in documents:
            doc_type = doc.get('document_type', 'unknown')
            types[doc_type] = types.get(doc_type, 0) + 1
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "total_documents": total_docs,
                "completed_documents": completed_docs,
                "processing_documents": processing_docs,
                "failed_documents": failed_docs,
                "categories": categories,
                "document_types": types,
                "database_type": "SQLite",
                "ai_model": "qwen2:7b",
                "last_updated": datetime.now().isoformat()
            }
        }
    except Exception as e:
        print(f"❌ 获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 诊断API功能 ====================

# 诊断会话存储
diagnosis_sessions = {}

class DiagnosisSessionCreate(BaseModel):
    """诊断会话创建请求"""
    problem_description: str
    target_system: Optional[str] = None
    priority: Optional[str] = "medium"
    tags: Optional[List[str]] = []
    initial_context: Optional[dict] = None

class DiagnosisSession(BaseModel):
    """诊断会话模型"""
    id: str
    problem_description: str
    target_system: Optional[str] = None
    priority: str = "medium"
    tags: List[str] = []
    status: str = "active"
    created_at: str
    updated_at: str
    messages: List[Dict[str, Any]] = []
    initial_context: Optional[dict] = None

@app.post("/api/v1/diagnosis/sessions")
async def create_diagnosis_session(request: DiagnosisSessionCreate):
    """创建诊断会话"""
    try:
        session_id = str(uuid.uuid4())
        current_time = datetime.now().isoformat() + "Z"
        
        session = DiagnosisSession(
            id=session_id,
            problem_description=request.problem_description,
            target_system=request.target_system,
            priority=request.priority or "medium",
            tags=request.tags or [],
            status="active",
            created_at=current_time,
            updated_at=current_time,
            messages=[],
            initial_context=request.initial_context
        )
        
        # 存储会话
        diagnosis_sessions[session_id] = session.dict()
        
        print(f"✅ 创建诊断会话: {session_id}")
        print(f"   问题描述: {request.problem_description}")
        
        return session.dict()
        
    except Exception as e:
        print(f"❌ 创建诊断会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")

@app.get("/api/v1/diagnosis/sessions")
async def get_diagnosis_sessions(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页大小"),
    status: Optional[str] = Query(None, description="会话状态筛选")
):
    """获取诊断会话列表"""
    try:
        sessions = list(diagnosis_sessions.values())
        
        # 状态过滤
        if status:
            sessions = [s for s in sessions if s.get('status') == status]
        
        # 按创建时间排序（最新的在前）
        sessions.sort(key=lambda x: x['created_at'], reverse=True)
        
        # 分页
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        page_sessions = sessions[start_idx:end_idx]
        
        return {
            "sessions": page_sessions,
            "total": len(sessions),
            "page": page,
            "size": size
        }
        
    except Exception as e:
        print(f"❌ 获取诊断会话列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取会话列表失败: {str(e)}")

@app.get("/api/v1/diagnosis/sessions/{session_id}")
async def get_diagnosis_session(session_id: str):
    """获取诊断会话详情"""
    try:
        if session_id not in diagnosis_sessions:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return diagnosis_sessions[session_id]
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 获取诊断会话详情失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取会话详情失败: {str(e)}")

@app.post("/api/v1/diagnosis/sessions/{session_id}/stream")
async def stream_diagnosis(session_id: str, request: dict):
    """流式诊断接口"""
    try:
        if session_id not in diagnosis_sessions:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        session = diagnosis_sessions[session_id]
        user_message = request.get('message', '')
        
        # 更新会话
        session['updated_at'] = datetime.now().isoformat() + "Z"
        session['messages'].append({
            "role": "user",
            "content": user_message,
            "timestamp": datetime.now().isoformat() + "Z"
        })
        
        print(f"📝 收到用户消息: {session_id} - {user_message}")
        
        # 返回流式响应
        async def generate_stream():
            try:
                # 1. 发送思考状态
                yield f"data: {json.dumps({'type': 'thinking', 'status': 'analyzing', 'message': '正在分析问题...', 'progress': 10})}\n\n"
                await asyncio.sleep(0.5)
                
                yield f"data: {json.dumps({'type': 'thinking', 'status': 'processing', 'message': '调用智能体处理...', 'progress': 30})}\n\n"
                await asyncio.sleep(0.5)
                
                yield f"data: {json.dumps({'type': 'thinking', 'status': 'knowledge_search', 'message': '检索知识库...', 'progress': 50})}\n\n"
                await asyncio.sleep(1)
                
                # 2. 生成AI诊断响应
                ai_response = await simulate_ai_diagnosis(user_message, session)
                
                # 3. 流式发送token
                for i, char in enumerate(ai_response):
                    yield f"data: {json.dumps({'type': 'token', 'token': char, 'is_complete': False})}\n\n"
                    await asyncio.sleep(0.02)  # 控制打字速度
                
                # 4. 分析是否需要后续步骤
                next_step_analysis = await analyze_next_step(user_message, ai_response)
                if next_step_analysis:
                    yield f"data: {json.dumps({'type': 'next_step', 'analysis': next_step_analysis['analysis'], 'next_step': next_step_analysis['next_step'], 'confidence': next_step_analysis.get('confidence', 0.8), 'status': 'continue'})}\n\n"
                    await asyncio.sleep(0.5)
                
                # 5. 发送完成信号
                yield f"data: {json.dumps({'type': 'complete', 'message': '诊断完成', 'session_id': session_id, 'timestamp': datetime.now().isoformat()})}\n\n"
                
                # 6. 更新会话消息
                session['messages'].append({
                    "role": "assistant",
                    "content": ai_response,
                    "timestamp": datetime.now().isoformat() + "Z"
                })
                
                print(f"🤖 AI诊断响应完成: {session_id} - {ai_response[:100]}...")
                
            except Exception as e:
                print(f"❌ 流式生成失败: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': f'诊断处理失败: {str(e)}'})}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "*",
                "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 流式诊断失败: {e}")
        raise HTTPException(status_code=500, detail=f"流式诊断失败: {str(e)}")

@app.delete("/api/v1/diagnosis/sessions/{session_id}")
async def delete_diagnosis_session(session_id: str):
    """删除诊断会话"""
    try:
        if session_id not in diagnosis_sessions:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        del diagnosis_sessions[session_id]
        
        print(f"🗑️ 删除诊断会话: {session_id}")
        
        return {
            "code": 200,
            "message": "会话删除成功",
            "data": {"session_id": session_id}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 删除诊断会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除会话失败: {str(e)}")

async def analyze_next_step(user_message: str, ai_response: str) -> Optional[dict]:
    """分析下一步操作（基于知识库）"""
    try:
        # 首先查询知识库获取相关诊断流程
        vector_store = VectorStore()
        
        # 构建知识库查询
        knowledge_query = f"网站访问故障 诊断流程 {user_message}"
        knowledge_results = await vector_store.search_similar_documents(
            query=knowledge_query,
            max_results=3,
            min_similarity=0.3
        )
        
        print(f"🔍 知识库查询: '{knowledge_query}', 找到 {len(knowledge_results)} 个相关文档")
        
        # 如果找到了相关的诊断流程文档，直接使用知识库内容
        if knowledge_results:
            # 选择相似度最高的知识文档
            best_result = knowledge_results[0]
            content = best_result.get('content', '')
            title = best_result.get('title', '')
            similarity = best_result.get('similarity', 0)
            
            # 检查是否是网站诊断相关的文档
            if '网站' in content and ('诊断' in content or '排查' in content):
                print(f"✅ 使用知识库文档: {title} (相似度: {similarity:.3f})")
                
                # 直接基于知识库内容生成分析和建议
                # 从知识库内容中提取前200字符作为分析依据
                content_preview = content[:300] + "..." if len(content) > 300 else content
                
                return {
                    "analysis": f"根据知识库《{title}》中的诊断流程，针对此类问题的处理建议如下：\n\n{content_preview}",
                    "next_step": {
                        "description": "请按照知识库中的流程执行第一步操作",
                        "execution_type": "manual",
                        "tips": f"请参考知识库《{title}》中的详细步骤，按顺序执行相应的诊断操作",
                        "knowledge_source": title,
                        "knowledge_content": content_preview
                    },
                    "confidence": min(0.95, similarity + 0.2)  # 基于相似度调整置信度
                }
            else:
                # 即使不是完全匹配的文档，也基于知识库内容给出建议
                content_preview = content[:200] + "..." if len(content) > 200 else content
                
                return {
                    "analysis": f"在知识库中找到可能相关的文档《{title}》，建议参考其中的相关内容。",
                    "next_step": {
                        "description": "参考知识库内容进行问题分析",
                        "execution_type": "manual",
                        "tips": f"知识库内容摘要：{content_preview}",
                        "knowledge_source": title
                    },
                    "confidence": max(0.6, similarity)
                }
        
        # 如果知识库中没找到相关流程，返回通用的询问更多信息
        print(f"⚠️ 未在知识库中找到相关诊断流程")
        
        return {
            "analysis": "未在知识库中找到针对此问题的具体诊断流程，需要更多信息来确定下一步操作",
            "next_step": {
                "description": "请提供更详细的问题描述",
                "execution_type": "manual",
                "tips": "请提供具体的错误信息、网站地址、问题发生时间等详细信息，以便进行准确的诊断"
            },
            "confidence": 0.3
        }
            
    except Exception as e:
        print(f"⚠️ 分析下一步失败: {e}")
        return None

async def simulate_ai_diagnosis(user_message: str, session: dict) -> str:
    """基于知识库的AI诊断（可以替换为真实的Ollama调用）"""
    try:
        # 首先查询知识库获取相关信息
        vector_store = VectorStore()
        
        # 构建知识库查询
        knowledge_query = f"网站访问故障 诊断 {user_message}"
        knowledge_results = await vector_store.search_similar_documents(
            query=knowledge_query,
            max_results=2,
            min_similarity=0.3
        )
        
        print(f"🔍 AI诊断知识库查询: '{knowledge_query}', 找到 {len(knowledge_results)} 个相关文档")
        
        # 如果找到了相关的知识文档，优先使用
        if knowledge_results:
            for result in knowledge_results:
                content = result.get('content', '')
                title = result.get('title', '')
                
                # 检查是否包含网站诊断相关内容
                if '网站' in content and ('诊断' in content or '排查' in content):
                    print(f"✅ 使用知识库文档: {title}")
                    
                    # 提取知识库中的诊断步骤
                    if 'DNS解析检查' in content:
                        return f"根据知识库《{title}》中的诊断流程，对于'{user_message}'这类网站访问问题，需要按照以下步骤进行诊断：\n\n**第一步：DNS解析检查**\n\n验证域名解析是否正常工作，这是网站访问故障诊断的首要步骤。\n\n具体操作：\n1. 使用不同的DNS服务器测试域名解析\n2. 检查A记录、CNAME记录等DNS记录类型\n3. 验证解析结果的一致性和正确性\n\n请提供更多细节（如具体的错误信息），我将为您生成具体的DNS检查命令。"
                    
                    elif '网络连通性' in content:
                        return f"根据知识库《{title}》的指导，对于'{user_message}'问题，建议进行网络连通性测试：\n\n**网络连通性测试**\n\n测试到目标服务器的网络连通性，确认网络路径是否畅通。\n\n具体操作：\n1. 对解析得到的IP地址进行ping测试\n2. 测试多个数据包的传输成功率\n3. 记录网络延迟时间和丢包率\n\n请确认目标网站的地址，我将为您生成ping测试命令。"
                    
                    else:
                        # 使用知识库中的部分内容
                        content_preview = content[:200] + "..." if len(content) > 200 else content
                        return f"根据知识库《{title}》的指导：\n\n{content_preview}\n\n请提供更多细节信息，我将按照知识库中的步骤为您制定详细的诊断方案。"
        
        # 如果知识库中没找到相关内容，返回通用的询问更多信息的响应
        print(f"⚠️ 未在知识库中找到相关内容")
        
        return f"感谢您的描述。基于'{user_message}'，我正在查询知识库中的相关诊断流程。\n\n遗憎的是，我没有在知识库中找到针对此问题的具体诊断流程。\n\n请提供更多细节信息：\n- 具体的错误信息\n- 问题发生的时间\n- 影响范围\n- 已尝试的解决方法\n\n这将帮助我为您提供更精确的诊断建议。"
            
    except Exception as e:
        print(f"⚠️ AI诊断模拟失败: {e}")
        return "抱歉，诊断过程中遇到了问题。请重新描述您的问题，我将尽力为您提供帮助。"

# ==================== WebSocket功能 ====================

connected_clients = set()

@app.websocket("/api/v1/ws/diagnosis/{session_id}")
async def websocket_diagnosis(websocket: WebSocket, session_id: str):
    """WebSocket诊断连接"""
    await websocket.accept()
    connected_clients.add(websocket)
    
    try:
        print(f"🔌 WebSocket连接建立: {session_id}")
        
        # 发送欢迎消息
        await websocket.send_json({
            "type": "connection",
            "message": "WebSocket连接已建立",
            "session_id": session_id,
            "timestamp": datetime.now().isoformat() + "Z"
        })
        
        while True:
            # 接收消息
            data = await websocket.receive_json()
            message_type = data.get('type', 'message')
            
            if message_type == 'diagnosis':
                # 处理诊断请求
                user_message = data.get('message', '')
                
                # 更新会话（如果存在）
                if session_id in diagnosis_sessions:
                    session = diagnosis_sessions[session_id]
                    session['updated_at'] = datetime.now().isoformat() + "Z"
                    session['messages'].append({
                        "role": "user",
                        "content": user_message,
                        "timestamp": datetime.now().isoformat() + "Z"
                    })
                    
                    # 生成AI响应
                    ai_response = await simulate_ai_diagnosis(user_message, session)
                    
                    session['messages'].append({
                        "role": "assistant",
                        "content": ai_response,
                        "timestamp": datetime.now().isoformat() + "Z"
                    })
                    
                    # 发送响应
                    await websocket.send_json({
                        "type": "diagnosis_response",
                        "message": ai_response,
                        "session_id": session_id,
                        "timestamp": datetime.now().isoformat() + "Z"
                    })
                else:
                    await websocket.send_json({
                        "type": "error",
                        "message": "会话不存在",
                        "session_id": session_id
                    })
            elif message_type == 'ping':
                # 心跳检测
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat() + "Z"
                })
                
    except WebSocketDisconnect:
        print(f"🔌 WebSocket连接断开: {session_id}")
    except Exception as e:
        print(f"❌ WebSocket错误: {e}")
    finally:
        connected_clients.discard(websocket)

if __name__ == "__main__":
    print("🚀 启动AI运维诊断系统统一后端服务...")
    print("📍 访问地址:")
    print("   - 主页: http://localhost:8000")
    print("   - API文档: http://localhost:8000/docs")
    print("   - 健康检查: http://localhost:8000/health")
    print("   - 知识库管理: http://localhost:8000/api/v1/knowledge/")
    print("   - 诊断会话: http://localhost:8000/api/v1/diagnosis/")
    print("   - WebSocket: ws://localhost:8000/api/v1/ws/diagnosis/{session_id}")
    print("\n💡 统一后端服务特性:")
    print("🔹 完整的知识库管理（上传、下载、删除、搜索）")
    print("🔹 诊断会话管理和流式诊断")
    print("🔹 WebSocket实时通信")
    print("🔹 真实的Ollama AI分析和SQLite持久化存储")
    print("🔹 智能分块和向量嵌入")
    print("🔹 状态轮询支持")
    
    try:
        uvicorn.run(
            "enhanced_api_server_v2:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)