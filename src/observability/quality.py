from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import pandas as pd

from core.config import Settings


def run_data_quality_checks(df: pd.DataFrame, settings: Settings, report_name: str) -> dict[str, Any]:
    """Thực hiện bộ kiểm định chất lượng dữ liệu (Data Quality Checks) và lưu log JSON."""
    
    # Tạo thư mục lưu trữ chất lượng dữ liệu nếu chưa tồn tại
    quality_dir = Path(settings.paths.quality_dir)
    quality_dir.mkdir(parents=True, exist_ok=True)
    
    # Nếu DataFrame trống, đánh giá Fail toàn bộ hệ thống
    if df is None or df.empty:
        report = {
            "report_name": report_name,
            "success": False,
            "total_rows": 0,
            "checks": {
                "row_count_check": "FAILED (DataFrame is empty)",
                "paper_id_null_check": "FAILED",
                "paper_id_unique_check": "FAILED",
                "title_not_null_check": "FAILED",
                "summary_length_check": "FAILED"
            }
        }
        output_path = quality_dir / f"{report_name}.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=4)
        return report

    total_rows = len(df)
    
    # 1. Check paper_id: Không được null/trống và phải duy nhất
    null_paper_ids = df["paper_id"].isna().sum() or (df["paper_id"].astype(str).str.strip() == "").sum()
    paper_id_not_null = int(null_paper_ids) == 0
    
    unique_paper_ids = df["paper_id"].nunique()
    paper_id_unique = int(unique_paper_ids) == total_rows

    # 2. Check title: Không được null hoặc rỗng
    null_titles = df["title"].isna().sum() or (df["title"].astype(str).str.strip() == "").sum()
    title_not_null = int(null_titles) == 0

    # 3. Check độ dài summary: Đảm bảo có nội dung tóm tắt thực tế (> 10 ký tự)
    # Trong phần Ingestion trước, một số hàng có tóm tắt mặc định ngắn như "<title>Abstract</title>"
    short_summaries = (df["summary_chars"] < 15).sum()
    summary_len_valid = int(short_summaries) == 0

    # 4. Check row count: Phải đạt số lượng bản ghi tối thiểu cho phép (ví dụ tối thiểu 5 bài báo)
    row_count_valid = total_rows >= 5

    # Đánh giá tổng thể: Toàn bộ các điều kiện logic trên phải đồng thời Pass
    success = all([paper_id_not_null, paper_id_unique, title_not_null, summary_len_valid, row_count_valid])

    # Đóng gói payload kết quả kiểm tra chất lượng
    report = {
        "report_name": report_name,
        "success": bool(success),
        "total_rows": int(total_rows),
        "checks": {
            "row_count_check": "PASSED" if row_count_valid else f"FAILED (Only {total_rows} rows, expected >= 5)",
            "paper_id_not_null_check": "PASSED" if paper_id_not_null else f"FAILED ({null_paper_ids} rows are null/empty)",
            "paper_id_unique_check": "PASSED" if paper_id_unique else f"FAILED (Unique count {unique_paper_ids} vs Total {total_rows})",
            "title_not_null_check": "PASSED" if title_not_null else f"FAILED ({null_titles} rows have empty titles)",
            "summary_length_check": "PASSED" if summary_len_valid else f"FAILED ({short_summaries} rows have too short or corrupted summary)"
        }
    }

    # Ghi file JSON artifact báo cáo chất lượng dữ liệu xuống đĩa cứng
    output_path = quality_dir / f"{report_name}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
        
    print(f"[Observability] Đã hoàn thành Data Quality Check cho '{report_name}'. Kết quả: {'PASSED' if success else 'FAILED'}")
    return report


def build_freshness_report(df: pd.DataFrame, settings: Settings, report_path) -> dict[str, Any]:
    """Tổng hợp báo cáo giám sát độ tươi mới (Freshness Monitoring) của dữ liệu."""
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    if df is None or df.empty:
        payload = {
            "latest_published": "Unknown",
            "oldest_published": "Unknown",
            "stale_rows": 0,
            "total_rows": 0,
            "is_fresh": False
        }
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)
        return payload

    # 1. Tìm ngày xuất bản mới nhất và cũ nhất dựa trên cột dạng chuỗi 'published'
    latest_published = str(df["published"].max())
    oldest_published = str(df["published"].min())

    # 2. Đếm số lượng dòng dữ liệu bị lỗi thời (stale rows)
    # Dữ liệu bị coi là stale nếu tuổi tài liệu 'age_days' vượt quá ngưỡng quy định trong cấu hình
    threshold = getattr(settings, "freshness_threshold_days", 90)
    stale_rows = int((df["age_days"] > threshold).sum())
    total_rows = len(df)

    # Hệ thống được đánh giá là Fresh (Tươi mới) nếu tỷ lệ dòng stale chiếm dưới 30% tổng bộ dữ liệu
    is_fresh = (stale_rows / total_rows) < 0.30

    # 3. Tạo payload kết quả
    payload = {
        "latest_published": latest_published,
        "oldest_published": oldest_published,
        "stale_rows": stale_rows,
        "total_rows": total_rows,
        "is_fresh": bool(is_fresh)
    }

    # 4. Ghi JSON report xuống ổ đĩa
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=4)
        
    print(f"[Observability] Freshness Report hoàn thành tại: {report_path}. Trạng thái tươi mới: {is_fresh}")
    return payload