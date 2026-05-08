"""
选品决策官 Agent
新品机会评估与进入策略判断
"""

from typing import Dict, Any, List
from datetime import datetime

from app.agents.base_agent import BaseAgent
from app.services.profit_calculator import ProfitCalculator
from app.services.product_scoring import ProductScoringService
from app.services.product_report_generator import ProductReportGenerator
from app.utils.constants import AgentStatus


class ProductSelectionAgent(BaseAgent):
    """选品决策官 Agent"""
    
    def __init__(self):
        super().__init__(
            agent_id='product_selection',
            agent_name='选品决策官',
            role='新品机会评估与进入策略判断'
        )
        
        self.profit_calculator = ProfitCalculator()
        self.scoring_service = ProductScoringService()
        self.report_generator = ProductReportGenerator()
        
        # 数据存储
        self.product_info: Dict[str, Any] = {}
        self.market_data: Dict[str, Any] = {}
        self.competitor_data: List[Dict] = []
        self.profit_result: Dict[str, Any] = {}
        self.scoring_result: Dict[str, Any] = {}
    
    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'init', 'name': '初始化', 'description': '准备选品评估环境'},
            {'id': 'product_info', 'name': '读取产品信息', 'description': '加载产品基础信息'},
            {'id': 'market_data', 'name': '分析市场数据', 'description': '分析市场规模和竞争'},
            {'id': 'competitor', 'name': '分析竞品数据', 'description': '分析竞品优缺点'},
            {'id': 'profit', 'name': '计算利润模型', 'description': '计算成本和利润'},
            {'id': 'scoring', 'name': '生成六维评分', 'description': '多维度综合评分'},
            {'id': 'decision', 'name': '生成决策报告', 'description': '输出最终决策建议'},
        ]
    
    def run(
        self,
        product_info: Dict[str, Any] = None,
        market_data: Dict[str, Any] = None,
        competitor_data: List[Dict] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        运行选品决策流程
        
        Args:
            product_info: 产品基础信息
            market_data: 市场数据
            competitor_data: 竞品数据
        
        Returns:
            选品决策结果
        """
        try:
            steps = self.get_steps()
            total_steps = len(steps)
            completed_steps = []
            
            # 1. 初始化
            self._update_progress('init', total_steps, 1)
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='开始选品评估',
                progress=10
            )
            self.log_task(task='开始选品评估', step='初始化')
            
            # 2. 读取产品信息
            if product_info:
                self.product_info = product_info
                self._update_progress('product_info', total_steps, 2)
                self.set_status(current_task='读取产品信息', progress=20)
                self.log_task(task='读取产品信息', step='产品信息录入')
                completed_steps.append('product_info')
            
            # 3. 分析市场数据
            if market_data:
                self.market_data = market_data
                self._update_progress('market_data', total_steps, 3)
                self.set_status(current_task='分析市场数据', progress=35)
                self.log_task(task='分析市场数据', step='市场规模和竞争分析')
                completed_steps.append('market_data')
            
            # 4. 分析竞品数据
            if competitor_data:
                self.competitor_data = competitor_data
                self._update_progress('competitor', total_steps, 4)
                self.set_status(current_task='分析竞品数据', progress=50)
                self.log_task(task='分析竞品数据', step='竞品优缺点分析')
                completed_steps.append('competitor')
            
            # 5. 计算利润模型
            if product_info:
                self.profit_result = self.profit_calculator.calculate_from_form(product_info)
                self._update_progress('profit', total_steps, 5)
                self.set_status(current_task='计算利润模型', progress=65)
                self.log_task(
                    task='计算利润模型',
                    step='成本和利润计算',
                    description=f"毛利率: {self.profit_result.get('profit_margin', 0):.1f}%"
                )
                completed_steps.append('profit')
            
            # 6. 生成六维评分
            if market_data and self.profit_result:
                # 合并利润数据到市场数据
                scoring_data = {**market_data}
                scoring_data.update({
                    'profit_margin': self.profit_result.get('profit_margin', 0),
                    'safe_acos': self.profit_result.get('safe_acos', 0)
                })
                
                self.scoring_result = self.scoring_service.calculate_scores(
                    market_data=scoring_data,
                    profit_data=self.profit_result
                )
                
                # 添加机会、风险和建议
                self.scoring_result['opportunities'] = self._identify_opportunities()
                self.scoring_result['risks'] = self._identify_risks()
                self.scoring_result['recommendations'] = self.scoring_service.get_recommendations()
                self.scoring_result['decision_reason'] = self.scoring_service.get_decision_reason()
                
                self._update_progress('scoring', total_steps, 6)
                self.set_status(current_task='生成六维评分', progress=80)
                self.log_task(
                    task='生成六维评分',
                    step='多维度综合评分',
                    description=f"总分: {self.scoring_result.get('total_score', 0):.1f}"
                )
                completed_steps.append('scoring')
            
            # 7. 生成决策报告
            if self.scoring_result:
                report_paths = self._generate_reports()
                self._update_progress('decision', total_steps, 7)
                self.set_status(current_task='生成决策报告', progress=95)
                self.log_task(task='生成决策报告', step='报告导出')
                completed_steps.append('decision')
            
            # 完成
            findings = [
                f"{product_info.get('product_name', '产品')} 总分 {self.scoring_result.get('total_score', 0):.1f}",
                f"结论: {self.scoring_result.get('decision', 'Unknown')}",
                f"风险等级: {self.scoring_result.get('risk_level', 'Unknown')}"
            ]
            
            self._complete_successfully(findings=findings)
            
            return {
                'success': True,
                'product_info': self.product_info,
                'market_data': self.market_data,
                'profit_result': self.profit_result,
                'scoring_result': self.scoring_result,
                'competitor_data': self.competitor_data,
                'report_paths': report_paths if 'report_paths' in dir() else {}
            }
            
        except Exception as e:
            return self._handle_error(e, "选品决策流程")
    
    def _identify_opportunities(self) -> List[str]:
        """识别机会"""
        opportunities = []
        scores = self.scoring_result.get('scores', {})
        
        if scores.get('differentiation_opportunity', 0) >= 7:
            opportunities.append("差异化切入点清晰，有明确改良空间")
        
        if scores.get('demand_reality', 0) >= 7:
            opportunities.append("需求真实稳定，有明确购买关键词")
        
        if scores.get('market_potential', 0) >= 7:
            opportunities.append("市场空间充足，多个竞品都有销量")
        
        if self.profit_result.get('profit_margin', 0) > 30:
            opportunities.append("利润空间充足，广告优化空间大")
        
        if not opportunities:
            opportunities.append("市场存在进入机会，需谨慎评估")
        
        return opportunities
    
    def _identify_risks(self) -> List[str]:
        """识别风险"""
        risks = []
        scores = self.scoring_result.get('scores', {})
        
        if scores.get('competition_difficulty', 0) < 5:
            risks.append("竞争强度偏高，新品难以获得排名")
        
        if scores.get('compliance_risk', 0) < 5:
            risks.append("合规风险存在，需确认认证要求")
        
        if scores.get('profit_potential', 0) < 5:
            risks.append("利润空间有限，广告后可能亏损")
        
        if self.market_data.get('has_seasonality') == '是':
            risks.append("产品存在季节性，非旺季销量可能大幅下降")
        
        if self.market_data.get('has_brand_monopoly') == '是':
            risks.append("品牌垄断明显，新品信任度建立困难")
        
        if not risks:
            risks.append("整体风险可控，但需持续监控市场变化")
        
        return risks
    
    def _generate_reports(self) -> Dict[str, str]:
        """生成报告"""
        report_paths = {}
        
        try:
            # Markdown 报告
            md_path = self.report_generator.generate_markdown_report(
                product_info=self.product_info,
                market_data=self.market_data,
                profit_data=self.profit_result,
                scoring_result=self.scoring_result,
                competitor_data=self.competitor_data
            )
            report_paths['markdown'] = md_path
            
            # Excel 报告
            excel_path = self.report_generator.generate_excel_report(
                product_info=self.product_info,
                market_data=self.market_data,
                profit_data=self.profit_result,
                scoring_result=self.scoring_result,
                competitor_data=self.competitor_data
            )
            if excel_path:
                report_paths['excel'] = excel_path
                
        except Exception as e:
            self.log_task(task='生成报告', step='导出', error_message=str(e))
        
        return report_paths
    
    def get_score_summary(self) -> Dict[str, Any]:
        """获取评分摘要"""
        if not self.scoring_result:
            return {}
        
        return {
            'product_name': self.product_info.get('product_name', ''),
            'total_score': self.scoring_result.get('total_score', 0),
            'decision': self.scoring_result.get('decision', ''),
            'risk_level': self.scoring_result.get('risk_level', ''),
            'scores': self.scoring_result.get('scores', {})
        }
