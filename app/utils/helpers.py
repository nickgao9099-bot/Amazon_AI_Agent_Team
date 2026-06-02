"""
辅助工具函数模块
提供通用的辅助函数
"""

import os
import re
import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
import pandas as pd


def get_project_root() -> str:
    """获取项目根目录"""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ensure_dir_exists(path: str) -> None:
    """确保目录存在，不存在则创建"""
    os.makedirs(path, exist_ok=True)


def get_timestamp(format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """获取当前时间戳字符串"""
    return datetime.now().strftime(format_str)


def get_date_str(format_str: str = "%Y%m%d") -> str:
    """获取当前日期字符串"""
    return datetime.now().strftime(format_str)


def get_time_str(format_str: str = "%H:%M") -> str:
    """获取当前时间字符串（不含日期）"""
    return datetime.now().strftime(format_str)


def format_currency(amount: float, currency: str = "$") -> str:
    """格式化货币显示"""
    if amount >= 0:
        return f"{currency}{amount:.2f}"
    else:
        return f"-{currency}{abs(amount):.2f}"


def format_percentage(value: float, decimals: int = 1) -> str:
    """格式化百分比显示"""
    return f"{value:.{decimals}f}%"


def format_number(value: float, decimals: int = 2) -> str:
    """格式化数字显示"""
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.{decimals}f}M"
    elif abs(value) >= 1_000:
        return f"{value / 1_000:.{decimals}f}K"
    else:
        return f"{value:.{decimals}f}"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """安全除法，避免除零错误"""
    if denominator == 0 or pd.isna(denominator):
        return default
    if pd.isna(numerator):
        return default
    return numerator / denominator


def safe_percent(value: float, total: float, default: float = 0.0) -> float:
    """安全计算百分比"""
    return safe_divide(value, total, default) * 100


def calculate_acos(spend: float, sales: float, target: float = None) -> Dict[str, Any]:
    """
    计算 ACoS 相关指标
    
    Args:
        spend: 广告花费
        sales: 销售额
        target: 目标 ACoS
    
    Returns:
        包含 ACoS 和判断结果的字典
    """
    acos = safe_divide(spend, sales, 0) * 100
    
    result = {
        'acos': acos,
        'spend': spend,
        'sales': sales,
        'is_excessive': False,
        'is_acceptable': False,
        'level': 'normal'
    }
    
    if target is not None:
        result['target'] = target
        result['ratio'] = safe_divide(acos, target, 0)
        
        if acos > target * 1.5:
            result['is_excessive'] = True
            result['level'] = 'high'
        elif acos > target:
            result['level'] = 'medium'
        else:
            result['is_acceptable'] = True
            result['level'] = 'low'
    
    return result


def calculate_ctr(clicks: int, impressions: int) -> float:
    """计算 CTR (点击率)"""
    return safe_percent(clicks, impressions)


def calculate_cvr(orders: int, clicks: int) -> float:
    """计算 CVR (转化率)"""
    return safe_percent(orders, clicks)


def calculate_cpc(spend: float, clicks: int) -> float:
    """计算 CPC (单次点击成本)"""
    if clicks == 0:
        return 0.0
    return safe_divide(spend, clicks)


def calculate_roas(spend: float, sales: float) -> float:
    """计算 ROAS (广告支出回报率)"""
    if spend == 0:
        return 0.0
    return safe_divide(sales, spend)


def calculate_profit_margin(
    selling_price: float,
    product_cost: float,
    fba_fee: float = 0,
    referral_fee: float = 0,
    shipping_cost: float = 0,
    other_cost: float = 0
) -> Dict[str, float]:
    """
    计算毛利相关指标
    
    Returns:
        包含毛利、毛利率等指标的字典
    """
    total_cost = product_cost + fba_fee + referral_fee + shipping_cost + other_cost
    profit = selling_price - total_cost
    margin_rate = safe_percent(profit, selling_price)
    
    return {
        'selling_price': selling_price,
        'total_cost': total_cost,
        'profit': profit,
        'margin_rate': margin_rate
    }


