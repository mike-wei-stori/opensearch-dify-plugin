from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client


class GetByIdTool(Tool):
    """
    OpenSearch按ID查询工具
    
    根据文档ID直接获取文档内容，是最快速的查询方式
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        根据ID获取文档
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - id: 文档ID
        
        Yields:
            ToolInvokeMessage: 查询结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        doc_id = tool_parameters.get('id')
        params_str = tool_parameters.get('params', '')
        
        # 验证参数
        if not index:
            yield self.create_text_message('错误：索引名称不能为空')
            yield self.create_variable_message('found', False)
            yield self.create_variable_message('message', '索引名称不能为空')
            yield self.create_variable_message('result', {})
            return
            
        if not doc_id:
            yield self.create_text_message('错误：文档ID不能为空')
            yield self.create_variable_message('found', False)
            yield self.create_variable_message('message', '文档ID不能为空')
            yield self.create_variable_message('result', {})
            return

        try:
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
            
            # 根据ID获取文档
            resp = client.get(
                index=index,
                id=doc_id,
                params=params if params else None
            )
            
            # 处理结果
            found = resp.get('found', False)
            if found:
                result = resp.get('_source', {})
                yield self.create_text_message(json.dumps(result, ensure_ascii=False, indent=2))
                yield self.create_variable_message('found', True)
                yield self.create_variable_message('message', 'ok')
                yield self.create_variable_message('result', result)
            else:
                yield self.create_text_message('未找到指定的文档')
                yield self.create_variable_message('found', False)
                yield self.create_variable_message('message', '文档不存在')
                yield self.create_variable_message('result', {})
            
        except Exception as e:
            error_msg = f'查询失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('found', False)
            yield self.create_variable_message('message', error_msg)
            yield self.create_variable_message('result', {})

