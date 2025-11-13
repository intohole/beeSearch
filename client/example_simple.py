"""
BeeSearch SDK 使用示例
直接复制使用，无需额外封装
"""

from bee_search_sdk import BeeSearchClient


def quick_start():
    """快速开始示例"""
    
    # 创建客户端
    client = BeeSearchClient()
    
    try:
        # 1. 添加文档
        client.add_document(
            doc_id="doc1",
            title="Python编程指南",
            content="Python是一种简洁优雅的编程语言，适合初学者学习。",
            keywords=["Python", "编程", "入门"]
        )
        print("✓ 文档添加成功")
        
        # 2. 批量添加文档
        documents = [
            {
                "id": "doc2",
                "title": "机器学习基础",
                "content": "机器学习让计算机能够从数据中学习模式。"
            },
            {
                "id": "doc3", 
                "title": "深度学习入门",
                "content": "深度学习使用神经网络进行复杂的学习任务。"
            }
        ]
        client.add_documents_bulk(documents)
        print("✓ 批量文档添加成功")
        
        # 3. 搜索文档
        results = client.search("学习", page=1, per_page=10)
        print(f"✓ 搜索完成，找到 {results['total']} 条结果")
        
        for item in results['items']:
            print(f"  - {item['title']}: {item['content'][:30]}...")
            
    finally:
        client.close()


def chinese_search_example():
    """中文搜索示例"""
    
    with BeeSearchClient() as client:
        
        # 添加中文文档
        docs = [
            {
                "id": "chinese1",
                "title": "北京旅游攻略",
                "content": "北京是中国的首都，有故宫、天安门等景点。"
            },
            {
                "id": "chinese2",
                "title": "上海美食推荐",
                "content": "上海小笼包、生煎包都是特色美食。"
            }
        ]
        
        client.add_documents_bulk(docs)
        
        # 中文搜索
        queries = ["北京", "上海", "旅游", "美食"]
        for query in queries:
            results = client.search(query)
            if results['total'] > 0:
                print(f"搜索'{query}'找到 {results['total']} 条结果")


if __name__ == "__main__":
    print("BeeSearch SDK 使用示例")
    print("=" * 30)
    
    # 检查服务是否正常
    client = BeeSearchClient()
    if client.health_check():
        print("✓ 服务连接正常")
        
        # 运行示例
        quick_start()
        print()
        chinese_search_example()
        
    else:
        print("✗ 服务连接失败，请确保服务已启动")
        print("  启动服务: python3 main.py")
    
    client.close()