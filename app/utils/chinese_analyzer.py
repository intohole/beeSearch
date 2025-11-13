#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自定义中文分析器
"""

from whoosh.analysis import Tokenizer, Token, RegexTokenizer, LowercaseFilter, StopFilter
from whoosh.analysis import StandardAnalyzer
import re

# 尝试导入jieba分词库
try:
    import jieba
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False
    print("警告: jieba库未安装，将使用简单的中文分析器")

class ChineseTokenizer(Tokenizer):
    """中文分词器"""
    def __init__(self):
        # 匹配中文字符、英文单词、数字
        self.pattern = re.compile(r'[\u4e00-\u9fff]+|[a-zA-Z]+|\d+', re.UNICODE)
    
    def __call__(self, value, positions=False, chars=False, keeporiginal=False, 
                 removestops=True, start_pos=0, start_char=0, mode='', **kwargs):
        # 先使用正则表达式分词
        matches = self.pattern.finditer(value)
        pos = start_pos
        char_pos = start_char
        
        for match in matches:
            text = match.group()
            start = match.start()
            end = match.end()
            
            # 如果jieba可用，对中文进行进一步分词
            if JIEBA_AVAILABLE and re.match(r'[\u4e00-\u9fff]+', text):
                for word in jieba.cut(text):
                    if word.strip():  # 忽略空字符串
                        t = Token(text=word)
                        if positions:
                            t.pos = pos
                            pos += 1
                        if chars:
                            t.startchar = char_pos + start
                            t.endchar = char_pos + start + len(word)
                        yield t
            else:
                t = Token(text=text)
                if positions:
                    t.pos = pos
                    pos += 1
                if chars:
                    t.startchar = char_pos + start
                    t.endchar = char_pos + end
                yield t

class ChineseAnalyzer:
    """中文分析器"""
    def __init__(self):
        self.tokenizer = ChineseTokenizer()
        self.filters = [LowercaseFilter(), StopFilter()]
    
    def __call__(self, value, **kwargs):
        chain = self.tokenizer(value, **kwargs)
        for filter_func in self.filters:
            chain = filter_func(chain)
        return chain
    
    def __repr__(self):
        return "ChineseAnalyzer()"

# 创建全局分析器实例
chinese_analyzer = ChineseAnalyzer()

# 如果jieba不可用，提供一个简单的替代方案
if not JIEBA_AVAILABLE:
    # 使用标准分析器作为替代
    chinese_analyzer = StandardAnalyzer()
    print("使用标准分析器作为中文分析器的替代方案")