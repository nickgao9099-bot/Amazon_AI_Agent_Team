"""
Data Hub 服务
管理本地收件箱、历史数据仓库和数据文件元数据。
"""

import hashlib
import json
import os
import re
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from app.utils.constants import FileConfig
from app.utils.helpers import build_field_mapping, is_ad_report, is_sku_cost_table


DATASET_LABELS = {
    "ad_report": "广告报表",
    "sku_cost": "SKU 成本表",
    "business_report": "业务报表",
    "inventory_report": "库存报表",
    "review_report": "评论报表",
    "unknown": "未知数据",
}


class DataHubService:
    """本地 Data Hub 服务。"""

    def __init__(self, project_root: str = None, db_path: str = None):
        if project_root is None:
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        self.project_root = Path(project_root)
        self.data_dir = self.project_root / "data"
        self.inbox_dir = self.data_dir / "inbox"
        self.history_dir = self.data_dir / "history"

        if db_path is None:
            db_path = self.project_root / "database" / "local.db"
        self.db_path = Path(db_path)

        self._init_storage()
        self._init_database()

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_storage(self) -> None:
        self.inbox_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _init_database(self) -> None:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS data_hub_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_name TEXT NOT NULL,
                    stored_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    source_path TEXT,
                    file_hash TEXT,
                    file_size INTEGER DEFAULT 0,
                    file_ext TEXT,
                    dataset_type TEXT DEFAULT 'unknown',
                    dataset_label TEXT DEFAULT '未知数据',
                    row_count INTEGER DEFAULT 0,
                    column_count INTEGER DEFAULT 0,
                    column_schema TEXT DEFAULT '[]',
                    preview_json TEXT DEFAULT '[]',
                    status TEXT DEFAULT 'archived',
                    error_message TEXT,
                    imported_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_data_hub_files_type_time
                ON data_hub_files(dataset_type, imported_at DESC)
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_data_hub_files_hash
                ON data_hub_files(file_hash)
                """
            )

    def get_dataset_labels(self) -> Dict[str, str]:
        return DATASET_LABELS.copy()

    def get_supported_extensions(self) -> List[str]:
        return ["." + ext.lower() for ext in FileConfig.ALLOWED_EXTENSIONS]

    def save_upload_to_inbox(self, uploaded_file) -> Dict[str, Any]:
        """将 Streamlit 上传文件保存到 data/inbox。"""
        original_name = uploaded_file.name
        safe_name = self._safe_filename(original_name)
        save_path = self._next_available_path(self.inbox_dir / safe_name)

        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        return {
            "name": original_name,
            "path": str(save_path),
            "size": save_path.stat().st_size,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def list_inbox_files(self) -> List[Dict[str, Any]]:
        """扫描收件箱中尚未入库的文件。"""
        supported = set(self.get_supported_extensions())
        files = []

        for path in sorted(self.inbox_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.suffix.lower() not in supported:
                continue

            files.append({
                "name": path.name,
                "path": str(path),
                "size": path.stat().st_size,
                "modified_at": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })

        return files

    def ingest_inbox_file(self, file_path: str) -> Tuple[bool, str, Optional[int]]:
        """将收件箱文件导入历史仓库，并登记元数据。"""
        source = Path(file_path).resolve()
        inbox_root = self.inbox_dir.resolve()

        if inbox_root not in source.parents:
            return False, "只能导入 data/inbox 目录下的文件", None
        if not source.exists() or not source.is_file():
            return False, "文件不存在", None
        if source.suffix.lower() not in self.get_supported_extensions():
            return False, f"不支持的文件格式: {source.suffix}", None

        try:
            df = self._read_dataframe(source)
            df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
            if df.empty:
                return False, "文件为空或没有有效数据", None

            dataset_type = self._detect_dataset_type(df)
            dataset_label = DATASET_LABELS.get(dataset_type, DATASET_LABELS["unknown"])
            file_hash = self._hash_file(source)
            imported_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            stored_path = self._build_history_path(source.name, dataset_type)

            shutil.move(str(source), stored_path)

            file_id = self._insert_file_record(
                original_name=source.name,
                stored_path=Path(stored_path),
                source_path=source,
                file_hash=file_hash,
                dataset_type=dataset_type,
                dataset_label=dataset_label,
                df=df,
                imported_at=imported_at,
            )

            return True, f"已入库: {source.name} -> {dataset_label} ({len(df)} 行)", file_id
        except Exception as exc:
            return False, f"入库失败: {exc}", None

    def ingest_all_inbox_files(self) -> Dict[str, Any]:
        results = []
        for item in self.list_inbox_files():
            success, message, file_id = self.ingest_inbox_file(item["path"])
            results.append({
                "success": success,
                "message": message,
                "file_id": file_id,
                "name": item["name"],
            })

        return {
            "total": len(results),
            "success": sum(1 for item in results if item["success"]),
            "failed": sum(1 for item in results if not item["success"]),
            "results": results,
        }

    def list_history(
        self,
        dataset_type: str = None,
        status: str = "archived",
        limit: int = 300,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM data_hub_files WHERE 1=1"
        params = []

        if dataset_type and dataset_type != "all":
            query += " AND dataset_type = ?"
            params.append(dataset_type)
        if status and status != "all":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY imported_at DESC, id DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_file(self, file_id: int) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM data_hub_files WHERE id = ?", (file_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def load_file_dataframe(self, file_id: int) -> Tuple[bool, str, Optional[pd.DataFrame]]:
        record = self.get_file(file_id)
        if not record:
            return False, "未找到文件记录", None

        path = Path(record["file_path"])
        if not path.exists():
            return False, "历史文件不存在，可能已被手动移动或删除", None

        try:
            return True, "读取成功", self._read_dataframe(path)
        except Exception as exc:
            return False, f"读取失败: {exc}", None

    def get_stats(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    COUNT(*) as total_files,
                    COALESCE(SUM(row_count), 0) as total_rows,
                    COALESCE(SUM(file_size), 0) as total_size,
                    MAX(imported_at) as last_imported_at
                FROM data_hub_files
                WHERE status = 'archived'
                """
            )
            stats = dict(cursor.fetchone())

            cursor.execute(
                """
                SELECT dataset_type, dataset_label, COUNT(*) as file_count, COALESCE(SUM(row_count), 0) as row_count
                FROM data_hub_files
                WHERE status = 'archived'
                GROUP BY dataset_type, dataset_label
                ORDER BY file_count DESC
                """
            )
            stats["by_type"] = [dict(row) for row in cursor.fetchall()]
            stats["inbox_count"] = len(self.list_inbox_files())
            return stats

    def _insert_file_record(
        self,
        original_name: str,
        stored_path: Path,
        source_path: Path,
        file_hash: str,
        dataset_type: str,
        dataset_label: str,
        df: pd.DataFrame,
        imported_at: str,
    ) -> int:
        column_schema = self._build_column_schema(df)
        preview_json = self._build_preview_json(df)
        file_size = stored_path.stat().st_size

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO data_hub_files
                (original_name, stored_name, file_path, source_path, file_hash, file_size,
                 file_ext, dataset_type, dataset_label, row_count, column_count,
                 column_schema, preview_json, status, imported_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'archived', ?, ?)
                """,
                (
                    original_name,
                    stored_path.name,
                    str(stored_path),
                    str(source_path),
                    file_hash,
                    file_size,
                    stored_path.suffix.lower(),
                    dataset_type,
                    dataset_label,
                    int(len(df)),
                    int(len(df.columns)),
                    json.dumps(column_schema, ensure_ascii=False),
                    preview_json,
                    imported_at,
                    imported_at,
                ),
            )
            return cursor.lastrowid

    def _read_dataframe(self, path: Path) -> pd.DataFrame:
        ext = path.suffix.lower()

        if ext == ".csv":
            last_error = None
            for encoding in FileConfig.FALLBACK_ENCODINGS:
                try:
                    return pd.read_csv(path, encoding=encoding, on_bad_lines="skip")
                except UnicodeDecodeError as exc:
                    last_error = exc
            raise last_error or ValueError("无法读取 CSV 文件")

        if ext in [".xlsx", ".xls"]:
            return pd.read_excel(path)

        raise ValueError(f"不支持的文件格式: {ext}")

    def _detect_dataset_type(self, df: pd.DataFrame) -> str:
        if is_sku_cost_table(df):
            return "sku_cost"
        if is_ad_report(df):
            return "ad_report"

        columns = [str(col).lower() for col in df.columns]
        mapping = build_field_mapping(df.columns.tolist())

        if any("review" in col or "rating" in col for col in columns):
            return "review_report"
        if any("inventory" in col or "available" in col or "库存" in col for col in columns):
            return "inventory_report"
        if mapping.get("sku") and any("sessions" in col or "ordered product sales" in col for col in columns):
            return "business_report"

        return "unknown"

    def _build_column_schema(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        schema = []
        total = max(len(df), 1)
        for col in df.columns:
            series = df[col]
            sample_values = [str(v) for v in series.dropna().head(3).tolist()]
            schema.append({
                "name": str(col),
                "dtype": str(series.dtype),
                "null_count": int(series.isna().sum()),
                "null_percent": round(float(series.isna().sum() / total * 100), 2),
                "unique_count": int(series.nunique(dropna=True)),
                "samples": sample_values,
            })
        return schema

    def _build_preview_json(self, df: pd.DataFrame, max_rows: int = 20) -> str:
        preview = df.head(max_rows).copy()
        preview = preview.where(pd.notnull(preview), None)
        return preview.to_json(orient="records", force_ascii=False, date_format="iso")

    def _build_history_path(self, original_name: str, dataset_type: str) -> str:
        now = datetime.now()
        target_dir = self.history_dir / dataset_type / now.strftime("%Y") / now.strftime("%m")
        target_dir.mkdir(parents=True, exist_ok=True)

        safe_name = self._safe_filename(original_name)
        stem = Path(safe_name).stem
        suffix = Path(safe_name).suffix
        stored_name = f"{now.strftime('%Y%m%d_%H%M%S')}_{stem}{suffix}"
        return str(self._next_available_path(target_dir / stored_name))

    def _hash_file(self, path: Path) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _safe_filename(self, filename: str) -> str:
        name = os.path.basename(filename).strip()
        name = re.sub(r"[^\w\-.()\u4e00-\u9fff ]+", "_", name)
        name = re.sub(r"\s+", "_", name)
        return name or f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    def _next_available_path(self, path: Path) -> Path:
        if not path.exists():
            return path

        stem = path.stem
        suffix = path.suffix
        parent = path.parent
        idx = 2
        while True:
            candidate = parent / f"{stem}_{idx}{suffix}"
            if not candidate.exists():
                return candidate
            idx += 1


_data_hub_instance: Optional[DataHubService] = None


def get_data_hub() -> DataHubService:
    global _data_hub_instance
    if _data_hub_instance is None:
        _data_hub_instance = DataHubService()
    return _data_hub_instance


def format_file_size(size_bytes: int) -> str:
    value = float(size_bytes or 0)
    for unit in ["B", "KB", "MB", "GB"]:
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
