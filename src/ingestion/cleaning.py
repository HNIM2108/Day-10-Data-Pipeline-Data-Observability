from __future__ import annotations
from datetime import datetime
import pandas as pd
from ingestion.crossref import PaperRecord

def build_clean_dataframe(records: list[PaperRecord], run_date: datetime) -> pd.DataFrame:
    """Làm sạch danh sách raw records và đóng gói thành một Pandas DataFrame chuẩn hóa."""
    if not records:
        print("[Warning] Không có bản ghi nào đầu vào để làm sạch (Cleaning).")
        return pd.DataFrame()

    # 1. Chuyển đổi danh sách các Dataclass sang định dạng list of dicts để nạp vào Pandas
    data_dicts = [r.__dict__ for r in records]
    df = pd.DataFrame(data_dicts)

    # 2. Làm sạch và chuẩn hóa chuỗi văn bản cơ bản (Xử lý khoảng trắng, ép về string để tránh lỗi dữ liệu Null)
    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df["summary"] = df["summary"].fillna("").astype(str).str.strip()
    
    # 3. Lọc bỏ các hàng xấu ngay lập tức (Tiêu đề trống hoặc ID trống thì không thể dùng làm RAG)
    df = df[df["paper_id"].str.strip() != ""]
    df = df[df["title"] != ""]

    # 4. Ép kiểu dữ liệu thời gian published sang định dạng datetime của Pandas
    # Chế độ errors='coerce' giúp biến các chuỗi ngày lỗi thành NaT (Not a Time) thay vì làm sập pipeline
    df["published_datetime"] = pd.to_datetime(df["published"], errors="coerce")
    
    # Xử lý các hàng bị lỗi ngày bằng cách gán mặc định thời gian chạy hệ thống hoặc một ngày xa xưa ổn định
    df["published_datetime"] = df["published_datetime"].fillna(pd.Timestamp("1970-01-01"))

    # 5. Tính toán trường Freshness: age_days (Mục 3 Rubric & Bước 4 Guide)
    # Đảm bảo run_date cũng ở dạng Timestamp để làm phép trừ
    run_timestamp = pd.Timestamp(run_date).tz_localize(None)
    df["published_datetime"] = df["published_datetime"].dt.tz_localize(None)
    
    df["age_days"] = (run_timestamp - df["published_datetime"]).dt.days

    # 6. Xây dựng các cột helper phục vụ tính toán và hiển thị báo cáo
    # Nối mảng tác giả và mảng danh mục thành chuỗi văn bản cách nhau bằng dấu phẩy
    df["authors_joined"] = df["authors"].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))
    df["categories_joined"] = df["categories"].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))
    
    # Tính toán số lượng ký tự của trường summary để phục vụ khâu Data Quality Check ở bước sau
    df["summary_chars"] = df["summary"].str.len()

    # 7. Thiết kế trường lõi TEXT_FOR_EMBEDDING (Yêu cầu cốt lõi Mục 3 Rubric)
    # Định dạng này giúp mô hình Embedding nắm bắt được toàn bộ ngữ cảnh từ tiêu đề, tác giả tới nội dung
    df["text_for_embedding"] = (
        "Title: " + df["title"] + "\n" +
        "Authors: " + df["authors_joined"] + "\n" +
        "Categories: " + df["categories_joined"] + "\n" +
        "Summary: " + df["summary"]
    )

    # 8. Loại bỏ trùng lặp dữ liệu (Drop duplicates) dựa trên mã định danh paper_id (DOI)
    total_before = len(df)
    df = df.drop_duplicates(subset=["paper_id"], keep="first")
    total_after = len(df)
    
    if total_before > total_after:
        print(f"[Cleaning] Đã phát hiện và loại bỏ {total_before - total_after} dòng trùng lặp dựa trên paper_id.")

    # 9. Sắp xếp lại DataFrame theo thứ tự ngày xuất bản mới nhất lên đầu tiên
    df = df.sort_values(by="published_datetime", ascending=False).reset_index(drop=True)

    print(f"[Cleaning] Quy trình làm sạch hoàn tất. Giữ lại {len(df)} bản ghi hợp lệ sẵn sàng đưa vào VectorDB.")
    return df