from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


def corrupt_clean_dataframe(df: pd.DataFrame, output_log_path) -> pd.DataFrame:
    """Mô phỏng nhiều dạng data corruption khác nhau trên tập dữ liệu sạch."""
    if df is None or df.empty:
        print("[Warning] DataFrame trống, không thể thực hiện corrupt.")
        return pd.DataFrame()

    output_log_path = Path(output_log_path)
    output_log_path.parent.mkdir(parents=True, exist_ok=True)

    # Sao chép sang một DataFrame mới để tránh làm ảnh hưởng đến dữ liệu gốc của Phase 1
    corrupted_df = df.copy()
    corruption_logs = []

    # --- 1. Xóa một số latest records (Xóa 2 dòng đầu tiên) ---
    if len(corrupted_df) > 2:
        dropped_papers = corrupted_df.iloc[:2]["paper_id"].tolist()
        corrupted_df = corrupted_df.iloc[2:].reset_index(drop=True)
        corruption_logs.append({"type": "drop_latest_records", "details": f"Dropped papers: {dropped_papers}"})

    # --- 2. Làm trống (Blank) summary ở một số dòng (Hàng index 0 sau khi drop) ---
    if len(corrupted_df) > 0:
        paper_id = corrupted_df.loc[0, "paper_id"]
        corrupted_df.loc[0, "summary"] = ""
        corruption_logs.append({"type": "blank_summary", "details": f"Made summary blank for paper: {paper_id}"})

    # --- 3. Inject noise vào text của summary (Hàng index 1) ---
    if len(corrupted_df) > 1:
        paper_id = corrupted_df.loc[1, "paper_id"]
        original_summary = corrupted_df.loc[1, "summary"]
        corrupted_df.loc[1, "summary"] = f"!!! NOISE_ERROR_XYZ !!! {original_summary} ??? CORRUPTED_SYSTEM_DATA ???"
        corruption_logs.append({"type": "inject_noise", "details": f"Injected text noise into paper: {paper_id}"})

    # --- 4. Cắt cụt tiêu đề (Truncate title) (Hàng index 2) ---
    if len(corrupted_df) > 2:
        paper_id = corrupted_df.loc[2, "paper_id"]
        original_title = corrupted_df.loc[2, "title"]
        # Chỉ giữ lại 3 từ đầu tiên của tiêu đề
        words = original_title.split()
        corrupted_df.loc[2, "title"] = " ".join(words[:3]) if len(words) > 3 else "Truncated Title"
        corruption_logs.append({"type": "truncate_title", "details": f"Truncated title from '{original_title}' to '{corrupted_df.loc[2, 'title']}'"})

    # --- 5. Làm stale publication date (Đẩy lùi về năm 1900 ở hàng index 3) ---
    if len(corrupted_df) > 3:
        paper_id = corrupted_df.loc[3, "paper_id"]
        corrupted_df.loc[3, "published"] = "1900-01-01"
        # Cập nhật lại cột age_days thành một con số cực lớn để vi phạm luật Freshness
        corrupted_df.loc[3, "age_days"] = 45000  
        corruption_logs.append({"type": "stale_publication_date", "details": f"Set publication date to 1900-01-01 for paper: {paper_id}"})

    # --- 6. Thêm bản ghi trùng lặp (Duplicate rows) (Nhân đôi hàng index 4) ---
    if len(corrupted_df) > 4:
        duplicate_row = corrupted_df.iloc[[4]]
        corrupted_df = pd.concat([corrupted_df, duplicate_row], ignore_index=True)
        corruption_logs.append({"type": "add_duplicate_rows", "details": f"Duplicated row for paper: {duplicate_row['paper_id'].values[0]}"})

    # --- 7. QUAN TRỌNG: Rebuild lại trường text_for_embedding dựa trên dữ liệu lỗi ---
    # Ép kiểu an toàn tất cả các cột văn bản về dạng string để tránh lỗi nối chuỗi với NaN (float64)
    corrupted_df["title"] = corrupted_df["title"].fillna("").astype(str)
    corrupted_df["summary"] = corrupted_df["summary"].fillna("").astype(str)
    corrupted_df["authors_joined"] = corrupted_df["authors_joined"].fillna("").astype(str)
    corrupted_df["categories_joined"] = corrupted_df["categories_joined"].fillna("").astype(str)

    # Tính toán lại độ dài ký tự
    corrupted_df["summary_chars"] = corrupted_df["summary"].str.len()

    # Thực hiện nối chuỗi an toàn
    corrupted_df["text_for_embedding"] = (
        "Title: " + corrupted_df["title"] + "\n" +
        "Authors: " + corrupted_df["authors_joined"] + "\n" +
        "Categories: " + corrupted_df["categories_joined"] + "\n" +
        "Summary: " + corrupted_df["summary"]
    )

    # 8. Ghi log lịch sử phá hoại dữ liệu xuống ổ đĩa dạng JSON
    with open(output_log_path, "w", encoding="utf-8") as f:
        json.dump(corruption_logs, f, ensure_ascii=False, indent=4)

    print(f"[Corruption] Quá trình giả lập lỗi hoàn tất. Sinh ra tập dữ liệu lỗi gồm {len(corrupted_df)} dòng. Log tại: {output_log_path}")
    return corrupted_df