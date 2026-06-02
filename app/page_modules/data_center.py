"""
数据中心页面
Data Hub 第一期：收件箱 + 本地历史数据仓库。
"""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from ..services.data_hub import format_file_size, get_data_hub


def render_data_center_page():
    """渲染数据中心页面。"""

    hub = get_data_hub()
    stats = hub.get_stats()

    st.markdown("""
    <div style="padding: 10px 0 2px;">
        <h2 style="color: #1d1d1f;">🗂️ 数据中心</h2>
        <p style="color: #6c757d;">统一管理 data/inbox 收件箱与本地历史数据仓库</p>
    </div>
    """, unsafe_allow_html=True)

    _render_metrics(stats)

    tab1, tab2, tab3, tab4 = st.tabs(["📥 收件箱", "🏛️ 历史仓库", "🧾 数据字典", "⚙️ 存储信息"])

    with tab1:
        _render_inbox(hub)

    with tab2:
        _render_history(hub)

    with tab3:
        _render_dictionary(hub)

    with tab4:
        _render_storage_info(hub)


def _render_metrics(stats: dict):
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("历史文件", stats.get("total_files", 0))
    with col2:
        st.metric("历史数据行", f"{int(stats.get('total_rows', 0)):,}")
    with col3:
        st.metric("仓库体积", format_file_size(stats.get("total_size", 0)))
    with col4:
        st.metric("收件箱待处理", stats.get("inbox_count", 0))

    last_imported_at = stats.get("last_imported_at") or "暂无入库记录"
    st.caption(f"最近入库：{last_imported_at}")


def _render_inbox(hub):
    st.markdown("### 📥 data/inbox 收件箱")

    uploaded_files = st.file_uploader(
        "上传需要进入 Data Hub 的 CSV/XLSX 文件",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=True,
        help="文件会先保存到 data/inbox，再由你确认入库到历史仓库。",
    )

    if uploaded_files:
        if st.button("保存到收件箱", type="primary"):
            saved = [hub.save_upload_to_inbox(file) for file in uploaded_files]
            st.success(f"已保存 {len(saved)} 个文件到 data/inbox")
            st.rerun()

    inbox_files = hub.list_inbox_files()

    st.markdown("---")
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"#### 待入库文件 ({len(inbox_files)})")
    with col2:
        if st.button("全部入库", type="primary", use_container_width=True, disabled=not inbox_files):
            result = hub.ingest_all_inbox_files()
            if result["failed"]:
                st.warning(f"完成 {result['success']} 个，失败 {result['failed']} 个")
                for item in result["results"]:
                    if not item["success"]:
                        st.error(f"{item['name']}: {item['message']}")
            else:
                st.success(f"已入库 {result['success']} 个文件")
            st.rerun()

    if not inbox_files:
        st.info("收件箱为空。你可以上传文件，或把文件直接放到 data/inbox 目录后刷新页面。")
        return

    inbox_df = pd.DataFrame([
        {
            "文件名": item["name"],
            "大小": format_file_size(item["size"]),
            "修改时间": item["modified_at"],
            "路径": item["path"],
        }
        for item in inbox_files
    ])
    st.dataframe(inbox_df, use_container_width=True, hide_index=True)

    selected_name = st.selectbox("选择单个文件入库", [item["name"] for item in inbox_files])
    selected = next(item for item in inbox_files if item["name"] == selected_name)

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("导入选中文件", type="primary", use_container_width=True):
            success, message, _ = hub.ingest_inbox_file(selected["path"])
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)
    with col2:
        st.caption(selected["path"])


def _render_history(hub):
    st.markdown("### 🏛️ 本地历史数据仓库")

    labels = hub.get_dataset_labels()
    type_options = {"all": "全部类型", **labels}
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        selected_type = st.selectbox(
            "数据类型",
            options=list(type_options.keys()),
            format_func=lambda key: type_options.get(key, key),
        )
    with col2:
        limit = st.selectbox("显示数量", [50, 100, 300, 500], index=2)
    with col3:
        st.write("")
        st.write("")
        if st.button("刷新", use_container_width=True):
            st.rerun()

    records = hub.list_history(dataset_type=selected_type, limit=limit)

    if not records:
        st.info("暂无历史数据。请先从收件箱导入文件。")
        return

    history_df = pd.DataFrame([
        {
            "ID": row["id"],
            "类型": row["dataset_label"],
            "文件名": row["original_name"],
            "行数": row["row_count"],
            "列数": row["column_count"],
            "大小": format_file_size(row["file_size"]),
            "入库时间": row["imported_at"],
            "路径": row["file_path"],
        }
        for row in records
    ])
    st.dataframe(history_df, use_container_width=True, hide_index=True)

    selected_id = st.selectbox(
        "查看数据详情",
        options=[row["id"] for row in records],
        format_func=lambda file_id: _format_record_option(file_id, records),
    )
    record = hub.get_file(selected_id)

    if record:
        _render_record_detail(hub, record)


