from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client
from agg_utils import add_aggregation_to_body, extract_aggregation_result, format_aggregation_text, add_time_filter_to_query


class MatchQueryTool(Tool):
    """
    OpenSearch简单匹配查询工具
    
    使用match查询在指定字段中搜索文本，无需编写复杂的DSL语法
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        执行简单的match查询
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - field: 要搜索的字段名
                - text: 搜索文本
                - from: 起始位置（可选，默认0）
                - size: 返回数量（可选，默认10）
        
        Yields:
            ToolInvokeMessage: 查询结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        field = tool_parameters.get('field')
        text = tool_parameters.get('text')
        from_ = tool_parameters.get('from', 0)
        size = tool_parameters.get('size', 10)
        agg_field = tool_parameters.get('agg_field', '')
        agg_type = tool_parameters.get('agg_type', '')
        time_field = tool_parameters.get('time_field', '')
        time_start = tool_parameters.get('time_start', '')
        time_end = tool_parameters.get('time_end', '')
        params_str = tool_parameters.get('params', '')
        
        # 验证参数
        if not index:
            yield self.create_text_message('错误：索引名称不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', '索引名称不能为空')
            yield self.create_variable_message('result', [])
            return
            
        if not field:
            yield self.create_text_message('错误：字段名不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', '字段名不能为空')
            yield self.create_variable_message('result', [])
            return
            
        if not text:
            yield self.create_text_message('错误：搜索文本不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', '搜索文本不能为空')
            yield self.create_variable_message('result', [])
            return

        try:
            # 构建 wildcard 模糊查询
            val_str = str(text)
            if '*' not in val_str and '?' not in val_str:
                val_str = f"*{val_str}*"
            body = {
                "query": {
                    "wildcard": {
                        field: val_str
                    }
                }
            }
            
            # 添加时间范围过滤
            add_time_filter_to_query(body, time_field, time_start, time_end)
            
            # 添加聚合
            add_aggregation_to_body(body, agg_field, agg_type)
            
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
            
            # 处理聚合结果
            agg_result = extract_aggregation_result(resp, agg_type)
            
            # 返回结果
            result_text = json.dumps(result, ensure_ascii=False, indent=2)
            result_text += format_aggregation_text(agg_result)
            
            yield self.create_text_message(result_text)
            yield self.create_variable_message('total', total)
            yield self.create_variable_message('message', 'ok')
            yield self.create_variable_message('result', result)
            yield self.create_variable_message('aggregation', agg_result)
            
        except Exception as e:
            error_msg = f'查询失败: {repr(e)}'
            yield self.create_text_message(error_msg)
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', error_msg)
            yield self.create_variable_message('result', [])

