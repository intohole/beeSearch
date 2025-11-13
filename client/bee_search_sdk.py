"""
BeeSearch SDK - 极简客户端
最简单的调用方式，直接复制使用，无需额外封装

使用示例:
    >>> from bee_search_sdk import BeeSearchClient
    >>> client = BeeSearchClient()
    >>> client.add_document("doc1", "标题", "内容")
    >>> results = client.search("关键词")
    >>> print(results)
"""

import requests
import json
from typing import List, Dict, Any, Optional


class BeeSearchClient:
    """BeeSearch 极简客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8201", timeout: int = 30):
        """
        初始化客户端
        
        Args:
            base_url: 服务地址，默认 http://localhost:8201
            timeout: 请求超时时间，默认30秒
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
    
    def add_document(self, 
                    doc_id: str, 
                    title: str, 
                    content: str, 
                    keywords: List[str] = None) -> Dict[str, Any]:
        """
        添加单篇文档
        
        Args:
            doc_id: 文档唯一ID
            title: 文档标题
            content: 文档内容
            keywords: 关键词列表，可选
            
        Returns:
            响应结果
            
        Example:
            >>> client = BeeSearchClient()
            >>> result = client.add_document("doc1", "测试标题", "测试内容", ["关键词"])
        """
        url = f"{self.base_url}/article_search/documents"
        data = {
            "id": doc_id,
            "title": title,
            "content": content,
            "keywords": keywords or []
        }
        
        response = self.session.post(url, json=data, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
    
    def add_documents_bulk(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量添加文档
        
        Args:
            documents: 文档列表，每个文档包含id, title, content, keywords字段
            
        Returns:
            响应结果
            
        Example:
            >>> docs = [{"id": "1", "title": "标题1", "content": "内容1"}]
            >>> result = client.add_documents_bulk(docs)
        """
        url = f"{self.base_url}/article_search/documents/bulk"
        data = {"documents": documents}
        
        response = self.session.post(url, json=data, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
    
    def search(self, 
               query: str,
               page: int = 1,
               per_page: int = 10) -> Dict[str, Any]:
        """
        搜索文档
        
        Args:
            query: 搜索关键词
            page: 页码，默认1
            per_page: 每页数量，默认10
            
        Returns:
            搜索结果
            
        Example:
            >>> results = client.search("关键词", page=1, per_page=5)
            >>> print(f"找到 {results['total']} 条结果")
        """
        url = f"{self.base_url}/article_search/search"
        params = {
            "query": query,
            "page": page,
            "per_page": per_page
        }
        
        response = self.session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
    
    def flush_index(self) -> Dict[str, Any]:
        """
        刷新索引缓冲区
        
        Returns:
            操作结果
            
        Example:
            >>> result = client.flush_index()
        """
        url = f"{self.base_url}/article_search/flush"
        response = self.session.post(url, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            服务是否正常
            
        Example:
            >>> if client.health_check():
            ...     print("服务正常")
        """
        try:
            url = f"{self.base_url}/article_search/search"
            response = self.session.get(url, params={"query": "test"}, timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def close(self):
        """关闭客户端连接"""
        if self.session:
            self.session.close()
    
    def __enter__(self):
        """支持上下文管理器"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出时自动关闭"""
        self.close()


# 便捷函数
def create_client(base_url: str = "http://localhost:8201", timeout: int = 30) -> BeeSearchClient:
    """
    创建BeeSearch客户端
    
    Args:
        base_url: 服务地址
        timeout: 超时时间
        
    Returns:
        BeeSearchClient实例
    """
    return BeeSearchClient(base_url=base_url, timeout=timeout)