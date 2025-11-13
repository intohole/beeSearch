# whoosh_manager.py
import os
import asyncio
from logging import getLogger
from threading import Lock
from functools import wraps

from filelock import FileLock, Timeout
from whoosh.fields import Schema, TEXT, ID, KEYWORD, DATETIME
from whoosh.qparser import MultifieldParser
from whoosh.sorting import MultiFacet, ScoreFacet, FieldFacet
from whoosh import index

# 导入配置管理器
from app.config import get_config
config = get_config()

# 根据配置选择分析器
analyzer_type = config.get('analyzer.type', 'remote')

if analyzer_type == 'remote':
    try:
        # 优先使用远程分词服务
        from app.service.remote import ChineseAnalyzer
        print("使用远程中文分词服务")
    except ImportError as e:
        print(f"远程分词服务导入失败: {e}，尝试使用本地分析器")
        try:
            # 回退到本地自定义分析器
            from app.utils.chinese_analyzer import chinese_analyzer as ChineseAnalyzer
            print("使用本地自定义中文分析器")
        except ImportError:
            # 如果自定义分析器不可用，使用简单的替代方案
            from whoosh.analysis import StandardAnalyzer
            ChineseAnalyzer = StandardAnalyzer()
            print("警告: 使用标准分析器作为中文分析器的替代方案")
elif analyzer_type == 'local':
    try:
        # 使用本地自定义分析器
        from app.utils.chinese_analyzer import chinese_analyzer as ChineseAnalyzer
        print("使用本地自定义中文分析器")
    except ImportError:
        # 如果自定义分析器不可用，使用简单的替代方案
        from whoosh.analysis import StandardAnalyzer
        ChineseAnalyzer = StandardAnalyzer()
        print("警告: 使用标准分析器作为中文分析器的替代方案")
else:
    # 默认使用标准分析器
    from whoosh.analysis import StandardAnalyzer
    ChineseAnalyzer = StandardAnalyzer()
    print("警告: 使用标准分析器")

# 由于common和warp模块可能不存在，我们先使用简单的替代方案
try:
    from common import current_directory
except ImportError:
    import os
    current_directory = os.path.dirname(os.path.abspath(__file__))

try:
    from warp import singleton
except ImportError:
    def singleton(cls):
        """单例模式装饰器，替代warp.singleton"""
        instances = {}
        lock = Lock()
        
        def get_instance(*args, **kwargs):
            if cls not in instances:
                with lock:
                    if cls not in instances:
                        instances[cls] = cls(*args, **kwargs)
            return instances[cls]
        
        return get_instance


# 移除async_to_sync装饰器，因为我们不再使用它
# def async_to_sync(func):
#     """装饰器：将异步函数转换为同步函数，用于向后兼容"""
#     @wraps(func)
#     def wrapper(*args, **kwargs):
#         loop = asyncio.get_event_loop()
#         if loop.is_running():
#             # 如果已经在事件循环中，创建新任务
#             import concurrent.futures
#             with concurrent.futures.ThreadPoolExecutor() as executor:
#                 future = executor.submit(asyncio.run, func(*args, **kwargs))
#                 return future.result()
#         else:
#             # 如果没有事件循环，直接运行
#             return asyncio.run(func(*args, **kwargs))
#     return wrapper


