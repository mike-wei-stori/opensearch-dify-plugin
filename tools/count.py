from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client


class CountTool(Tool):
    """
    OpenSearch文档计数工具
    
    统计索引中的文档数量，可以添加简单的过滤条件
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        统计文档数量
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - field: 过滤字段（可选）
                - value: 过滤值（可选）
        
        Yields:
            ToolInvokeMessage: 统计结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        field = tool_parameters.get('field', '')
        value = tool_parameters.get('value', '')
        params_str = tool_parameters.get('params', '')
        
        # 验证参数
        if not index:
            yield self.create_text_message('错误：索引名称不能为空')
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', '索引名称不能为空')
            return

        try:
            # 构建查询体
            body = {}
            
            # 如果提供了字段和值，添加过滤条件
            if field and value:
                body = {
                    "query": {
                        "term": {
                            field: value
                        }
                    }
                }
            
            # 解析params参数
            params = {}
            if params_str:
                try:
                    if isinstance(params_str, str):
                        params = json.loads(params_str)
                    elif isinstance(params_str, dict):
                        params = params_str
                except json.JSONDecodeError:
                    pass  # 如果解析失败，使用空字典
            
            # 执行count查询
            resp = client.count(
                index=index,
                body=body if body else None,
                params=params if params else None
            )
            
            # 获取计数
            count = resp.get('count', 0)
            
            # 返回结果
            if field and value:
                message = f'索引 "{index}" 中字段 "{field}" = "{value}" 的文档数量：{count}'
            else:
                message = f'索引 "{index}" 中的文档总数：{count}'
            
            yield self.create_text_message(message)
            yield self.create_variable_message('count', count)
            yield self.create_variable_message('message', 'ok')
            
        except Exception as e:
            error_msg = f'统计失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', error_msg)