def _render_record_detail(hub, record: dict):
    st.markdown("#### 文件详情")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("数据类型", record.get("dataset_label", "未知数据"))
    with col2:
        st.metric("行数", f"{record.get('row_count', 0):,}")
    with col3:
        st.metric("列数", record.get("column_count", 0))

    st.caption(record.get("file_path", ""))

    detail_tab1, detail_tab2, detail_tab3 = st.tabs(["预览", "字段结构", "下载"])

    with detail_tab1:
        success, message, df = hub.load_file_dataframe(record["id"])
        if success:
            st.dataframe(df.head(50), use_container_width=True, hide_index=True)
        else:
            st.warning(message)
            preview_rows = json.loads(record.get("preview_json") or "[]")
            if preview_rows:
                st.dataframe(pd.DataFrame(preview_rows), use_container_width=True, hide_index=True)

    with detail_tab2:
        schema = json.loads(record.get("column_schema") or "[]")
        if schema:
            schema_df = pd.DataFrame([
                {
                    "字段名": item.get("name"),
                    "类型": item.get("dtype"),
                    "空值数": item.get("null_count"),
                    "空值率": f"{item.get('null_percent', 0)}%",
                    "唯一值": item.get("unique_count"),
                    "样例": " / ".join(item.get("samples", [])),
                }
                for item in schema
            ])
            st.dataframe(schema_df, use_container_width=True, hide_index=True)
        else:
            st.info("暂无字段结构")

    with detail_tab3:
        path = Path(record["file_path"])
        if path.exists():
            with open(path, "rb") as f:
                st.download_button(
                    "下载原始文件",
                    data=f.read(),
                    file_name=record.get("original_name") or path.name,
                    use_container_width=True,
                )
        else:
            st.warning("文件不存在，可能已被手动移动或删除。")


def _render_dictionary(hub):
    st.markdown("### 🧾 数据字典")

    rows = []
    stats = hub.get_stats()
    by_type = {item["dataset_type"]: item for item in stats.get("by_type", [])}

    for dataset_type, label in hub.get_dataset_labels().items():
        item = by_type.get(dataset_type, {})
        rows.append({
            "数据类型": label,
            "系统标识": dataset_type,
            "文件数": item.get("file_count", 0),
            "累计行数": item.get("row_count", 0),
            "说明": _dataset_description(dataset_type),
        })

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.info("第一阶段先做文件级历史仓库和字段结构登记；后续可以把各 Agent 的数据读取改到这里统一调度。")


def _render_storage_info(hub):
    st.markdown("### ⚙️ 本地存储信息")

    st.markdown(f"""
    | 项目 | 路径 |
    |------|------|
    | 收件箱 | `{hub.inbox_dir}` |
    | 历史仓库 | `{hub.history_dir}` |
    | 元数据库 | `{hub.db_path}` |
    """)

    st.markdown("#### 目录约定")
    st.markdown("""
    - `data/inbox`: 新报表先进入这里，等待人工确认入库。
    - `data/history/<数据类型>/<年份>/<月份>`: 入库后的历史文件会按类型和月份归档。
    - `database/local.db`: 保存文件元数据、字段结构和预览数据。
    """)


def _format_record_option(file_id: int, records: list) -> str:
    for row in records:
        if row["id"] == file_id:
            return f"#{file_id} · {row['dataset_label']} · {row['original_name']}"
    return f"#{file_id}"


def _dataset_description(dataset_type: str) -> str:
    descriptions = {
        "ad_report": "Amazon 广告 Search Term、Targeting、Campaign 等报表",
        "sku_cost": "SKU 成本、售价、FBA 费用、佣金、头程等利润基础表",
        "business_report": "Business Report、销量与流量类经营报表",
        "inventory_report": "库存、可售、在途与补货相关数据",
        "review_report": "评论、评分、情感与用户反馈数据",
        "unknown": "暂未识别类型，但仍会进入历史仓库",
    }
    return descriptions.get(dataset_type, "")
