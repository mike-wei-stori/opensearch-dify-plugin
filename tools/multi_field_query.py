from collections.abc import Generator
from typing import Any
import json

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from utils import create_opensearch_client
from agg_utils import add_aggregation_to_body, extract_aggregation_result, format_aggregation_text, add_time_filter_to_query


class MultiFieldQueryTool(Tool):
    """
    OpenSearch多字段灵活查询工具
    
    支持在多个字段上同时查询，每个字段可以独立选择精确匹配或模糊匹配
    """

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        """
        执行多字段灵活查询
        
        Args:
            tool_parameters: 工具参数，包含：
                - index: 索引名称
                - fields: 字段配置（JSON格式）[{"field":"name", "value":"val", "type":"match/term"}]
                - from: 起始位置（可选，默认0）
                - size: 返回数量（可选，默认10）
                - agg_field: 聚合字段（可选）
                - agg_type: 聚合类型（可选）
                - time_field: 时间字段（可选）
                - time_start: 开始时间（可选）
                - time_end: 结束时间（可选）
        
        Yields:
            ToolInvokeMessage: 查询结果消息
        """
        client = create_opensearch_client(self.runtime.credentials)

        index = tool_parameters.get('index')
        fields_str = tool_parameters.get('fields')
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
            
        if not fields_str:
            yield self.create_text_message('错误：字段配置不能为空')
            yield self.create_variable_message('total', 0)
            yield self.create_variable_message('message', '字段配置不能为空')
            yield self.create_variable_message('result', [])
            return

        try:
            # 解析字段配置
            fields_config = json.loads(fields_str)
            
            if not isinstance(fields_config, list) or not fields_config:
                yield self.create_text_message('错误：字段配置格式错误，应为数组')
                yield self.create_variable_message('total', 0)
                yield self.create_variable_message('message', '字段配置格式错误')
                yield self.create_variable_message('result', [])
                return
            
            # 构建查询条件列表
            must_clauses = []
            
            for field_config in fields_config:
                if not isinstance(field_config, dict):
                    continue
                    
                field = field_config.get('field', '').strip()
                value = field_config.get('value')
                match_type = field_config.get('type', 'match').lower()
                
                if not field or value is None or value == '':
                    continue
                
                # 根据类型构建不同的查询子句
                if match_type == 'term':
                    # 精确匹配
                    must_clauses.append({
                        "term": {field: value}
                    })
                elif match_type == 'match':
                    # 模糊匹配使用 wildcard
                    val_str = str(value)
                    # 若未显式使用通配符，则默认做包含匹配：*value*
                    if '*' not in val_str and '?' not in val_str:
                        val_str = f"*{val_str}*"
                    must_clauses.append({
                        "wildcard": {field: val_str}
                    })
                else:
                    # 未知类型，默认按 wildcard 模糊匹配
                    val_str = str(value)
                    if '*' not in val_str and '?' not in val_str:
                        val_str = f"*{val_str}*"
                    must_clauses.append({
                        "wildcard": {field: val_str}
                    })
            
            if not must_clauses:
                yield self.create_text_message('错误：没有有效的查询条件')
                yield self.create_variable_message('total', 0)
                yield self.create_variable_message('message', '没有有效的查询条件')
                yield self.create_variable_message('result', [])
                return
            
            # 构建bool查询
            body = {
                "query": {
                    "bool": {
                        "must": must_clauses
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