def generate_id(prefix: str = "") -> str:
    """生成唯一 ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    hash_str = hashlib.md5(str(datetime.now().microsecond).encode()).hexdigest()[:4]
    return f"{prefix}{timestamp}_{hash_str}"


def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """截断过长文本"""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def clean_string(text: str) -> str:
    """清理字符串"""
    if not isinstance(text, str):
        text = str(text)
    # 去除首尾空白
    text = text.strip()
    # 去除多余空格
    text = re.sub(r'\s+', ' ', text)
    return text


def convert_to_numeric(value: Any, default: float = 0.0) -> float:
    """转换为数值类型"""
    if pd.isna(value):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        # 去除货币符号和逗号
        value = re.sub(r'[$¥€£,\s%]', '', value)
        try:
            return float(value)
        except ValueError:
            return default
    return default


def detect_field_mapping(df_columns: List[str], field_options: List[str]) -> Optional[str]:
    """
    检测字段映射
    
    Args:
        df_columns: DataFrame 列名列表
        field_options: 可能的字段名列表
    
    Returns:
        匹配的字段名或 None
    """
    def normalize_name(value: str) -> str:
        return re.sub(r'[^\w\u4e00-\u9fff]+', '', clean_string(value).lower())

    # 第一轮：精确/规范化匹配
    for col in df_columns:
        col_clean = clean_string(col).lower()
        for option in field_options:
            option_clean = option.lower()
            if col_clean == option_clean or normalize_name(col) == normalize_name(option):
                return col
    
    # 第二轮：中文/长字段兜底匹配。英文短词不用子串，避免 cost of sales 被识别为 sales/spend。
    for col in df_columns:
        col_clean = clean_string(col).lower()
        for option in field_options:
            option_clean = option.lower()
            has_cjk = bool(re.search(r'[\u4e00-\u9fff]', option))
            if has_cjk and len(option_clean) >= 2 and option_clean in col_clean:
                return col
            if len(option_clean) >= 6 and re.search(rf'\b{re.escape(option_clean)}\b', col_clean):
                return col
    
    return None


def build_field_mapping(df_columns: List[str]) -> Dict[str, Optional[str]]:
    """
    构建完整的字段映射
    
    Returns:
        字段映射字典，key 为标准字段名，value 为实际列名
    """
    from .constants import AmazonFieldMapping
    
    mapping = {}
    
    # 核心指标字段
    mapping['impressions'] = detect_field_mapping(df_columns, AmazonFieldMapping.IMPRESSIONS)
    mapping['clicks'] = detect_field_mapping(df_columns, AmazonFieldMapping.CLICKS)
    mapping['spend'] = detect_field_mapping(df_columns, AmazonFieldMapping.SPEND)
    mapping['sales'] = detect_field_mapping(df_columns, AmazonFieldMapping.SALES)
    mapping['orders'] = detect_field_mapping(df_columns, AmazonFieldMapping.ORDERS)
    
    # 对象标识字段
    mapping['campaign'] = detect_field_mapping(df_columns, AmazonFieldMapping.CAMPAIGN)
    mapping['ad_group'] = detect_field_mapping(df_columns, AmazonFieldMapping.AD_GROUP)
    mapping['keyword'] = detect_field_mapping(df_columns, AmazonFieldMapping.KEYWORD)
    mapping['match_type'] = detect_field_mapping(df_columns, AmazonFieldMapping.MATCH_TYPE)
    mapping['placement'] = detect_field_mapping(df_columns, AmazonFieldMapping.PLACEMENT)
    
    # SKU 成本表字段
    mapping['sku'] = detect_field_mapping(df_columns, AmazonFieldMapping.SKU)
    mapping['asin'] = detect_field_mapping(df_columns, AmazonFieldMapping.ASIN)
    mapping['product_name'] = detect_field_mapping(df_columns, AmazonFieldMapping.PRODUCT_NAME)
    mapping['selling_price'] = detect_field_mapping(df_columns, AmazonFieldMapping.SELLING_PRICE)
    mapping['product_cost'] = detect_field_mapping(df_columns, AmazonFieldMapping.PRODUCT_COST)
    mapping['fba_fee'] = detect_field_mapping(df_columns, AmazonFieldMapping.FBA_FEE)
    mapping['referral_fee'] = detect_field_mapping(df_columns, AmazonFieldMapping.REFERRAL_FEE)
    mapping['shipping_cost'] = detect_field_mapping(df_columns, AmazonFieldMapping.SHIPPING_COST)
    mapping['other_cost'] = detect_field_mapping(df_columns, AmazonFieldMapping.OTHER_COST)
    mapping['target_acos'] = detect_field_mapping(df_columns, AmazonFieldMapping.TARGET_ACOS)
    mapping['min_margin'] = detect_field_mapping(df_columns, AmazonFieldMapping.MIN_MARGIN)
    
    return mapping


def is_sku_cost_table(df: pd.DataFrame) -> bool:
    """判断是否为 SKU 成本表"""
    mapping = build_field_mapping(df.columns.tolist())
    # SKU 成本表应该有 sku、selling_price、product_cost 等字段
    required_fields = ['sku', 'selling_price', 'product_cost']
    matched_count = sum(1 for f in required_fields if mapping.get(f) is not None)
    return matched_count >= 2


def is_ad_report(df: pd.DataFrame) -> bool:
    """判断是否为广告报表"""
    mapping = build_field_mapping(df.columns.tolist())
    # 广告报表应该有 spend、clicks、impressions 等字段
    required_fields = ['spend', 'clicks', 'impressions']
    matched_count = sum(1 for f in required_fields if mapping.get(f) is not None)
    return matched_count >= 2


def get_missing_fields(mapping: Dict[str, Optional[str]]) -> List[str]:
    """获取缺失的必填字段"""
    return [k for k, v in mapping.items() if v is None]


def validate_dataframe(df: pd.DataFrame, required_fields: List[str]) -> Dict[str, Any]:
    """
    验证 DataFrame 是否包含必要字段
    
    Returns:
        验证结果字典
    """
    mapping = build_field_mapping(df.columns.tolist())
    missing = get_missing_fields({k: mapping.get(k) for k in required_fields})
    
    return {
        'valid': len(missing) == 0,
        'missing_fields': missing,
        'mapping': mapping,
        'row_count': len(df)
    }


def excel_to_csv(input_path: str, output_path: str = None, sheet_name: int = 0) -> str:
    """将 Excel 文件转换为 CSV"""
    if output_path is None:
        output_path = input_path.replace('.xlsx', '.csv').replace('.xls', '.csv')
    
    df = pd.read_excel(input_path, sheet_name=sheet_name)
    df.to_csv(output_path, index=False, encoding='utf-8-sig')
    return output_path


def get_file_info(file_path: str) -> Dict[str, Any]:
    """获取文件信息"""
    stat = os.stat(file_path)
    return {
        'name': os.path.basename(file_path),
        'path': file_path,
        'size': stat.st_size,
        'size_mb': stat.st_size / (1024 * 1024),
        'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        'extension': os.path.splitext(file_path)[1].lower()
    }
