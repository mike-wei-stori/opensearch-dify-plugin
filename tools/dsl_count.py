from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client


class DslCountTool(Tool):
    """
    OpenSearch DSL计数工具
    
    支持直接使用OpenSearch DSL（Domain Specific Language）进行文档计数
    提供最大的查询灵活性，可以使用任何OpenSearch支持的查询条件进行计数
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        执行DSL计数查询
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - dsl: DSL查询体（JSON格式字符串，可选，默认为match_all）
        
        Yields:
            ToolInvokeMessage: 计数结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        dsl_str = tool_parameters.get('dsl', '')
        params_str = tool_parameters.get('params', '')
        
        # 验证参数
        if not index:
            yield self.create_text_message('错误：索引名称不能为空')
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', '索引名称不能为空')
            return

        try:
            # 解析DSL查询体
            if not dsl_str:
                # 如果没有提供DSL，使用match_all查询所有文档
                body = {
                    "query": {
                        "match_all": {}
                    }
                }
            elif isinstance(dsl_str, str):
                body = json.loads(dsl_str)
            elif isinstance(dsl_str, dict):
                body = dsl_str
            else:
                yield self.create_text_message('错误：DSL查询体格式错误，应为JSON字符串或对象')
                yield self.create_variable_message('count', 0)
                yield self.create_variable_message('message', 'DSL查询体格式错误')
                return
            
            # 验证body是字典类型
            if not isinstance(body, dict):
                yield self.create_text_message('错误：DSL查询体必须是JSON对象')
                yield self.create_variable_message('count', 0)
                yield self.create_variable_message('message', 'DSL查询体必须是JSON对象')
                return
            
            # 如果body中没有query，添加match_all查询
            if 'query' not in body:
                body['query'] = {"match_all": {}}
            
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
                body=body,
                params=params if params else None
            )
            
            # 获取计数
            count = resp.get('count', 0)
            
            # 返回结果
            message = f'索引 "{index}" 中符合条件的文档数量：{count}'
            
            yield self.create_text_message(message)
            yield self.create_variable_message('count', count)
            yield self.create_variable_message('message', 'ok')
            
        except json.JSONDecodeError as e:
            error_msg = f'JSON解析错误: {str(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', error_msg)
        except Exception as e:
            error_msg = f'统计失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('count', 0)
            yield self.create_variable_message('message', error_msg)

