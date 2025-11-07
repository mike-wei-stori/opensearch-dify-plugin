from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client
from agg_utils import extract_aggregation_result, format_aggregation_text


class DslQueryTool(Tool):
    """
    OpenSearch DSL查询工具
    
    支持直接使用OpenSearch DSL（Domain Specific Language）进行查询
    提供最大的查询灵活性，可以执行任何OpenSearch支持的查询
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        执行DSL查询
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - dsl: DSL查询体（JSON格式字符串）
                - from: 起始位置（可选，默认0）
                - size: 返回数量（可选，默认10）
        
        Yields:
            ToolInvokeMessage: 查询结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        dsl_str = tool_parameters.get('dsl')
        from_ = tool_parameters.get('from', 0)
        size = tool_parameters.get('size', 10)
        params_str = tool_parameters.get('params', '')
        
        # 验证参数
        if not index:
            yield self.create_text_message('错误：索引名称不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', '索引名称不能为空')
            yield self.create_variable_message('result', [])
            return
            
        if not dsl_str:
            yield self.create_text_message('错误：DSL查询体不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', 'DSL查询体不能为空')
            yield self.create_variable_message('result', [])
            return

        try:
            # 解析DSL查询体
            if isinstance(dsl_str, str):
                body = json.loads(dsl_str)
            elif isinstance(dsl_str, dict):
                body = dsl_str
            else:
                yield self.create_text_message('错误：DSL查询体格式错误，应为JSON字符串或对象')
                yield self.create_variable_message('total', 0)
                yield self.create_variable_message('message', 'DSL查询体格式错误')
                yield self.create_variable_message('result', [])
                return
            
            # 验证body是字典类型
            if not isinstance(body, dict):
                yield self.create_text_message('错误：DSL查询体必须是JSON对象')
                yield self.create_variable_message('total', 0)
                yield self.create_variable_message('message', 'DSL查询体必须是JSON对象')
                yield self.create_variable_message('result', [])
                return
            
            # 如果body中没有size，使用传入的size参数
            # 注意：如果DSL中已经指定了size，则使用DSL中的值
            # 为了灵活性，我们不在body中覆盖size，而是通过search方法的参数传递
            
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
            
            # 执行查询
            resp = client.search(
                index=index,
                body=body,
                from_=from_,
                size=size,
                params=params if params else None
            )
            
            # 处理结果
            hits = resp.get('hits', {})
            total = hits.get('total', {}).get('value', 0)
            hit_list = hits.get('hits', [])
            result = [hit.get('_source', {}) for hit in hit_list]
            
            # 处理聚合结果（如果DSL中包含聚合）
            agg_result = {}
            if 'aggregations' in resp:
                # 提取所有聚合结果
                agg_result = resp.get('aggregations', {})
            
            # 返回结果
            result_text = json.dumps(result, ensure_ascii=False, indent=2)
            if agg_result:
                result_text += f"\n\n聚合结果：\n{json.dumps(agg_result, ensure_ascii=False, indent=2)}"
            
            yield self.create_text_message(result_text)
            yield self.create_variable_message('total', total)
            yield self.create_variable_message('message', 'ok')
            yield self.create_variable_message('result', result)
            yield self.create_variable_message('aggregation', agg_result)
            
        except json.JSONDecodeError as e:
            error_msg = f'JSON解析错误: {str(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', error_msg)
            yield self.create_variable_message('result', [])
        except Exception as e:
            error_msg = f'查询失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', error_msg)
            yield self.create_variable_message('result', [])

