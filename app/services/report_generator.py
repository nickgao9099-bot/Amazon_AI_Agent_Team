"""
报告生成服务模块
生成 Excel 和 Markdown 格式的报告
"""

import os
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd

from app.utils.helpers import get_project_root, ensure_dir_exists, get_date_str


class ReportGenerator:
    """报告生成服务"""
    
    def __init__(self, output_dir: str = None):
        """
        初始化报告生成器
        
        Args:
            output_dir: 输出目录路径
        """
        if output_dir is None:
            project_root = get_project_root()
            self.output_dir = os.path.join(project_root, 'outputs')
        else:
            self.output_dir = output_dir
        
        # 确保输出目录存在
        ensure_dir_exists(self.output_dir)
        ensure_dir_exists(os.path.join(self.output_dir, 'daily_reports'))
        ensure_dir_exists(os.path.join(self.output_dir, 'ads_reports'))
        ensure_dir_exists(os.path.join(self.output_dir, 'exported_excels'))
    
    def generate_ads_report(
        self,
        data: pd.DataFrame,
        recommendations: List[Dict[str, Any]],
        summary: Dict[str, Any] = None
    ) -> Tuple[str, str]:
        """
        生成广告分析 Excel 报告
        
        Args:
            data: 原始数据（包含计算后的指标）
            recommendations: 广告建议列表
            summary: 汇总数据
        
        Returns:
            (文件路径, 文件名)
        """
        date_str = get_date_str()
        file_name = f"ads_report_{date_str}.xlsx"
        file_path = os.path.join(self.output_dir, 'ads_reports', file_name)
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # Sheet 1: 汇总
            if summary:
                summary_df = pd.DataFrame([
                    {'指标': '总 Campaign 数', '数值': summary.get('total_campaigns', 0)},
                    {'指标': '总曝光', '数值': f"{summary.get('total_impressions', 0):,}"},
                    {'指标': '总点击', '数值': f"{summary.get('total_clicks', 0):,}"},
                    {'指标': '总花费', '数值': f"${summary.get('total_spend', 0):,.2f}"},
                    {'指标': '总销售额', '数值': f"${summary.get('total_sales', 0):,.2f}"},
                    {'指标': '总订单', '数值': f"{summary.get('total_orders', 0):,}"},
                    {'指标': '整体 CTR', '数值': f"{summary.get('overall_ctr', 0):.2f}%"},
                    {'指标': '整体 CVR', '数值': f"{summary.get('overall_cvr', 0):.2f}%"},
                    {'指标': '整体 ACoS', '数值': f"{summary.get('overall_acos', 0):.2f}%"},
                    {'指标': '整体 ROAS', '数值': f"{summary.get('overall_roas', 0):.2f}x"},
                ])
                summary_df.to_excel(writer, sheet_name='汇总', index=False)
            
            # Sheet 2: 原始数据（筛选关键列）
            if not data.empty:
                display_cols = ['campaign', 'keyword', 'impressions', 'clicks', 'spend', 
                              'sales', 'orders', 'ctr', 'cvr', 'acos', 'roas']
                available_cols = [c for c in display_cols if c in data.columns]
                data[available_cols].to_excel(writer, sheet_name='原始数据', index=False)
            
            # Sheet 3: 动作建议
            if recommendations:
                rec_df = pd.DataFrame(recommendations)
                # 重命名列为中文
                rec_df = rec_df.rename(columns={
                    'priority': '优先级',
                    'object_type': '对象类型',
                    'object_name': '对象名称',
                    'issue': '发现的问题',
                    'action': '建议动作',
                    'adjustment': '建议幅度',
                    'reasoning': '判断依据',
                    'risk_level': '风险等级',
                    'needs_confirmation': '需确认'
                })
                rec_df.to_excel(writer, sheet_name='动作建议', index=False)
        
        return file_path, file_name
    
    def generate_profit_report(
        self,
        sku_data: List[Dict[str, Any]]
    ) -> Tuple[str, str]:
        """
        生成利润风险 Excel 报告
        
        Args:
            sku_data: SKU 利润风险数据列表
        
        Returns:
            (文件路径, 文件名)
        """
        date_str = get_date_str()
        file_name = f"profit_report_{date_str}.xlsx"
        file_path = os.path.join(self.output_dir, 'ads_reports', file_name)
        
        df = pd.DataFrame(sku_data)
        
        # 重命名列
        df = df.rename(columns={
            'sku': 'SKU',
            'selling_price': '售价',
            'margin_rate': '毛利率',
            'affordable_acos': '可承受ACoS',
            'current_acos': '当前ACoS',
            'risk_level': '风险等级',
            'risk_status': '风险状态',
            'issues': '问题描述',
            'recommendations': '建议'
        })
        
        # 处理列表类型的列
        if 'issues' in df.columns:
            df['问题描述'] = df['问题描述'].apply(lambda x: '; '.join(x) if isinstance(x, list) else str(x))
        if 'recommendations' in df.columns:
            df['建议'] = df['建议'].apply(lambda x: '; '.join(x) if isinstance(x, list) else str(x))
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='SKU利润分析', index=False)
            
            # Sheet 2: 风险汇总
            risk_summary = df.groupby('风险状态').size().reset_index(name='数量')
            risk_summary.to_excel(writer, sheet_name='风险汇总', index=False)
        
        return file_path, file_name
    
    def generate_approval_report(
        self,
        approvals: List[Dict[str, Any]]
    ) -> Tuple[str, str]:
        """
        生成待审批事项 Excel 报告
        
        Args:
            approvals: 审批列表
        
        Returns:
            (文件路径, 文件名)
        """
        date_str = get_date_str()
        file_name = f"approval_report_{date_str}.xlsx"
        file_path = os.path.join(self.output_dir, 'ads_reports', file_name)
        
        df = pd.DataFrame(approvals)
        
        # 重命名列
        df = df.rename(columns={
            'source_agent': '来源Agent',
            'priority': '优先级',
            'action': '建议动作',
            'target_object': '对象',
            'reasoning': '判断依据',
            'risk_level': '风险等级',
            'status': '状态',
            'created_at': '创建时间'
        })
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='待审批事项', index=False)
        
        return file_path, file_name
    
    def generate_daily_briefing(
        self,
        content: str
    ) -> Tuple[str, str]:
        """
        生成每日简报 Markdown 报告
        
        Args:
            content: 简报内容
        
        Returns:
            (文件路径, 文件名)
        """
        date_str = get_date_str()
        file_name = f"daily_report_{date_str}.md"
        file_path = os.path.join(self.output_dir, 'daily_reports', file_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return file_path, file_name
    
    def export_combined_report(
        self,
        ads_data: pd.DataFrame,
        ads_recommendations: List[Dict[str, Any]],
        sku_data: List[Dict[str, Any]],
        approvals: List[Dict[str, Any]],
        summary: Dict[str, Any] = None
    ) -> Tuple[str, str]:
        """
        导出综合分析报告（包含所有内容）
        
        Args:
            ads_data: 广告数据
            ads_recommendations: 广告建议
            sku_data: SKU 利润数据
            approvals: 待审批事项
            summary: 汇总数据
        
        Returns:
            (文件路径, 文件名)
        """
        date_str = get_date_str()
        file_name = f"combined_report_{date_str}.xlsx"
        file_path = os.path.join(self.output_dir, 'exported_excels', file_name)
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # Sheet 1: 汇总
            if summary:
                summary_rows = [
                    ['Amazon AI Agent 运营分析报告'],
                    [f'生成日期: {datetime.now().strftime("%Y-%m-%d %H:%M")}'],
                    [''],
                    ['广告概况'],
                    ['指标', '数值'],
                    ['总 Campaign 数', summary.get('total_campaigns', 0)],
                    ['总花费', f"${summary.get('total_spend', 0):,.2f}"],
                    ['总销售额', f"${summary.get('total_sales', 0):,.2f}"],
                    ['整体 ACoS', f"{summary.get('overall_acos', 0):.2f}%"],
                    ['整体 ROAS', f"{summary.get('overall_roas', 0):.2f}x"],
                    [''],
                    ['利润概况'],
                    ['指标', '数值'],
                    ['分析 SKU 数', len(sku_data) if sku_data else 0],
                    ['高风险 SKU', sum(1 for s in sku_data if s.get('risk_level') == '高') if sku_data else 0],
                ]
                pd.DataFrame(summary_rows).to_excel(writer, sheet_name='报告汇总', index=False, header=False)
            
            # Sheet 2: 广告建议
            if ads_recommendations:
                rec_df = pd.DataFrame(ads_recommendations)
                rec_df = rec_df.rename(columns={
                    'priority': '优先级',
                    'object_name': '对象',
                    'issue': '问题',
                    'action': '建议动作',
                    'adjustment': '调整幅度',
                    'risk_level': '风险'
                })
                rec_df.to_excel(writer, sheet_name='广告建议', index=False)
            
            # Sheet 3: SKU 利润
            if sku_data:
                sku_df = pd.DataFrame(sku_data)
                sku_df = sku_df.rename(columns={
                    'sku': 'SKU',
                    'selling_price': '售价',
                    'margin_rate': '毛利率',
                    'current_acos': '当前ACoS',
                    'affordable_acos': '可承受ACoS',
                    'risk_status': '状态'
                })
                sku_df.to_excel(writer, sheet_name='SKU利润', index=False)
            
            # Sheet 4: 待审批
            if approvals:
                appr_df = pd.DataFrame(approvals)
                appr_df = appr_df.rename(columns={
                    'source_agent': '来源',
                    'action': '建议动作',
                    'target_object': '对象',
                    'priority': '优先级',
                    'status': '状态'
                })
                appr_df.to_excel(writer, sheet_name='待审批', index=False)
        
        return file_path, file_name
    
    def list_reports(self, report_type: str = None) -> List[Dict[str, Any]]:
        """
        列出已生成的报告
        
        Args:
            report_type: 报告类型（daily_reports, ads_reports, exported_excels）
        
        Returns:
            报告列表
        """
        reports = []
        
        if report_type:
            dirs = [os.path.join(self.output_dir, report_type)]
        else:
            dirs = [
                os.path.join(self.output_dir, 'daily_reports'),
                os.path.join(self.output_dir, 'ads_reports'),
                os.path.join(self.output_dir, 'exported_excels')
            ]
        
        for dir_path in dirs:
            if os.path.exists(dir_path):
                for file_name in os.listdir(dir_path):
                    file_path = os.path.join(dir_path, file_name)
                    if os.path.isfile(file_path):
                        stat = os.stat(file_path)
                        reports.append({
                            'name': file_name,
                            'path': file_path,
                            'type': os.path.basename(dir_path),
                            'size': stat.st_size,
                            'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
                        })
        
        return sorted(reports, key=lambda x: x['modified'], reverse=True)


# 全局实例
_report_generator_instance: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """获取报告生成器实例"""
    global _report_generator_instance
    if _report_generator_instance is None:
        _report_generator_instance = ReportGenerator()
    return _report_generator_instance
