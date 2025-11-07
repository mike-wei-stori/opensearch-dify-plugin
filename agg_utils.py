"""
聚合统计和时间过滤辅助函数
"""
from typing import Any, Dict, Optional


def add_aggregation_to_body(body: Dict[str, Any], agg_field: str, agg_type: str) -> None:
    """
    向查询体中添加聚合
    
    Args:
        body: 查询体字典
        agg_field: 聚合字段
        agg_type: 聚合类型（max/min/avg/sum/stats）
    """
    if agg_field and agg_type:
        agg_type_lower = agg_type.lower()
        if agg_type_lower in ['max', 'min', 'avg', 'sum', 'stats']:
            body['aggs'] = {
                'agg_result': {
                    agg_type_lower: {
                        'field': agg_field
                    }
                }
            }


def extract_aggregation_result(resp: Dict[str, Any], agg_type: str) -> Dict[str, Any]:
    """
    从响应中提取聚合结果
    
    Args:
        resp: OpenSearch响应
        agg_type: 聚合类型
        
    Returns:
        聚合结果字典
    """
    agg_result = {}
    if 'aggregations' in resp:
        agg_data = resp['aggregations'].get('agg_result', {})
        if agg_type and agg_type.lower() == 'stats':
            # stats返回多个统计值
            agg_result = {
                'count': agg_data.get('count', 0),
                'min': agg_data.get('min'),
                'max': agg_data.get('max'),
                'avg': agg_data.get('avg'),
                'sum': agg_data.get('sum')
            }
        else:
            # 单个统计值
            agg_result = {agg_type.lower(): agg_data.get('value')}
    return agg_result


def format_aggregation_text(agg_result: Dict[str, Any]) -> str:
    """
    格式化聚合结果文本
    
    Args:
        agg_result: 聚合结果字典
        
    Returns:
        格式化后的文本
    """
    import json
    if agg_result:
        return f"\n\n聚合统计结果：\n{json.dumps(agg_result, ensure_ascii=False, indent=2)}"
    return ""


def add_time_filter_to_query(body: Dict[str, Any], time_field: str, time_start: str, time_end: str) -> None:
    """
    向查询体中添加时间范围过滤
    
    Args:
        body: 查询体字典
        time_field: 时间字段名
        time_start: 开始时间
        time_end: 结束时间
    """
    if not time_field or (not time_start and not time_end):
        return
    
    # 构建时间范围条件
    range_condition = {}
    if time_start:
        range_condition["gte"] = time_start
    if time_end:
        range_condition["lte"] = time_end
    
    time_filter = {
        "range": {
            time_field: range_condition
        }
    }
    
    # 如果查询体中已有query，需要包装为bool查询
    if "query" in body:
        original_query = body["query"]
        
        # 如果已经是bool查询，添加到filter中
        if isinstance(original_query, dict) and "bool" in original_query:
            if "filter" not in original_query["bool"]:
                original_query["bool"]["filter"] = []
            elif not isinstance(original_query["bool"]["filter"], list):
                original_query["bool"]["filter"] = [original_query["bool"]["filter"]]
            original_query["bool"]["filter"].append(time_filter)
        else:
            # 否则包装为bool查询
            body["query"] = {
                "bool": {
                    "must": original_query,
                    "filter": [time_filter]
                }
            }
    else:
        # 如果没有query，直接添加
        body["query"] = time_filter

