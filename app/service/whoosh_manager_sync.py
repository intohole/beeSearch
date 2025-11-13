# whoosh_manager_sync.py
import asyncio
import concurrent.futures
from app.service.article_search import AsyncWhooshIndexManager


class WhooshIndexManager(AsyncWhooshIndexManager):
    """同步Whoosh索引管理器，继承自异步版本并提供同步接口"""
    
    def add_document(self, id, title, content, keyword, create_at):
        """同步添加单篇文档"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_add_document(id, title, content, keyword, create_at))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_add_document(id, title, content, keyword, create_at))
    
    def bulk_add_documents(self, documents):
        """同步批量添加文档"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_bulk_add_documents(documents))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_bulk_add_documents(documents))
    
    def update_document(self, id, title, content, keyword, create_at):
        """同步更新文档"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_update_document(id, title, content, keyword, create_at))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_update_document(id, title, content, keyword, create_at))
    
    def search(self, query_str, include_keywords=False):
        """同步搜索"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_search(query_str, include_keywords))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_search(query_str, include_keywords))
    
    def search_with_score(self, query_str, page=1, per_page=10, include_keywords=False):
        """同步带分页和评分的搜索"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_search_with_score(query_str, page, per_page, include_keywords))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_search_with_score(query_str, page, per_page, include_keywords))
    
    def search_with_filters_and_score(self, query_str, filters=None, page=1, per_page=10, include_keywords=False):
        """同步带过滤条件和评分的搜索"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_search_with_filters_and_score(query_str, filters, page, per_page, include_keywords))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_search_with_filters_and_score(query_str, filters, page, per_page, include_keywords))
    
    def optimize_index(self):
        """同步优化索引"""
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, self.async_optimize_index())
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(self.async_optimize_index())