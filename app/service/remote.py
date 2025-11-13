from __future__ import unicode_literals

import re
import asyncio
from functools import wraps

from whoosh.analysis import LowercaseFilter, StopFilter, StemFilter
from whoosh.analysis import Tokenizer, Token
from whoosh.lang.porter import stem

from .remote_api import async_request_service, request_service


def async_to_sync(func):
    """装饰器：将异步函数转换为同步函数，用于向后兼容"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中，创建新任务
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, func(*args, **kwargs))
                return future.result()
        else:
            # 如果没有事件循环，直接运行
            return asyncio.run(func(*args, **kwargs))
    return wrapper


async def async_seg(text: str, type: int = 0, Hmm=True):
    """异步中文分词函数"""
    request = {"text": text, "type": type, "hmm": Hmm}
    return await async_request_service(
        method="POST",
        service_endpoint="/earth/seg",
        request_data=request
    )


# 为了向后兼容，保留同步版本的函数
def seg(text: str, type: int = 0, Hmm=True):
    """同步中文分词函数，向后兼容版本"""
    loop = asyncio.get_event_loop()
    if loop.is_running():
        # 如果已经在事件循环中，创建新任务
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, async_seg(text, type, Hmm))
            return future.result()
    else:
        # 如果没有事件循环，直接运行
        return asyncio.run(async_seg(text, type, Hmm))


STOP_WORDS = frozenset(('a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'can',
                        'for', 'from', 'have', 'if', 'in', 'is', 'it', 'may',
                        'not', 'of', 'on', 'or', 'tbd', 'that', 'the', 'this',
                        'to', 'us', 'we', 'when', 'will', 'with', 'yet',
                        'you', 'your', '的', '了', '和'))

accepted_chars = re.compile(r"[\u4E00-\u9FD5]+")


class ChineseTokenizer(Tokenizer):
    """中文分词器，支持同步和异步操作"""

    def __call__(self, text, **kargs):
        # 检查是否在异步上下文中
        try:
            loop = asyncio.get_running_loop()
            # 如果在异步上下文中，使用异步分词
            if loop.is_running():
                # 创建一个同步生成器，但在内部使用异步操作
                return self._async_call_sync(text, **kargs)
        except RuntimeError:
            # 没有运行的事件循环，使用同步方式
            pass
            
        # 同步方式
        words = seg(text, type=3, Hmm=True)
        token = Token()
        for i, (w, start_pos, stop_pos) in enumerate(words):
            if not accepted_chars.match(w) and len(w) <= 1:
                continue
            token.original = token.text = w
            token.pos = start_pos if start_pos is not None else i  # 确保pos属性存在
            token.startchar = start_pos if start_pos is not None else 0
            token.endchar = stop_pos if stop_pos is not None else len(w)
            yield token

    def _async_call_sync(self, text, **kargs):
        """在同步上下文中调用异步函数"""
        # 使用run_coroutine_threadsafe在同步上下文中运行异步代码
        loop = asyncio.get_event_loop()
        future = asyncio.run_coroutine_threadsafe(self._async_tokenize(text), loop)
        words = future.result()
        
        token = Token()
        for i, (w, start_pos, stop_pos) in enumerate(words):
            if not accepted_chars.match(w) and len(w) <= 1:
                continue
            token.original = token.text = w
            token.pos = start_pos if start_pos is not None else i  # 确保pos属性存在
            token.startchar = start_pos if start_pos is not None else 0
            token.endchar = stop_pos if stop_pos is not None else len(w)
            yield token

    async def _async_tokenize(self, text):
        """异步分词方法"""
        return await async_seg(text, type=3, Hmm=True)


# 创建中文分析器
ChineseAnalyzer = (ChineseTokenizer() | LowercaseFilter() |
                   StopFilter(stoplist=STOP_WORDS, minsize=1) |
                   StemFilter(stemfn=stem, ignore=None, cachesize=50000))
