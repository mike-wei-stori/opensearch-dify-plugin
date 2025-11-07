from typing import Any
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from utils import create_opensearch_client


class OpensearchProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """
        验证OpenSearch连接凭证
        
        Args:
            credentials: 包含endpoint的凭证字典
            
        Raises:
            ToolProviderCredentialValidationError: 当无法连接到OpenSearch时
        """
        try:
            endpoint = credentials.get("endpoint", "").strip()
            if not endpoint:
                raise ValueError("端点地址不能为空")
            
            # 创建客户端并测试连接
            client = create_opensearch_client(credentials)
            info = client.info()
            
            # 验证返回的信息中包含必要字段
            if "version" not in info:
                raise ValueError("无效的OpenSearch响应")
                
        except Exception as e:
            raise ToolProviderCredentialValidationError(f"连接失败: {repr(e)}")
