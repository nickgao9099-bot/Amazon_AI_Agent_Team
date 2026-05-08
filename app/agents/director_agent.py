"""
运营总参谋 Agent
汇总各 Agent 结果，生成老板简报
"""

from typing import Dict, List, Optional, Any
from datetime import datetime

from .base_agent import BaseAgent
from app.services.database import get_database
from app.services.llm_client import get_llm_client
from app.services.report_generator import get_report_generator
from app.utils.constants import AgentStatus, Priority


class DirectorAgent(BaseAgent):
    """运营总参谋 Agent"""
    
    def __init__(self):
        super().__init__(
            agent_id='director_agent',
            agent_name='运营总参谋',
            role='director'
        )
        
        # LLM 客户端（预留）
        self.llm = get_llm_client()
        
        # 报告生成器
        self.report_generator = get_report_generator()
        
        # 汇总数据
        self.ads_summary: Dict[str, Any] = {}
        self.profit_summary: Dict[str, Any] = {}
        self.recommendations: List[Dict[str, Any]] = []
        self.briefing_content: str = ""
    
    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'collect', 'name': '收集数据', 'description': '收集各 Agent 分析结果'},
            {'id': 'analyze', 'name': '冲突检测', 'description': '检测建议冲突'},
            {'id': 'prioritize', 'name': '优先级排序', 'description': '确定处理优先级'},
            {'id': 'generate', 'name': '生成简报', 'description': '生成老板简报'},
            {'id': 'export', 'name': '导出报告', 'description': '导出报告文件'}
        ]
    
    def run(
        self,
        ads_summary: Dict[str, Any] = None,
        profit_summary: Dict[str, Any] = None,
        ads_recommendations: List[Dict[str, Any]] = None,
        profit_results: List[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        运行总参谋流程
        
        Args:
            ads_summary: 广告分析汇总
            profit_summary: 利润分析汇总
            ads_recommendations: 广告建议列表
            profit_results: 利润分析结果
        
        Returns:
            简报结果
        """
        steps = self.get_steps()
        completed_steps = []
        findings = []
        
        try:
            # ========== 步骤 1: 收集数据 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='收集分析结果',
                progress=15,
                current_step='collect',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始收集数据',
                step='收集数据',
                status='running'
            )
            
            self.ads_summary = ads_summary or {}
            self.profit_summary = profit_summary or {}
            
            # 合并广告建议（添加来源标识）
            self.recommendations = []
            if ads_recommendations:
                for rec in ads_recommendations:
                    rec_copy = rec.copy()
                    rec_copy['source'] = '广告分析师'
                    self.recommendations.append(rec_copy)
            
            # 合并利润结果
            if profit_results:
                for result in profit_results:
                    if result.get('risk_level') in ['高', '中']:
                        rec = {
                            'source': '利润风控员',
                            'priority': 'P0' if result.get('risk_level') == '高' else 'P1',
                            'object_name': result.get('sku', ''),
                            'issue': '; '.join(result.get('issues', [])),
                            'action': '; '.join(result.get('recommendations', [])),
                            'adjustment': '',
                            'risk_level': result.get('risk_level', '中'),
                            'needs_confirmation': result.get('needs_confirmation', False)
                        }
                        self.recommendations.append(rec)
            
            completed_steps = self._mark_step_complete('collect', completed_steps)
            
            collect_desc = f"收集广告建议 {len(ads_recommendations or [])}, 利润结果 {len(profit_results or [])}"
            self.log_task(
                task='数据收集完成',
                step='收集数据',
                status='completed',
                description=collect_desc
            )
            findings.append(collect_desc)
            
            # ========== 步骤 2: 冲突检测 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='检测建议冲突',
                progress=40,
                current_step='analyze',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始冲突检测',
                step='冲突检测',
                status='running'
            )
            
            conflicts = self._detect_conflicts()
            
            completed_steps = self._mark_step_complete('analyze', completed_steps)
            
            conflict_desc = f"发现 {len(conflicts)} 个潜在冲突"
            self.log_task(
                task='冲突检测完成',
                step='冲突检测',
                status='completed',
                description=conflict_desc
            )
            findings.append(conflict_desc)
            
            # ========== 步骤 3: 优先级排序 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='排序处理优先级',
                progress=60,
                current_step='prioritize',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始优先级排序',
                step='优先级排序',
                status='running'
            )
            
            self._prioritize_recommendations()
            
            completed_steps = self._mark_step_complete('prioritize', completed_steps)
            
            self.log_task(
                task='优先级排序完成',
                step='优先级排序',
                status='completed',
                description='已完成优先级排序'
            )
            
            # ========== 步骤 4: 生成简报 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成老板简报',
                progress=80,
                current_step='generate',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始生成简报',
                step='生成简报',
                status='running'
            )
            
            self.briefing_content = self.llm.generate_briefing(
                ads_summary=self.ads_summary,
                profit_summary=self.profit_summary,
                recommendations=self.recommendations
            )
            
            completed_steps = self._mark_step_complete('generate', completed_steps)
            
            self.log_task(
                task='简报生成完成',
                step='生成简报',
                status='completed',
                description='简报已生成'
            )
            findings.append('老板简报已生成')
            
            # ========== 步骤 5: 导出报告 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='导出报告文件',
                progress=95,
                current_step='export',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始导出报告',
                step='导出报告',
                status='running'
            )
            
            # 保存简报
            file_path, file_name = self.report_generator.generate_daily_briefing(self.briefing_content)
            
            # 保存到数据库
            self.db.save_report(
                report_type='daily_briefing',
                report_date=datetime.now().strftime('%Y-%m-%d'),
                content=self.briefing_content,
                file_path=file_path
            )
            
            completed_steps = self._mark_step_complete('export', completed_steps)
            self._complete_successfully(findings=findings)
            
            return {
                'success': True,
                'briefing': self.briefing_content,
                'file_path': file_path,
                'file_name': file_name,
                'recommendations': self.recommendations,
                'conflicts': conflicts,
                'findings': findings
            }
        
        except Exception as e:
            return self._handle_error(e, "总参谋流程")
    
    def _detect_conflicts(self) -> List[Dict[str, Any]]:
        """
        检测建议冲突
        
        检测逻辑：
        1. 广告 Agent 建议加预算 vs 利润 Agent 判断亏损
        2. 广告 Agent 建议降竞价 vs SKU 正在冲排名
        3. 其他潜在冲突
        
        Returns:
            冲突列表
        """
        conflicts = []
        
        # 按对象分组广告建议
        ads_raising_budget = []  # 建议加预算的
        ads_lowering_bid = []    # 建议降竞价的
        
        for rec in self.recommendations:
            if rec.get('source') == '广告分析师':
                if '加预算' in rec.get('action', '') or '提高竞价' in rec.get('action', ''):
                    ads_raising_budget.append(rec)
                elif '降低竞价' in rec.get('action', '') or '暂停' in rec.get('action', ''):
                    ads_lowering_bid.append(rec)
        
        # 检查与利润冲突
        for profit_rec in self.recommendations:
            if profit_rec.get('source') == '利润风控员':
                if '高' in profit_rec.get('risk_level', ''):
                    # 利润高风险，检查是否有广告建议加预算
                    for ads_rec in ads_raising_budget:
                        if self._same_sku(ads_rec.get('object_name', ''), profit_rec.get('object_name', '')):
                            conflicts.append({
                                'type': '广告加码 vs 利润不足',
                                'ads_rec': ads_rec,
                                'profit_rec': profit_rec,
                                'resolution': '默认利润优先，建议暂停加预算',
                                'needs_confirmation': True
                            })
        
        return conflicts
    
    def _same_sku(self, name1: str, name2: str) -> bool:
        """检查两个名称是否指向同一 SKU"""
        if not name1 or not name2:
            return False
        # 简单匹配：提取 SKU 部分
        import re
        sku_pattern = r'[A-Z0-9]{5,15}'
        skus1 = set(re.findall(sku_pattern, name1.upper()))
        skus2 = set(re.findall(sku_pattern, name2.upper()))
        return bool(skus1 & skus2)
    
    def _prioritize_recommendations(self):
        """对建议进行优先级排序"""
        priority_order = {Priority.P0: 0, Priority.P1: 1, Priority.P2: 2}
        
        def get_priority(rec):
            p = rec.get('priority', 'P2')
            return priority_order.get(p, 3)
        
        self.recommendations.sort(key=get_priority)
    
    def get_briefing(self) -> str:
        """获取简报内容"""
        return self.briefing_content
    
    def get_pending_approvals_count(self) -> int:
        """获取待审批数量"""
        return len([r for r in self.recommendations if r.get('needs_confirmation')])
