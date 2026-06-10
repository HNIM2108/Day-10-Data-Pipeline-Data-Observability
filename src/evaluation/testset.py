from __future__ import annotations
import json
from pathlib import Path
from typing import Any
import pandas as pd

def build_test_set(df: pd.DataFrame, output_path) -> list[dict[str, Any]]:
    """Tạo bộ câu hỏi đánh giá (Evaluation set) đa dạng từ cleaned dataframe."""
    
    # 1. Kiểm tra số lượng tài liệu tối thiểu (Mục 5 Guide)
    if df is None or df.empty:
        print("[Warning] DataFrame trống. Không thể khởi tạo bộ đánh giá (Test set).")
        return []
        
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    test_set = []
    
    # Lấy tối đa 10 bài báo đại diện trong tập dữ liệu sạch để làm tài liệu sinh câu hỏi
    sample_size = min(10, len(df))
    sample_df = df.head(sample_size)
    
    # Duyệt qua từng dòng bài báo để sinh các mẫu câu hỏi theo Rule-based Templates
    for idx, row in sample_df.iterrows():
        paper_id = row["paper_id"]
        title = row["title"]
        summary = row["summary"]
        authors = row["authors_joined"]
        categories = row["categories_joined"]
        published_date = row["published"]
        
        # Lấy một đoạn tóm tắt ngắn làm ngữ cảnh factual câu hỏi
        short_summary = summary[:150] + "..." if len(summary) > 150 else summary

        # -------------------------------------------------------------
        # Loại 1: Câu hỏi về nội dung tóm tắt (Summary Question)
        # -------------------------------------------------------------
        if summary and summary != "<title>Abstract</title>":
            test_set.append({
                "id": f"q_summary_{idx}",
                "question_type": "summary",
                "question": f"What is the main focus or core contribution discussed in the paper titled '{title}'?",
                "ground_truth": f"According to the abstract of the paper, it focuses on: {short_summary}",
                "ground_truth_doc_ids": [paper_id]
            })

        # -------------------------------------------------------------
        # Loại 2: Câu hỏi về tác giả nghiên cứu (Authors Question)
        # -------------------------------------------------------------
        if authors:
            test_set.append({
                "id": f"q_authors_{idx}",
                "question_type": "authors",
                "question": f"Who are the authors responsible for conducting the research in '{title}'?",
                "ground_truth": f"The authors of this paper are: {authors}.",
                "ground_truth_doc_ids": [paper_id]
            })

        # -------------------------------------------------------------
        # Loại 3: Câu hỏi về mốc thời gian xuất bản (Date Question)
        # -------------------------------------------------------------
        if published_date:
            test_set.append({
                "id": f"q_date_{idx}",
                "question_type": "date",
                "question": f"When was the research paper '{title}' published or officially documented?",
                "ground_truth": f"The paper was published on {published_date}.",
                "ground_truth_doc_ids": [paper_id]
            })

        # -------------------------------------------------------------
        # Loại 4: Câu hỏi về danh mục / chủ đề nghiên cứu (Categories Question)
        # -------------------------------------------------------------
        if categories:
            test_set.append({
                "id": f"q_categories_{idx}",
                "question_type": "categories",
                "question": f"Under which subjects or scientific categories is the paper '{title}' classified?",
                "ground_truth": f"This research is classified under the categories: {categories}.",
                "ground_truth_doc_ids": [paper_id]
            })

    # 2. Ghi file kết quả định dạng JSON xuống đĩa cứng
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(test_set, f, ensure_ascii=False, indent=4)
        
    print(f"[Evaluation] Đã sinh thành công {len(test_set)} mẫu câu hỏi test đa loại hình tại: {output_path}")
    return test_set