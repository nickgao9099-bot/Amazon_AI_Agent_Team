"""
文件加载服务模块
处理 CSV/XLSX 文件的上传、读取和初步解析
"""

import os
import io
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import pandas as pd
import streamlit as st

from app.utils.constants import FileConfig, AmazonFieldMapping
from app.utils.helpers import (
    build_field_mapping, is_sku_cost_table, is_ad_report,
    get_file_info, convert_to_numeric, clean_string
)


class FileLoaderService:
    """文件加载服务"""
    
    def __init__(self, data_dir: str = None):
        """初始化文件加载服务"""
        if data_dir is None:
            # 默认使用项目目录下的 data/raw
            self.data_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                'data', 'raw'
            )
        else:
            self.data_dir = data_dir
        
        # 确保目录存在
        os.makedirs(self.data_dir, exist_ok=True)
        
        # 当前加载的文件
        self.loaded_files: List[Dict[str, Any]] = []
        self.current_data: Dict[str, pd.DataFrame] = {}
    
    def load_file(self, uploaded_file) -> Tuple[bool, str, Optional[pd.DataFrame]]:
        """
        加载上传的文件
        
        Args:
            uploaded_file: Streamlit 上传的文件对象
        
        Returns:
            (是否成功, 消息, DataFrame)
        """
        try:
            # 检查文件扩展名
            ext = os.path.splitext(uploaded_file.name)[1].lower()
            if ext not in ['.' + e for e in FileConfig.ALLOWED_EXTENSIONS]:
                return False, f"不支持的文件格式: {ext}，仅支持 CSV/XLSX", None
            
            # 读取文件
            if ext == '.csv':
                # 尝试多种编码
                for encoding in FileConfig.FALLBACK_ENCODINGS:
                    try:
                        df = pd.read_csv(
                            uploaded_file,
                            encoding=encoding,
                            on_bad_lines='skip'
                        )
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    return False, "无法读取 CSV 文件，请检查编码格式", None
            else:
                # Excel 文件
                df = pd.read_excel(uploaded_file, on_bad_lines='skip')
            
            # 基本验证
            if df.empty:
                return False, "文件为空或没有有效数据", None
            
            # 去除完全空的列
            df = df.dropna(axis=1, how='all')
            
            # 去除完全空的行
            df = df.dropna(axis=0, how='all')
            
            # 保存文件信息
            file_info = get_file_info(uploaded_file.name)
            file_info['uploaded_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            file_info['rows'] = len(df)
            file_info['columns'] = len(df.columns)
            
            # 检测文件类型
            file_type = self._detect_file_type(df)
            file_info['type'] = file_type
            
            # 字段映射
            mapping = build_field_mapping(df.columns.tolist())
            file_info['mapping'] = mapping
            file_info['matched_fields'] = sum(1 for v in mapping.values() if v is not None)
            
            self.loaded_files.append(file_info)
            
            return True, f"成功加载 {uploaded_file.name}，共 {len(df)} 行数据", df
        
        except Exception as e:
            return False, f"加载文件失败: {str(e)}", None
    
    def load_file_from_path(self, file_path: str) -> Tuple[bool, str, Optional[pd.DataFrame]]:
        """
        从本地路径加载文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            (是否成功, 消息, DataFrame)
        """
        try:
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.csv':
                for encoding in FileConfig.FALLBACK_ENCODINGS:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding, on_bad_lines='skip')
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    return False, "无法读取 CSV 文件", None
            elif ext in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path, on_bad_lines='skip')
            else:
                return False, f"不支持的文件格式: {ext}", None
            
            if df.empty:
                return False, "文件为空", None
            
            df = df.dropna(axis=1, how='all')
            df = df.dropna(axis=0, how='all')
            
            file_info = get_file_info(file_path)
            file_info['uploaded_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            file_info['rows'] = len(df)
            file_info['columns'] = len(df.columns)
            file_info['type'] = self._detect_file_type(df)
            file_info['mapping'] = build_field_mapping(df.columns.tolist())
            
            self.loaded_files.append(file_info)
            
            return True, f"成功加载 {os.path.basename(file_path)}", df
        
        except Exception as e:
            return False, f"加载文件失败: {str(e)}", None
    
    def _detect_file_type(self, df: pd.DataFrame) -> str:
        """检测文件类型"""
        if is_sku_cost_table(df):
            return 'sku_cost'
        elif is_ad_report(df):
            return 'ad_report'
        else:
            # 尝试根据列名判断
            mapping = build_field_mapping(df.columns.tolist())
            ad_fields = ['spend', 'clicks', 'impressions', 'sales']
            sku_fields = ['sku', 'selling_price', 'product_cost']
            
            ad_score = sum(1 for f in ad_fields if mapping.get(f))
            sku_score = sum(1 for f in sku_fields if mapping.get(f))
            
            if ad_score > sku_score:
                return 'ad_report'
            elif sku_score > 0:
                return 'sku_cost'
            else:
                return 'unknown'
    
    def get_loaded_files(self) -> List[Dict[str, Any]]:
        """获取已加载文件列表"""
        return self.loaded_files
    
    def clear_files(self) -> None:
        """清除已加载的文件"""
        self.loaded_files = []
        self.current_data = {}
    
    def save_to_raw(self, df: pd.DataFrame, file_name: str) -> str:
        """保存文件到 raw 目录"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name = os.path.splitext(file_name)[0]
        ext = os.path.splitext(file_name)[1]
        
        save_name = f"{base_name}_{timestamp}{ext}"
        save_path = os.path.join(self.data_dir, save_name)
        
        if ext == '.csv':
            df.to_csv(save_path, index=False, encoding='utf-8-sig')
        else:
            df.to_excel(save_path, index=False)
        
        return save_path
    
    def preview_data(self, df: pd.DataFrame, max_rows: int = 10) -> pd.DataFrame:
        """预览数据"""
        return df.head(max_rows)
    
    def get_column_info(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """获取列信息"""
        info = []
        for col in df.columns:
            col_info = {
                'name': col,
                'dtype': str(df[col].dtype),
                'null_count': int(df[col].isnull().sum()),
                'null_percent': float(df[col].isnull().sum() / len(df) * 100),
                'unique_count': int(df[col].nunique()),
                'sample': str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else ''
            }
            info.append(col_info)
        return info


# 全局实例（单例模式）
_file_loader_instance: Optional[FileLoaderService] = None


def get_file_loader() -> FileLoaderService:
    """获取文件加载服务实例"""
    global _file_loader_instance
    if _file_loader_instance is None:
        _file_loader_instance = FileLoaderService()
    return _file_loader_instance
