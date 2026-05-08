"""
基础 Agent 类
所有 Agent 的基类
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime
import pandas as pd

from app.services.database import get_database
from app.utils.constants import AgentStatus


class BaseAgent(ABC):
    """Agent 基类"""
    
    def __init__(self, agent_id: str, agent_name: str, role: str):
        """
        初始化 Agent
        
        Args:
            agent_id: Agent 唯一标识
            agent_name: Agent 显示名称
            role: Agent 角色
        """
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.role = role
        
        # 数据库服务
        self.db = get_database()
        
        # 初始化状态
        self._init_status()
    
    def _init_status(self):
        """初始化或更新数据库中的 Agent 状态"""
        # 确保数据库中有记录
        existing = self.db.get_agent_status(self.agent_id)
        if not existing:
            self.db.update_agent_status(
                agent_id=self.agent_id,
                status=AgentStatus.WAITING_DATA,
                current_task=None,
                progress=0,
                completed_steps=[],
                current_step=None,
                findings=[],
                errors=[]
            )
    
    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        return self.db.get_agent_status(self.agent_id)
    
    def set_status(
        self,
        status: str,
        current_task: str = None,
        progress: int = None,
        current_step: str = None,
        completed_steps: List[str] = None,
        findings: List[str] = None,
        errors: List[str] = None
    ) -> bool:
        """
        设置 Agent 状态
        
        Args:
            status: 状态值
            current_task: 当前任务
            progress: 进度百分比
            current_step: 当前步骤
            completed_steps: 已完成步骤列表
            findings: 发现列表
            errors: 错误列表
        
        Returns:
            是否成功
        """
        return self.db.update_agent_status(
            agent_id=self.agent_id,
            status=status,
            current_task=current_task,
            progress=progress,
            current_step=current_step,
            completed_steps=completed_steps,
            findings=findings,
            errors=errors
        )
    
    def log_task(
        self,
        task: str,
        step: str = None,
        status: str = None,
        description: str = None,
        error_message: str = None
    ):
        """
        记录任务日志
        
        Args:
            task: 任务描述
            step: 步骤描述
            status: 状态
            description: 详细描述
            error_message: 错误信息
        """
        self.db.add_task_log(
            agent_id=self.agent_id,
            task=task,
            step=step,
            status=status,
            description=description,
            error_message=error_message
        )
    
    def add_finding(self, finding: str):
        """添加发现"""
        current = self.get_status()
        findings = current.get('findings', [])
        if isinstance(findings, str):
            import json
            findings = json.loads(findings)
        findings.append(finding)
        self.set_status(findings=findings)
    
    def reset(self):
        """重置 Agent 状态"""
        self.set_status(
            status=AgentStatus.WAITING_DATA,
            current_task=None,
            progress=0,
            current_step=None,
            completed_steps=[],
            findings=[],
            errors=[]
        )
        self.log_task(task="Agent 已重置", status="reset")
    
    @abstractmethod
    def run(self, **kwargs) -> Dict[str, Any]:
        """
        运行 Agent（子类必须实现）
        
        Returns:
            运行结果字典
        """
        pass
    
    def get_steps(self) -> List[Dict[str, str]]:
        """
        获取 Agent 的执行步骤列表
        
        子类可重写此方法定义自己的步骤
        """
        return [
            {'id': 'init', 'name': '初始化', 'description': '准备执行环境'},
            {'id': 'run', 'name': '执行', 'description': '运行主逻辑'},
            {'id': 'complete', 'name': '完成', 'description': '汇总结果'}
        ]
    
    def _update_progress(self, step_id: str, total_steps: int, step_index: int):
        """更新进度"""
        progress = int((step_index / total_steps) * 100)
        self.set_status(
            status=AgentStatus.RUNNING,
            progress=progress,
            current_step=step_id
        )
    
    def _mark_step_complete(self, step_id: str, completed_steps: List[str]):
        """标记步骤完成"""
        if step_id not in completed_steps:
            completed_steps.append(step_id)
        return completed_steps
    
    def _handle_error(self, error: Exception, context: str = ""):
        """处理错误"""
        error_msg = f"{context}: {str(error)}" if context else str(error)
        self.set_status(status=AgentStatus.ERROR)
        self.log_task(
            task="执行出错",
            status="error",
            error_message=error_msg
        )
        return {
            'success': False,
            'error': error_msg
        }
    
    def _complete_successfully(self, findings: List[str] = None):
        """标记任务成功完成"""
        self.set_status(
            status=AgentStatus.COMPLETED,
            progress=100,
            current_step=None,
            findings=findings or []
        )
        self.log_task(task="任务完成", status="completed")


class DataAgent(BaseAgent):
    """数据处理型 Agent 基类"""
    
    def __init__(self, agent_id: str, agent_name: str, role: str):
        super().__init__(agent_id, agent_name, role)
        
        # 数据存储
        self.data: Optional[pd.DataFrame] = None
        self.processed_data: Optional[pd.DataFrame] = None
        self.results: Optional[Dict[str, Any]] = None
    
    def load_data(self, data: pd.DataFrame) -> bool:
        """
        加载数据
        
        Args:
            data: 数据 DataFrame
        
        Returns:
            是否成功
        """
        self.data = data
        self.set_status(
            status=AgentStatus.IDLE,
            current_task="数据已加载",
            progress=10
        )
        self.log_task(
            task="加载数据",
            status="loaded",
            description=f"加载 {len(data)} 行数据"
        )
        return True
    
    def preprocess(self) -> bool:
        """
        数据预处理（子类可重写）
        
        Returns:
            是否成功
        """
        self.processed_data = self.data.copy()
        self._update_progress('preprocess', 10, 2)
        return True
    
    @abstractmethod
    def analyze(self) -> Dict[str, Any]:
        """
        执行分析（子类必须实现）
        
        Returns:
            分析结果
        """
        pass
    
    def run(self, data: pd.DataFrame = None, **kwargs) -> Dict[str, Any]:
        """
        运行完整流程
        
        Args:
            data: 可选，直接传入数据
        
        Returns:
            运行结果
        """
        try:
            # 1. 加载数据
            if data is not None:
                self.load_data(data)
            
            if self.data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有数据'}
            
            # 2. 预处理
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task="数据预处理",
                progress=20
            )
            self.preprocess()
            
            # 3. 分析
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task="执行分析",
                progress=60
            )
            results = self.analyze()
            
            # 4. 完成
            self.results = results
            self._complete_successfully(findings=results.get('findings', []))
            
            return {
                'success': True,
                'results': results
            }
        
        except Exception as e:
            return self._handle_error(e, "数据处理流程")
