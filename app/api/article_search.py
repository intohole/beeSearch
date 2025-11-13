import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field

from app.service.article_search import AsyncWhooshIndexManager

# 配置日志
logger = logging.getLogger(__name__)

# 创建API路由器
router = APIRouter(
    prefix="/article_search",
    tags=["文章搜索"],
    responses={404: {"description": "Not found"}},
)

# 初始化索引管理器
index_manager = AsyncWhooshIndexManager()


# 请求和响应模型
class DocumentRequest(BaseModel):
    """文档请求模型"""
    id: str = Field(..., description="文档ID")
    title: str = Field(..., description="文档标题")
    content: str = Field(..., description="文档内容")
    keywords: List[str] = Field(default=[], description="关键词列表")
    create_at: Optional[datetime] = Field(default=None, description="创建时间")


class DocumentResponse(BaseModel):
    """文档响应模型"""
    id: str
    title: str
    content: str
    keywords: List[str]
    create_at: Optional[datetime]


class SearchRequest(BaseModel):
    """搜索请求模型"""
    query: str = Field(..., description="搜索查询字符串")
    include_keywords: bool = Field(default=False, description="是否包含关键词字段")
    page: int = Field(default=1, ge=1, description="页码")
    per_page: int = Field(default=10, ge=1, le=100, description="每页数量")


class SearchResponse(BaseModel):
    """搜索响应模型"""
    items: List[Dict[str, Any]]
    total: int
    page: int
    per_page: int


class BulkDocumentsRequest(BaseModel):
    """批量文档请求模型"""
    documents: List[DocumentRequest] = Field(..., description="文档列表")


# API端点
@router.post("/documents", response_model=dict)
async def add_document(document: DocumentRequest):
    """
    添加单篇文档到索引
    """
    try:
        create_at = document.create_at or datetime.now()
        await index_manager.async_add_document(
            id=document.id,
            title=document.title,
            content=document.content,
            keyword=document.keywords,
            create_at=create_at
        )
        return {"message": "文档添加成功", "id": document.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加文档失败: {str(e)}")


@router.post("/documents/bulk", response_model=dict)
async def bulk_add_documents(request: BulkDocumentsRequest):
    """
    批量添加文档到索引
    """
    try:
        documents = []
        for doc in request.documents:
            create_at = doc.create_at or datetime.now()
            documents.append({
                "id": doc.id,
                "title": doc.title,
                "content": doc.content,
                "keyword": doc.keywords,
                "create_at": create_at
            })
        
        logger.info(f"准备批量添加 {len(documents)} 篇文档")
        await index_manager.async_bulk_add_documents(documents)
        return {"message": f"成功添加 {len(documents)} 篇文档"}
    except Exception as e:
        import traceback
        error_msg = f"批量添加文档失败: {str(e)}\n{traceback.format_exc()}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)


@router.put("/documents/{document_id}", response_model=dict)
async def update_document(document_id: str, document: DocumentRequest):
    """
    更新索引中的文档
    """
    try:
        create_at = document.create_at or datetime.now()
        await index_manager.async_update_document(
            id=document_id,
            title=document.title,
            content=document.content,
            keyword=document.keywords,
            create_at=create_at
        )
        return {"message": "文档更新成功", "id": document_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新文档失败: {str(e)}")


@router.get("/search", response_model=SearchResponse)
async def search_documents(
    query: str = Query(..., description="搜索查询字符串"),
    include_keywords: bool = Query(default=False, description="是否包含关键词字段"),
    page: int = Query(default=1, ge=1, description="页码"),
    per_page: int = Query(default=10, ge=1, le=100, description="每页数量")
):
    """
    搜索文档
    """
    try:
        results = await index_manager.async_search_with_score(
            query_str=query,
            page=page,
            per_page=per_page,
            include_keywords=include_keywords
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/search", response_model=SearchResponse)
async def search_documents_with_filters(
    query: str = Body(..., description="搜索查询字符串"),
    include_keywords: bool = Body(default=False, description="是否包含关键词字段"),
    page: int = Body(default=1, ge=1, description="页码"),
    per_page: int = Body(default=10, ge=1, le=100, description="每页数量"),
    filters: Optional[Dict[str, Any]] = Body(default=None, description="过滤条件")
):
    """
    带过滤条件的搜索文档
    """
    try:
        results = await index_manager.async_search_with_filters_and_score(
            query_str=query,
            filters=filters,
            page=page,
            per_page=per_page,
            include_keywords=include_keywords
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/optimize", response_model=dict)
async def optimize_index():
    """
    优化索引
    """
    try:
        await index_manager.async_optimize_index()
        return {"message": "索引优化成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"索引优化失败: {str(e)}")


@router.post("/flush", response_model=dict)
async def flush_buffer():
    """
    刷新缓冲区，将缓冲的文档写入索引
    """
    try:
        # 检查是否有缓冲区需要刷新
        if hasattr(index_manager, '_buffer') and index_manager._buffer:
            # 强制刷新缓冲区
            index_manager._flush_buffer()
            return {"message": f"缓冲区刷新成功，共刷新 {len(index_manager._buffer)} 篇文档"}
        else:
            return {"message": "缓冲区为空，无需刷新"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"缓冲区刷新失败: {str(e)}")