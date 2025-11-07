from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client


class ListIndicesTool(Tool):
    """
    OpenSearch索引列表工具
    
    列出所有可用的索引及其基本信息
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        列出所有索引
        
        Args:
            tool_parameters: 工具参数（无需参数）
        
        Yields:
            ToolInvokeMessage: 索引列表消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        try:
            # 获取所有索引信息
            indices_info = client.cat.indices(format='json', h='index,docs.count,store.size')
            
            # 过滤掉系统索引（以.开头的）
            user_indices = [
                idx for idx in indices_info 
                if not idx.get('index', '').startswith('.')
            ]
            
            # 构建结果
            if not user_indices:
                yield self.create_text_message('未找到任何索引')
                yield self.create_variable_message('count', 0)
                yield self.create_variable_message('message', '未找到任何索引')
                yield self.create_variable_message('indices', [])
                return
            
            # 格式化输出
            result_lines = ['可用索引列表：\n']
            for idx in user_indices:
                index_name = idx.get('index', 'unknown')
                doc_count = idx.get('docs.count', '0')
                size = idx.get('store.size', 'unknown')
                result_lines.append(f"- {index_name} (文档数: {doc_count}, 大小: {size})")
            
            result_text = '\n'.join(result_lines)
            
            # 提取索引名称列表
            index_names = [idx.get('index') for idx in user_indices]
            
            yield self.create_text_message(result_text)
            yield self.create_variable_message('count', len(user_indices))
            yield self.create_variable_message('message', 'ok')
            yield self.create_variable_message('indices', index_names)
            yield self.create_variable_message('details', user_indices)
            
        except Exception as e:
            error_msg = f'获取索引列表失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', error_msg)
            yield self.create_variable_message('indices', [])

