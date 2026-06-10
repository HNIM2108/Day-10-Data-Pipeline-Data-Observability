# test_corruption.py
from datetime import datetime
from core.config import load_settings
from ingestion.crossref import load_raw_records
from ingestion.cleaning import build_clean_dataframe
from ingestion.corruption import corrupt_clean_dataframe

def test():
    print("=== BẮT ĐẦU TEST FLOW: DATA CORRUPTION ===")
    settings = load_settings()
    
    # Load lại dữ liệu thô và làm sạch giống Phase 1
    raw_records = load_raw_records(settings.paths.raw_records_json)
    df_clean = build_clean_dataframe(raw_records, datetime.now())
    
    # Tiến hành gọi hàm làm lỗi dữ liệu
    df_corrupted = corrupt_clean_dataframe(df_clean, settings.paths.corruption_log)
    
    print("\n--- ĐỐI CHIẾU SAU KHI CORRUPT ---")
    print(f"Kích thước DataFrame lỗi: {df_corrupted.shape}")
    print(f"Số lượng dòng trống summary: {(df_corrupted['summary'] == '').sum()}")
    print(f"Số lượng dòng có published là 1900-01-01: {(df_corrupted['published'] == '1900-01-01').sum()}")

if __name__ == "__main__":
    test()