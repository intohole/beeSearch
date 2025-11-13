# BeeSearch SDK

极简的BeeSearch搜索服务客户端，直接复制使用，无需额外封装。

## 快速开始

### 1. 安装依赖

```bash
pip install requests
```

### 2. 复制SDK文件

将 `bee_search_sdk.py` 文件复制到你的项目中即可使用。

### 3. 基本使用

```python
from bee_search_sdk import BeeSearchClient

# 创建客户端
client = BeeSearchClient()

# 添加文档
client.add_document(
    doc_id="doc1",
    title="Python编程指南", 
    content="Python是一种简洁优雅的编程语言",
    keywords=["Python", "编程"]
)

# 搜索文档
results = client.search("Python")
print(f"找到 {results['total']} 条结果")

# 关闭客户端
client.close()
```

## API参考

### BeeSearchClient类

#### 初始化
```python
client = BeeSearchClient(
    base_url="http://localhost:8201",  # 服务地址
    timeout=30                         # 超时时间(秒)
)
```

#### 添加单篇文档
```python
result = client.add_document(
    doc_id="唯一ID",
    title="文档标题",
    content="文档内容",
    keywords=["关键词1", "关键词2"]  # 可选
)
```

#### 批量添加文档
```python
documents = [
    {
        "id": "doc1",
        "title": "标题1", 
        "content": "内容1"
    },
    {
        "id": "doc2",
        "title": "标题2",
        "content": "内容2"
    }
]
result = client.add_documents_bulk(documents)
```

#### 搜索文档
```python
results = client.search(
    query="搜索关键词",
    page=1,          # 页码，默认1
    per_page=10      # 每页数量，默认10
)

# 处理搜索结果
for item in results['items']:
    print(f"标题: {item['title']}")
    print(f"内容: {item['content']}")
```

#### 健康检查
```python
if client.health_check():
    print("服务正常")
else:
    print("服务异常")
```

#### 刷新索引
```python
client.flush_index()  # 刷新索引缓冲区
```

### 上下文管理器支持

```python
# 使用with语句自动管理连接
with BeeSearchClient() as client:
    client.add_document("doc1", "标题", "内容")
    results = client.search("关键词")
    # 自动关闭连接
```

### 便捷函数

```python
from bee_search_sdk import create_client

# 创建客户端
client = create_client(base_url="http://localhost:8201")
```

## 完整示例

```python
from bee_search_sdk import BeeSearchClient

def main():
    # 创建客户端
    client = BeeSearchClient()
    
    try:
        # 检查服务状态
        if not client.health_check():
            print("服务未启动")
            return
        
        # 添加测试文档
        client.add_document(
            doc_id="test1",
            title="Python教程",
            content="Python是一种简单易学的编程语言",
            keywords=["Python", "教程"]
        )
        
        # 批量添加文档
        documents = [
            {
                "id": "test2",
                "title": "Java教程",
                "content": "Java是一种面向对象的编程语言"
            },
            {
                "id": "test3", 
                "title": "JavaScript教程",
                "content": "JavaScript是一种脚本语言"
            }
        ]
        client.add_documents_bulk(documents)
        
        # 搜索文档
        results = client.search("教程")
        print(f"找到 {results['total']} 条结果")
        
        for item in results['items']:
            print(f"- {item['title']}: {item['content']}")
            
    finally:
        client.close()

if __name__ == "__main__":
    main()
```

## 错误处理

SDK会在请求失败时抛出异常，建议进行适当的错误处理：

```python
try:
    client.add_document("doc1", "标题", "内容")
except requests.exceptions.RequestException as e:
    print(f"请求失败: {e}")
except Exception as e:
    print(f"其他错误: {e}")
```

## 依赖

- Python 3.7+
- requests

## 服务要求

确保BeeSearch服务已启动：
```bash
python3 main.py
```

默认服务地址：http://localhost:8201