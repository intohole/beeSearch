from typing import Any, Dict, Optional
import httpx
import asyncio
from functools import wraps

# 由于common模块可能不存在，我们先使用简单的日志记录
try:
    from common import app
    logger = app.logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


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


async def async_request_service(
        method: str,
        service_endpoint: str,
        request_data: Optional[Dict[str, Any]] = None,
        base_url: str = "http://127.0.0.1:8000",
        headers: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    发起一个异步HTTP请求到指定服务端点。
    """
    url = f"{base_url}{service_endpoint}"
    final_headers = {"Content-Type": "application/json"}
    if headers:
        final_headers.update(headers)

    try:
        async with httpx.AsyncClient() as client:
            response = await _async_send_request(client, method, url, request_data, final_headers)
            return await _async_handle_response(service_endpoint, response)
    except Exception as e:
        logger.error(f"An error occurred during the request to {service_endpoint}: {e}")
        raise


async def _async_send_request(client: httpx.AsyncClient, method: str, url: str,
                             request_data: Optional[Dict[str, Any]], headers: Dict[str, str]) -> httpx.Response:
    """
    发送异步HTTP请求的内部方法。
    """
    if method.upper() == 'POST':
        return await client.post(url, json=request_data, headers=headers)
    elif method.upper() == 'GET':
        return await client.get(url, params=request_data, headers=headers)
    else:
        raise ValueError("Unsupported HTTP method")


async def _async_handle_response(endpoint: str, response: httpx.Response) -> Dict[str, Any]:
    """
    处理异步HTTP响应并构造ResponseModel。
    """
    try:
        response.raise_for_status()
        response_json = response.json()
        if response.status_code == 200 and "result" in response_json:
            return response_json["result"]
        else:
            logger.error(
                f"Remote service returned unexpected structure or status code: {response.status_code}"
            )
            return {}
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error occurred for {endpoint}: {e.response.text}")
        return {}
    except Exception as e:
        logger.error(f"An unexpected error occurred for {endpoint}: {e}")
        return {}


# 为了向后兼容，保留同步版本的函数
def request_service(
        method: str,
        service_endpoint: str,
        request_data: Optional[Dict[str, Any]] = None,
        base_url: str = "http://127.0.0.1:8000",
        headers: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """同步HTTP请求函数，向后兼容版本"""
    loop = asyncio.get_event_loop()
    if loop.is_running():
        # 如果已经在事件循环中，创建新任务
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, async_request_service(method, service_endpoint, request_data, base_url, headers))
            return future.result()
    else:
        # 如果没有事件循环，直接运行
        return asyncio.run(async_request_service(method, service_endpoint, request_data, base_url, headers))