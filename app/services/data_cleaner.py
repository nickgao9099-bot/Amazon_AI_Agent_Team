"""
数据清洗服务模块
处理数据的清洗、标准化和预处理
"""

from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np

from app.utils.helpers import build_field_mapping, convert_to_numeric, clean_string


class DataCleanerService:
    """数据清洗服务"""
    
    def __init__(self):
        """初始化数据清洗服务"""
        self.cleaning_stats = {
            'removed_rows': 0,
            'filled_nulls': 0,
            'converted_values': 0,
            'standardized_values': 0
        }
    
    def clean_dataframe(
        self,
        df: pd.DataFrame,
        mapping: Dict[str, Optional[str]] = None,
        is_sku_cost: bool = False
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        清洗 DataFrame
        
        Args:
            df: 原始 DataFrame
            mapping: 字段映射
            is_sku_cost: 是否为 SKU 成本表
        
        Returns:
            (清洗后的 DataFrame, 统计信息)
        """
        if mapping is None:
            mapping = build_field_mapping(df.columns.tolist())
        
        # 创建副本
        df_clean = df.copy()
        
        stats = {
            'original_rows': len(df_clean),
            'removed_empty_rows': 0,
            'filled_nulls': {},
            'converted_numeric': [],
            'issues_found': []
        }
        
        # 1. 重命名列为标准名称（先到先得，避免多个字段映射到同一列时冲突）
        rename_map = {}
        for k, v in mapping.items():
            if v is not None and v not in rename_map:
                rename_map[v] = k
        if rename_map:
            df_clean = df_clean.rename(columns=rename_map)
            stats['renamed_columns'] = len(rename_map)
        
        # 2. 去除空行
        original_rows = len(df_clean)
        df_clean = df_clean.dropna(how='all')
        dropna_subset = [c for c in ['spend', 'clicks', 'impressions', 'sku', 'selling_price'] if c in df_clean.columns]
        if dropna_subset:
            df_clean = df_clean.dropna(subset=dropna_subset, how='all')
        stats['removed_empty_rows'] = original_rows - len(df_clean)
        
        # 3. 数值字段标准化
        numeric_fields = ['impressions', 'clicks', 'spend', 'sales', 'orders']
        
        if is_sku_cost:
            numeric_fields.extend([
                'selling_price', 'product_cost', 'fba_fee', 'referral_fee',
                'shipping_cost', 'other_cost', 'target_acos', 'min_margin'
            ])
        
        for field in numeric_fields:
            if field in df_clean.columns:
                result = self._convert_to_numeric_safe(df_clean[field])
                df_clean[field] = result['values']
                stats['converted_numeric'].append({
                    'field': field,
                    'converted': result['converted'],
                    'failed': result['failed']
                })
                
                # 填充空值
                null_count = df_clean[field].isnull().sum()
                if null_count > 0:
                    df_clean[field] = df_clean[field].fillna(0)
                    stats['filled_nulls'][field] = null_count
        
        # 4. 字符串字段标准化
        string_fields = ['campaign', 'ad_group', 'keyword', 'match_type', 'placement', 'sku', 'asin', 'product_name']
        for field in string_fields:
            if field in df_clean.columns:
                df_clean[field] = df_clean[field].apply(lambda x: clean_string(x) if pd.notna(x) else '')
                df_clean[field] = df_clean[field].replace('', np.nan)
        
        # 5. 处理负值（花费和销售不应为负）
        if 'spend' in df_clean.columns:
            negative_spend = (df_clean['spend'] < 0).sum()
            if negative_spend > 0:
                df_clean.loc[df_clean['spend'] < 0, 'spend'] = 0
                stats['issues_found'].append(f"发现 {negative_spend} 行负花费，已修正为0")
        
        # 6. 去重
        if 'keyword' in df_clean.columns and 'campaign' in df_clean.columns:
            original_rows = len(df_clean)
            df_clean = df_clean.drop_duplicates(subset=['campaign', 'keyword'], keep='first')
            stats['duplicates_removed'] = original_rows - len(df_clean)
        
        # 7. 移除明显异常的数据
        if 'impressions' in df_clean.columns:
            # 移除曝光为0但有点击的行（数据异常）
            abnormal = ((df_clean['impressions'] == 0) & (df_clean.get('clicks', 0) > 0)).sum()
            if abnormal > 0:
                df_clean = df_clean[~((df_clean['impressions'] == 0) & (df_clean.get('clicks', 0) > 0))]
                stats['issues_found'].append(f"移除 {abnormal} 行异常数据（无曝光但有点击）")
        
        stats['final_rows'] = len(df_clean)
        stats['total_cleaned'] = stats['original_rows'] - stats['final_rows']
        
        return df_clean, stats
    
    def _convert_to_numeric_safe(self, series: pd.Series) -> Dict[str, Any]:
        """安全转换数值类型"""
        original = series.copy()
        converted = 0
        failed = 0
        
        def convert_value(x):
            nonlocal converted, failed
            if pd.isna(x):
                return 0.0
            if isinstance(x, (int, float)):
                converted += 1
                return float(x)
            if isinstance(x, str):
                # 去除常见非数字字符
                cleaned = x.replace('$', '').replace(',', '').replace('%', '').replace('¥', '').strip()
                try:
                    value = float(cleaned)
                    # 检查是否原本有百分号
                    if '%' in x and abs(value) <= 100:
                        value = value  # 百分比已在数值中
                    converted += 1
                    return value
                except ValueError:
                    failed += 1
                    return np.nan
            return np.nan
        
        new_series = series.apply(convert_value)
        
        return {
            'values': new_series,
            'converted': converted,
            'failed': failed
        }
    
    def standardize_campaign_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化广告活动名称"""
        if 'campaign' in df.columns:
            df['campaign'] = df['campaign'].apply(
                lambda x: clean_string(str(x)).strip() if pd.notna(x) else ''
            )
        return df
    
    def standardize_keywords(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化关键词"""
        if 'keyword' in df.columns:
            df['keyword'] = df['keyword'].apply(
                lambda x: clean_string(str(x)).lower().strip() if pd.notna(x) else ''
            )
        return df
    
    def add_computed_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        添加计算列
        
        添加 CTR、CPC、CVR、ACoS、ROAS 等指标
        """
        # 避免除零
        df['ctr'] = df.apply(
            lambda r: (r['clicks'] / r['impressions'] * 100) if r['impressions'] > 0 else 0,
            axis=1
        )
        
        df['cpc'] = df.apply(
            lambda r: (r['spend'] / r['clicks']) if r['clicks'] > 0 else 0,
            axis=1
        )
        
        df['cvr'] = df.apply(
            lambda r: (r['orders'] / r['clicks'] * 100) if r['clicks'] > 0 else 0,
            axis=1
        )
        
        df['acos'] = df.apply(
            lambda r: (r['spend'] / r['sales'] * 100) if r['sales'] > 0 else 0,
            axis=1
        )
        
        df['roas'] = df.apply(
            lambda r: (r['sales'] / r['spend']) if r['spend'] > 0 else 0,
            axis=1
        )
        
        return df
    
    def filter_by_spend_threshold(self, df: pd.DataFrame, threshold: float = 1.0) -> pd.DataFrame:
        """按花费阈值过滤"""
        if 'spend' in df.columns:
            return df[df['spend'] >= threshold]
        return df
    
    def filter_by_clicks_threshold(self, df: pd.DataFrame, threshold: int = 1) -> pd.DataFrame:
        """按点击阈值过滤"""
        if 'clicks' in df.columns:
            return df[df['clicks'] >= threshold]
        return df
    
    def get_cleaning_report(self) -> str:
        """获取清洗报告"""
        report = "数据清洗报告:\n"
        report += f"- 移除空行: {self.cleaning_stats['removed_rows']}\n"
        report += f"- 填充空值: {self.cleaning_stats['filled_nulls']}\n"
        report += f"- 转换数值: {self.cleaning_stats['converted_values']}\n"
        report += f"- 标准化值: {self.cleaning_stats['standardized_values']}\n"
        return report


def clean_ad_report(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """清洗广告报表的便捷函数"""
    cleaner = DataCleanerService()
    return cleaner.clean_dataframe(df, is_sku_cost=False)


def clean_sku_cost(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """清洗 SKU 成本表的便捷函数"""
    cleaner = DataCleanerService()
    return cleaner.clean_dataframe(df, is_sku_cost=True)