@singleton
class AsyncWhooshIndexManager:
    """异步Whoosh索引管理器"""

    def __init__(self, index_dir=None, app=None):
        self.ix = None
        self.logger = getLogger(__name__)  # 获取当前模块的logger
        
        # 从配置中获取参数
        self.index_dir = index_dir or config.get('search.index_dir', 'indexdir')
        self.write_batch_size = config.get('search.write_batch_size', 100)
        self.max_results = config.get('search.max_results', 1000)
        self.default_per_page = config.get('search.default_per_page', 10)
        self.max_per_page = config.get('search.max_per_page', 100)
        
        lock_file = os.path.join(current_directory, "index.lock")
        self.lock = FileLock(lock_file)
        self.write_lock = Lock()  # 线程级别的锁用于写操作
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        """初始化应用"""
        try:
            with self.lock.acquire(timeout=20):  # 尝试获取锁，等待最多20秒
                if not os.path.exists(self.index_dir):
                    os.makedirs(self.index_dir, exist_ok=True)
                    self.create_index()
                else:
                    try:
                        self.ix = index.open_dir(self.index_dir)
                        self.logger.info(f"Opened existing index at {self.index_dir}")
                    except index.EmptyIndexError:
                        # 如果目录存在但索引为空，创建新索引
                        self.logger.info(f"Index directory exists but is empty, creating new index at {self.index_dir}")
                        self.create_index()
        except Timeout:
            self.logger.error("Timeout while trying to acquire the lock.")
            raise

    def create_index(self):
        """创建索引"""
        self.logger.info("Creating index...")
        schema = Schema(
            id=ID(stored=True, unique=True),
            title=TEXT(stored=True, analyzer=ChineseAnalyzer),
            content=TEXT(stored=True, analyzer=ChineseAnalyzer),
            keyword=KEYWORD(stored=True, commas=True, scorable=True, analyzer=ChineseAnalyzer),
            create_at=DATETIME(stored=True)
        )
        self.ix = index.create_in(self.index_dir, schema)
        self.logger.info("Index created.")

    async def async_add_document(self, id, title, content, keyword, create_at):
        """异步添加单篇文档"""
        # 使用线程池执行器运行同步的索引操作
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._sync_add_document, id, title, content, keyword, create_at)

    def _sync_add_document(self, id, title, content, keyword, create_at):
        """同步添加文档的内部方法"""
        with self.write_lock:
            # 使用缓冲队列减少写入频率
            if not hasattr(self, "_buffer"):
                self._buffer = []
                self._writer = self.ix.writer()  # 初始化写入器

            try:
                self._buffer.append({
                    "id": id,
                    "title": title,
                    "content": content,
                    "keyword": keyword,
                    "create_at": create_at
                })

                # 批量到达阈值时提交
                if len(self._buffer) >= self.write_batch_size:
                    self._flush_buffer()
                    # 提交后重新创建writer
                    self._writer = self.ix.writer()

            except Exception as e:
                self.logger.error(f"缓冲写入失败: {e}")
                if hasattr(self, '_writer') and self._writer:
                    self._writer.cancel()
                self._writer = self.ix.writer()  # 重建写入器
                self._buffer.clear()
                raise

    def _flush_buffer(self):
        """批量提交缓冲数据"""
        if not self._buffer:
            return

        try:
            # 批量操作减少IO
            for doc in self._buffer:
                self._writer.add_document(
                    id=doc['id'],
                    title=doc['title'][:1024],  # 保持长度截断
                    content=doc['content'],
                    keyword=','.join(doc['keyword']) if isinstance(doc['keyword'], list) else doc['keyword'],
                    create_at=doc['create_at']
                )
            self._writer.commit()
            self.logger.info(f"批量提交 {len(self._buffer)} 篇文档")

        except Exception as e:
            self.logger.error(f"批量提交失败: {e}")
            self._writer.cancel()
            raise
        finally:
            self._buffer.clear()
            # 重新创建writer以备后续使用
            self._writer = self.ix.writer()

    async def async_bulk_add_documents(self, documents):
        """异步批量添加文档"""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._sync_bulk_add_documents, documents)

    def _sync_bulk_add_documents(self, documents):
        """同步批量添加文档的内部方法"""
        if not documents:
            return

        with self.write_lock:
            # 如果缓冲区中有文档，先提交
            if hasattr(self, "_buffer") and self._buffer:
                self._flush_buffer()
            
            writer = self.ix.writer()
            try:
                # 分组写入提高效率
                for i in range(0, len(documents), self.write_batch_size):
                    batch = documents[i:i + self.write_batch_size]
                    self._process_batch(writer, batch)
                
                # 提交所有更改
                writer.commit()

            except Exception as e:
                self.logger.error(f"批量添加中断: {e}")
                writer.cancel()
                raise

    def _process_batch(self, writer, batch):
        """处理单批写入"""
        for doc in batch:
            writer.add_document(
                id=doc['id'],
                title=doc.get('title', '')[:1024],  # 防止标题过长
                content=doc.get('content', ''),
                keyword=','.join(doc.get('keyword', [])),
                create_at=doc.get('create_at')
            )

    async def async_update_document(self, id, title, content, keyword, create_at):
        """异步更新文档"""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._sync_update_document, id, title, content, keyword, create_at)

    def _sync_update_document(self, id, title, content, keyword, create_at):
        """同步更新文档的内部方法"""
        # 将删除和添加合并为一个原子操作
        with self.write_lock:
            # 如果缓冲区中有文档，先提交
            if hasattr(self, "_buffer") and self._buffer:
                self._flush_buffer()
            
            writer = self.ix.writer()
            try:
                writer.delete_by_term('id', id)
                writer.add_document(
                    id=id,
                    title=title[:1024],
                    content=content,
                    keyword=','.join(keyword) if isinstance(keyword, list) else keyword,
                    create_at=create_at
                )
                writer.commit()

            except Exception as e:
                writer.cancel()
                raise

    def __del__(self):
        """析构时确保提交缓冲数据"""
        if hasattr(self, "_buffer") and self._buffer:
            try:
                self._flush_buffer()
            except Exception as e:
                self.logger.warning(f"最终提交失败: {e}")
        self.close()

    async def async_search(self, query_str, include_keywords=False):
        """异步搜索"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._sync_search, query_str, include_keywords)

    def _sync_search(self, query_str, include_keywords):
        """同步搜索的内部方法"""
        with self.ix.searcher() as searcher:
            fields = ["title", "content"]
            if include_keywords:
                fields.append("keyword")
            return self._search_base(query_str, searcher, fields)

    async def async_search_with_score(self, query_str, page=1, per_page=10, include_keywords=False):
        """异步带分页和评分的搜索"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._sync_search_with_score, query_str, page, per_page, include_keywords
        )

    def _sync_search_with_score(self, query_str, page, per_page, include_keywords):
        """同步带分页和评分搜索的内部方法"""
        with self.ix.searcher() as searcher:
            fields = ["title", "content"]
            if include_keywords:
                fields.append("keyword")
            sortedby = MultiFacet([
                ScoreFacet(),
                FieldFacet("create_at", reverse=True)
            ])
            return self._search_base(
                query_str, searcher, fields, sortedby=sortedby, page=page, per_page=per_page
            )

    async def async_search_with_filters_and_score(self, query_str, filters=None, page=1, per_page=10, include_keywords=False):
        """异步带过滤条件和评分的搜索"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._sync_search_with_filters_and_score, query_str, filters, page, per_page, include_keywords
        )

    def _sync_search_with_filters_and_score(self, query_str, filters, page, per_page, include_keywords):
        """同步带过滤条件和评分搜索的内部方法"""
        with self.ix.searcher() as searcher:
            fields = ["title", "content"]
            if include_keywords:
                fields.append("keyword")
            sortedby = MultiFacet([
                ScoreFacet(),
                FieldFacet("create_at", reverse=True)
            ])
            return self._search_base(
                query_str, searcher, fields, sortedby=sortedby, filters=filters, page=page, per_page=per_page
            )

    def _search_base(self, query_str, searcher, fields, sortedby=None, filters=None, page=1, per_page=None):
        """
        基础搜索功能，负责构建查询并执行搜索。
        :param query_str: 查询字符串
        :param searcher: 已打开的索引搜索器
        :param fields: 要解析的字段列表
        :param sortedby: 排序条件，默认为None
        :param filters: 过滤条件，默认为None
        :param page: 当前页码，默认为第一页
        :param per_page: 每页显示的条目数，默认为None表示不进行分页
        :return: 搜索结果或分页后的结果列表
        """
        # 如果per_page为None，使用配置中的默认值
        if per_page is None:
            per_page = self.default_per_page
        
        # 确保per_page不超过最大值
        per_page = min(per_page, self.max_per_page)
        
        parser = MultifieldParser(fields, schema=self.ix.schema)
        query = parser.parse(query_str)
        if filters:
            results = searcher.search(query, filter=filters, limit=None, sortedby=sortedby)
        else:
            results = searcher.search(query, limit=None, sortedby=sortedby)

        self.logger.info(f"Searched for '{query_str}', found {len(results)} results.")

        total = len(results)
        start = (page - 1) * per_page
        end = start + per_page
        paged_results = results[start:end]
        return {
            'items': [dict(r) for r in paged_results],
            'total': total,
            'page': page,
            'per_page': per_page,
        }

    async def async_optimize_index(self):
        """异步优化索引"""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._sync_optimize_index)

    def _sync_optimize_index(self):
        """同步优化索引的内部方法"""
        with self.write_lock:
            writer = self.ix.writer()
            try:
                writer.commit()
                self.logger.info("Index optimized.")
            except Exception as e:
                writer.cancel()
                self.logger.error(f"Error during index optimization: {e}")
                raise

    def close(self):
        """关闭索引"""
        if self.ix:
            self.ix.close()


# 同步版本的WhooshIndexManager已移至whoosh_manager_sync.py文件中
# 这样可以避免在导入时出现的问题
