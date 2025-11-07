from typing import Any

from opensearchpy import OpenSearch


def create_opensearch_client(credentials: dict[str, Any]) -> OpenSearch:
    """
    创建OpenSearch客户端（无身份验证）
    
    Args:
        credentials: 包含endpoint的凭证字典
    
    Returns:
        OpenSearch客户端实例
    """
    endpoint = credentials.get("endpoint", "").strip()
    
    # 判断是否使用SSL
    use_ssl = endpoint.startswith("https://")
    
    client = OpenSearch(
        hosts=[endpoint],
        http_compress=True,  # 启用gzip压缩
        use_ssl=use_ssl,
        verify_certs=False,
        ssl_assert_hostname=False,
        ssl_show_warn=False,
    )
    return client