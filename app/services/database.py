"""
数据库服务模块
使用 SQLite 存储任务日志、Agent 状态和审批记录
"""

import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
import json

from app.utils.constants import AgentStatus, TaskStatus, ApprovalStatus


class DatabaseService:
    """数据库服务"""
    
    def __init__(self, db_path: str = None):
        """
        初始化数据库服务
        
        Args:
            db_path: 数据库路径，默认为 database/local.db
        """
        if db_path is None:
            # 默认使用项目目录下的 database/local.db
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            db_dir = os.path.join(project_root, 'database')
            os.makedirs(db_dir, exist_ok=True)
            db_path = os.path.join(db_dir, 'local.db')
        
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_database(self):
        """初始化数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Agent 状态表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS agent_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT UNIQUE NOT NULL,
                    agent_name TEXT NOT NULL,
                    role TEXT,
                    status TEXT DEFAULT '等待数据',
                    current_task TEXT,
                    progress INTEGER DEFAULT 0,
                    completed_steps TEXT DEFAULT '[]',
                    current_step TEXT,
                    pending_steps TEXT DEFAULT '[]',
                    findings TEXT DEFAULT '[]',
                    errors TEXT DEFAULT '[]',
                    last_updated TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 任务日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS task_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    agent_id TEXT,
                    task TEXT NOT NULL,
                    step TEXT,
                    status TEXT,
                    description TEXT,
                    error_message TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 审批记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_agent TEXT NOT NULL,
                    priority TEXT,
                    action TEXT NOT NULL,
                    target_object TEXT,
                    reasoning TEXT,
                    risk_level TEXT,
                    estimated_impact TEXT,
                    status TEXT DEFAULT '待确认',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT
                )
            ''')
            
            # 分析报告表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_type TEXT NOT NULL,
                    report_date TEXT NOT NULL,
                    content TEXT,
                    file_path TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 竞品监控数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS competitor_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asin TEXT NOT NULL,
                    product_name TEXT,
                    competitor_asin TEXT NOT NULL,
                    competitor_title TEXT,
                    competitor_price REAL,
                    our_price REAL,
                    price_diff REAL,
                    rating REAL,
                    review_count INTEGER,
                    bsr INTEGER,
                    category TEXT,
                    features TEXT,
                    analyzed_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Listing数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS listing_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asin TEXT NOT NULL,
                    product_name TEXT,
                    title TEXT,
                    bullet_points TEXT,
                    description TEXT,
                    backend_keywords TEXT,
                    images_count INTEGER,
                    a_plus_content TEXT,
                    rating REAL,
                    review_count INTEGER,
                    keyword_rankings TEXT,
                    score REAL,
                    suggestions TEXT,
                    analyzed_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 评论数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS review_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asin TEXT NOT NULL,
                    product_name TEXT,
                    review_id TEXT,
                    reviewer_name TEXT,
                    rating INTEGER,
                    title TEXT,
                    content TEXT,
                    sentiment TEXT,
                    verified_purchase INTEGER,
                    helpful_votes INTEGER,
                    review_date TEXT,
                    key_themes TEXT,
                    complaints TEXT,
                    praises TEXT,
                    analyzed_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 市场机会表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_opportunities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_name TEXT NOT NULL,
                    category TEXT,
                    total_score REAL,
                    profit_score REAL,
                    competition_score REAL,
                    demand_score REAL,
                    risk_score REAL,
                    decision TEXT,
                    margin_rate REAL,
                    estimated_monthly_sales INTEGER,
                    competition_level TEXT,
                    risk_level TEXT,
                    status TEXT DEFAULT '评估中',
                    notes TEXT,
                    evaluated_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 产品评估报告表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS product_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_name TEXT NOT NULL,
                    product_name TEXT,
                    total_score REAL,
                    decision TEXT,
                    file_path TEXT,
                    generated_by TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 初始化 Agent 状态（如果不存在）
            agents = [
                ('ads_agent', '广告分析师', '广告数据巡检与优化建议'),
                ('profit_agent', '利润风控员', '利润监控与风险预警'),
                ('competitor_agent', '竞品情报员', '竞品监控与策略分析'),
                ('listing_agent', 'Listing 策略师', 'Listing 优化与关键词策略'),
                ('review_agent', '评论洞察员', '评论分析与用户反馈挖掘'),
                ('product_selection', '选品决策官', '新品机会评估与进入策略判断'),
                ('director_agent', '运营总参谋', '运营策略统筹与老板简报生成')
            ]
            
            for agent_id, agent_name, role in agents:
                cursor.execute('''
                    INSERT OR IGNORE INTO agent_status 
                    (agent_id, agent_name, role, status, last_updated)
                    VALUES (?, ?, ?, '等待数据', ?)
                ''', (agent_id, agent_name, role, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    
    # ==================== Agent 状态管理 ====================
    
    def get_agent_status(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """获取 Agent 状态"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM agent_status WHERE agent_id = ?', (agent_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    def get_all_agent_status(self) -> List[Dict[str, Any]]:
        """获取所有 Agent 状态"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM agent_status ORDER BY agent_id')
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def update_agent_status(
        self,
        agent_id: str,
        status: str = None,
        current_task: str = None,
        progress: int = None,
        current_step: str = None,
        completed_steps: List[str] = None,
        findings: List[str] = None,
        errors: List[str] = None
    ) -> bool:
        """更新 Agent 状态"""
        updates = []
        params = []
        
        if status is not None:
            updates.append('status = ?')
            params.append(status)
        
        if current_task is not None:
            updates.append('current_task = ?')
            params.append(current_task)
        
        if progress is not None:
            updates.append('progress = ?')
            params.append(progress)
        
        if current_step is not None:
            updates.append('current_step = ?')
            params.append(current_step)
        
        if completed_steps is not None:
            updates.append('completed_steps = ?')
            params.append(json.dumps(completed_steps, ensure_ascii=False))
        
        if findings is not None:
            updates.append('findings = ?')
            params.append(json.dumps(findings, ensure_ascii=False))
        
        if errors is not None:
            updates.append('errors = ?')
            params.append(json.dumps(errors, ensure_ascii=False))
        
        if updates:
            updates.append('last_updated = ?')
            params.append(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            params.append(agent_id)
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f"UPDATE agent_status SET {', '.join(updates)} WHERE agent_id = ?",
                    params
                )
                return cursor.rowcount > 0
        
        return False
    
    def reset_agent_status(self, agent_id: str) -> bool:
        """重置 Agent 状态"""
        return self.update_agent_status(
            agent_id=agent_id,
            status=AgentStatus.WAITING_DATA,
            current_task=None,
            progress=0,
            current_step=None,
            completed_steps=[],
            findings=[],
            errors=[]
        )
    
    # ==================== 任务日志 ====================
    
    def add_task_log(
        self,
        task: str,
        agent_id: str = None,
        step: str = None,
        status: str = None,
        description: str = None,
        error_message: str = None
    ) -> int:
        """添加任务日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO task_logs 
                (timestamp, agent_id, task, step, status, description, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, agent_id, task, step, status, description, error_message))
            return cursor.lastrowid
    
    def get_task_logs(
        self,
        agent_id: str = None,
        limit: int = 100,
        start_date: str = None,
        end_date: str = None
    ) -> List[Dict[str, Any]]:
        """获取任务日志"""
        query = 'SELECT * FROM task_logs WHERE 1=1'
        params = []
        
        if agent_id:
            query += ' AND agent_id = ?'
            params.append(agent_id)
        
        if start_date:
            query += ' AND timestamp >= ?'
            params.append(start_date)
        
        if end_date:
            query += ' AND timestamp <= ?'
            params.append(end_date)
        
        query += ' ORDER BY timestamp DESC LIMIT ?'
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_today_task_count(self, agent_id: str = None) -> int:
        """获取今日任务数"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        query = "SELECT COUNT(*) as count FROM task_logs WHERE timestamp >= ?"
        params = [today]
        
        if agent_id:
            query += ' AND agent_id = ?'
            params.append(agent_id)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()
            return row['count'] if row else 0
    
    # ==================== 审批管理 ====================
    
    def add_approval(
        self,
        source_agent: str,
        action: str,
        priority: str = None,
        target_object: str = None,
        reasoning: str = None,
        risk_level: str = None,
        estimated_impact: str = None
    ) -> int:
        """添加审批记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO approvals 
                (source_agent, priority, action, target_object, reasoning, risk_level, estimated_impact)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (source_agent, priority, action, target_object, reasoning, risk_level, estimated_impact))
            return cursor.lastrowid
    
    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        """获取待审批列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM approvals 
                WHERE status = ? 
                ORDER BY 
                    CASE priority WHEN 'P0' THEN 1 WHEN 'P1' THEN 2 WHEN 'P2' THEN 3 ELSE 4 END,
                    created_at DESC
            ''', (ApprovalStatus.PENDING,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_all_approvals(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取所有审批记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM approvals 
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def update_approval_status(
        self,
        approval_id: int,
        status: str,
        notes: str = None
    ) -> bool:
        """更新审批状态"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE approvals 
                SET status = ?, notes = ?, updated_at = ?
                WHERE id = ?
            ''', (status, notes, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), approval_id))
            return cursor.rowcount > 0
    
    def get_approval_stats(self) -> Dict[str, int]:
        """获取审批统计"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT status, COUNT(*) as count 
                FROM approvals 
                GROUP BY status
            ''')
            rows = cursor.fetchall()
            return {row['status']: row['count'] for row in rows}
    
    # ==================== 报告管理 ====================
    
    def save_report(
        self,
        report_type: str,
        report_date: str,
        content: str = None,
        file_path: str = None
    ) -> int:
        """保存报告记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO reports (report_type, report_date, content, file_path)
                VALUES (?, ?, ?, ?)
            ''', (report_type, report_date, content, file_path))
            return cursor.lastrowid
    
    def get_reports(
        self,
        report_type: str = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """获取报告列表"""
        query = 'SELECT * FROM reports WHERE 1=1'
        params = []
        
        if report_type:
            query += ' AND report_type = ?'
            params.append(report_type)
        
        query += ' ORDER BY created_at DESC LIMIT ?'
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_today_report_count(self) -> int:
        """获取今日报告数"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT COUNT(*) as count FROM reports 
                WHERE report_date = ?
            ''', (today,))
            row = cursor.fetchone()
            return row['count'] if row else 0
    
    # ==================== 统计汇总 ====================
    
    # ==================== 竞品数据管理 ====================

    def save_competitor_data(self, data: Dict[str, Any]) -> int:
        """保存竞品监控数据"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO competitor_data
                (asin, product_name, competitor_asin, competitor_title, competitor_price,
                 our_price, price_diff, rating, review_count, bsr, category, features, analyzed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('asin'), data.get('product_name'), data.get('competitor_asin'),
                data.get('competitor_title'), data.get('competitor_price'), data.get('our_price'),
                data.get('price_diff'), data.get('rating'), data.get('review_count'),
                data.get('bsr'), data.get('category'), json.dumps(data.get('features', []), ensure_ascii=False),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            return cursor.lastrowid

    def get_competitor_data(self, asin: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取竞品数据"""
        query = 'SELECT * FROM competitor_data WHERE 1=1'
        params = []
        if asin:
            query += ' AND asin = ?'
            params.append(asin)
        query += ' ORDER BY analyzed_at DESC LIMIT ?'
        params.append(limit)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    # ==================== Listing数据管理 ====================

    def save_listing_data(self, data: Dict[str, Any]) -> int:
        """保存Listing数据"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO listing_data
                (asin, product_name, title, bullet_points, description, backend_keywords,
                 images_count, a_plus_content, rating, review_count, keyword_rankings,
                 score, suggestions, analyzed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('asin'), data.get('product_name'), data.get('title'),
                data.get('bullet_points'), data.get('description'), data.get('backend_keywords'),
                data.get('images_count'), data.get('a_plus_content'), data.get('rating'),
                data.get('review_count'), json.dumps(data.get('keyword_rankings', {}), ensure_ascii=False),
                data.get('score'), json.dumps(data.get('suggestions', []), ensure_ascii=False),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            return cursor.lastrowid

    def get_listing_data(self, asin: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取Listing数据"""
        query = 'SELECT * FROM listing_data WHERE 1=1'
        params = []
        if asin:
            query += ' AND asin = ?'
            params.append(asin)
        query += ' ORDER BY analyzed_at DESC LIMIT ?'
        params.append(limit)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    # ==================== 评论数据管理 ====================

    def save_review_data(self, data: Dict[str, Any]) -> int:
        """保存评论数据"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO review_data
                (asin, product_name, review_id, reviewer_name, rating, title, content,
                 sentiment, verified_purchase, helpful_votes, review_date, key_themes,
                 complaints, praises, analyzed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('asin'), data.get('product_name'), data.get('review_id'),
                data.get('reviewer_name'), data.get('rating'), data.get('title'),
                data.get('content'), data.get('sentiment'), data.get('verified_purchase', 0),
                data.get('helpful_votes'), data.get('review_date'),
                json.dumps(data.get('key_themes', []), ensure_ascii=False),
                json.dumps(data.get('complaints', []), ensure_ascii=False),
                json.dumps(data.get('praises', []), ensure_ascii=False),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            return cursor.lastrowid

    def get_review_data(self, asin: str = None, sentiment: str = None, limit: int = 200) -> List[Dict[str, Any]]:
        """获取评论数据"""
        query = 'SELECT * FROM review_data WHERE 1=1'
        params = []
        if asin:
            query += ' AND asin = ?'
            params.append(asin)
        if sentiment:
            query += ' AND sentiment = ?'
            params.append(sentiment)
        query += ' ORDER BY review_date DESC LIMIT ?'
        params.append(limit)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_review_sentiment_stats(self, asin: str = None) -> Dict[str, int]:
        """获取评论情感统计"""
        query = 'SELECT sentiment, COUNT(*) as count FROM review_data WHERE 1=1'
        params = []
        if asin:
            query += ' AND asin = ?'
            params.append(asin)
        query += ' GROUP BY sentiment'
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return {row['sentiment']: row['count'] for row in rows}

    # ==================== 市场机会管理 ====================

    def save_market_opportunity(self, data: Dict[str, Any]) -> int:
        """保存市场机会"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO market_opportunities
                (product_name, category, total_score, profit_score, competition_score,
                 demand_score, risk_score, decision, margin_rate, estimated_monthly_sales,
                 competition_level, risk_level, status, notes, evaluated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('product_name'), data.get('category'), data.get('total_score'),
                data.get('profit_score'), data.get('competition_score'), data.get('demand_score'),
                data.get('risk_score'), data.get('decision'), data.get('margin_rate'),
                data.get('estimated_monthly_sales'), data.get('competition_level'),
                data.get('risk_level'), data.get('status', '评估中'), data.get('notes'),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            return cursor.lastrowid

    def get_market_opportunities(self, status: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取市场机会列表"""
        query = 'SELECT * FROM market_opportunities WHERE 1=1'
        params = []
        if status:
            query += ' AND status = ?'
            params.append(status)
        query += ' ORDER BY evaluated_at DESC LIMIT ?'
        params.append(limit)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update_opportunity_status(self, opportunity_id: int, status: str, notes: str = None) -> bool:
        """更新市场机会状态"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE market_opportunities
                SET status = ?, notes = ?
                WHERE id = ?
            ''', (status, notes, opportunity_id))
            return cursor.rowcount > 0

    # ==================== 产品评估报告管理 ====================

    def save_product_report(self, data: Dict[str, Any]) -> int:
        """保存产品评估报告"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO product_reports
                (report_name, product_name, total_score, decision, file_path, generated_by)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                data.get('report_name'), data.get('product_name'), data.get('total_score'),
                data.get('decision'), data.get('file_path'), data.get('generated_by')
            ))
            return cursor.lastrowid

    def get_product_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取产品评估报告列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM product_reports
                ORDER BY created_at DESC LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    # ==================== 报告中心 - 综合报告查询 ====================

    def get_all_reports(self, report_type: str = None, agent_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取所有类型的报告（通用报告 + 产品报告）"""
        results = []

        # 通用报告
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = 'SELECT *, "general" as source FROM reports WHERE 1=1'
            params = []
            if report_type:
                query += ' AND report_type = ?'
                params.append(report_type)
            query += ' ORDER BY created_at DESC LIMIT ?'
            params.append(limit)
            cursor.execute(query, params)
            results.extend([dict(row) for row in cursor.fetchall()])

        # 产品评估报告
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = 'SELECT *, "product" as source FROM product_reports WHERE 1=1'
            params = []
            query += ' ORDER BY created_at DESC LIMIT ?'
            params.append(limit)
            cursor.execute(query, params)
            results.extend([dict(row) for row in cursor.fetchall()])

        # 按时间排序
        results.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return results[:limit]

    def get_dashboard_stats(self) -> Dict[str, Any]:
        """获取仪表盘统计"""
        today = datetime.now().strftime('%Y-%m-%d')

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 今日任务数
            cursor.execute('''
                SELECT COUNT(*) as count FROM task_logs
                WHERE timestamp >= ?
            ''', (today,))
            task_count = cursor.fetchone()['count']

            # 今日发现问题数
            cursor.execute('''
                SELECT COUNT(*) as count FROM agent_status
                WHERE status IN ('运行中', '需要确认', '异常')
            ''')
            issue_count = cursor.fetchone()['count']

            # 待审批数
            cursor.execute('''
                SELECT COUNT(*) as count FROM approvals
                WHERE status = ?
            ''', (ApprovalStatus.PENDING,))
            pending_count = cursor.fetchone()['count']

            # 今日报告数
            cursor.execute('''
                SELECT COUNT(*) as count FROM reports
                WHERE report_date = ?
            ''', (today,))
            report_count = cursor.fetchone()['count']

            # 市场机会数
            cursor.execute('''
                SELECT COUNT(*) as count FROM market_opportunities
            ''')
            opportunity_count = cursor.fetchone()['count']

            # 产品评估报告数
            cursor.execute('''
                SELECT COUNT(*) as count FROM product_reports
            ''')
            product_report_count = cursor.fetchone()['count']

            return {
                'today_tasks': task_count,
                'issues_found': issue_count,
                'pending_approvals': pending_count,
                'today_reports': report_count,
                'total_opportunities': opportunity_count,
                'total_product_reports': product_report_count
            }


# 全局实例
_db_instance: Optional[DatabaseService] = None


def get_database() -> DatabaseService:
    """获取数据库服务实例"""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseService()
    return _db_instance
