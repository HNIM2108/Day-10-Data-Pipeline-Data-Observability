# test_ingestion.py
from core.config import load_settings
from ingestion.crossref import fetch_source_records, load_raw_records

def test():
    print("=== BẮT ĐẦU TEST STEP 1: INGESTION ===")
    
    # 1. Khởi tạo settings hệ thống để lấy các path mặc định
    settings = load_settings()

    # Bổ sung vào ngay sau đoạn: settings = load_settings()
    print("\n--- KIỂM TRA CẤU HÌNH LLM PROVIDER ---")
    print(f" - Provider hiện tại: {settings.llm_provider}")
    print(f" - Model đang sử dụng: {settings.model_name}")
    print(f" - Custom Base URL: {settings.custom_llm_base_url}")
    print(f" - API Key (4 ký tự đầu): {settings.custom_llm_api_key[:4] if settings.custom_llm_api_key else 'None'}")
    
    # 2. Chạy thử hàm fetch dữ liệu từ API Crossref
    try:
        print(f"\n[1] Đang gọi API với query: '{settings.source_query}'...")
        records = fetch_source_records(settings)
        
        print("\n--- KẾT QUẢ ---")
        print(f"Tổng số bản ghi thu thập được: {len(records)}")
        
        if len(records) > 0:
            sample = records[0]
            print(f"Mẫu bản ghi đầu tiên:")
            print(f" - ID (DOI): {sample.paper_id}")
            print(f" - Tiêu đề: {sample.title}")
            print(f" - Tác giả: {sample.authors}")
            print(f" - Danh mục: {sample.categories}")
            print(f" - Ngày xuất bản: {sample.published}")
            print(f" - Độ dài tóm tắt: {len(sample.summary) if sample.summary else 0} ký tự")
            
    except Exception as e:
        print(f"\n[LỖI] Có lỗi xảy ra khi fetch API: {e}")
        import traceback
        traceback.print_exc()

    # 3. Chạy thử hàm load ngược từ file snapshot vừa lưu xem có lỗi map đối tượng không
    try:
        print(f"\n[2] Đang kiểm tra hàm load dữ liệu từ ổ đĩa...")
        loaded_records = load_raw_records(settings.paths.raw_records_json)
        print(f"Khôi phục thành công: {len(loaded_records)} bản ghi từ file JSON.")
    except Exception as e:
        print(f"\n[LỖI] Có lỗi xảy ra khi load file snapshot: {e}")

    # Đoạn test bổ sung cho khâu Cleaning (Thêm vào cuối hàm test() của file test_ingestion.py)
    try:
        from datetime import datetime
        from ingestion.cleaning import build_clean_dataframe
        
        print("\n=== TIẾP TỤC TEST STEP 2: CLEANING ===")
        run_date = datetime.now()
        
        # Truyền danh sách records thu được từ bước 1 vào bước 2
        df_clean = build_clean_dataframe(records, run_date)
        
        print("\n--- KẾT QUẢ DATAFRAME SẠCH ---")
        print(f"Kích thước bảng DataFrame: {df_clean.shape}")
        print("Các cột hiện có trong bảng:")
        print(list(df_clean.columns))
        
        # Kiểm tra thử một vài dòng xem các cột tính toán có chuẩn không
        if not df_clean.empty:
            print("\nDòng dữ liệu đầu tiên sau làm sạch:")
            print(f" - age_days (Tuổi tài liệu): {df_clean['age_days'].iloc[0]} ngày")
            print(f" - summary_chars (Số ký tự): {df_clean['summary_chars'].iloc[0]}")
            print(f"\n - text_for_embedding mẫu:\n{df_clean['text_for_embedding'].iloc[0][:300]}...")
            
    except Exception as e:
        print(f"\n[LỖI] Khâu làm sạch dữ liệu bị crash: {e}")

    
    # Đoạn test bổ sung cho khâu Test Set Generation (Thêm vào cuối hàm test())
    try:
        from evaluation.testset import build_test_set
        
        print("\n=== TIẾP TỤC TEST STEP 3: TEST SET GENERATION ===")
        # Lấy đường dẫn file từ settings
        testset_path = settings.paths.eval_testset
        
        # Chạy hàm sinh bộ test câu hỏi
        t_set = build_test_set(df_clean, testset_path)
        
        print("\n--- KẾT QUẢ BỘ CÂU HỎI KIỂM THỬ ---")
        print(f"Tổng số câu hỏi được sinh ra: {len(t_set)}")
        if len(t_set) > 0:
            q_sample = t_set[0]
            print("Mẫu cấu trúc câu hỏi đầu tiên:")
            print(f" - ID: {q_sample['id']}")
            print(f" - Type: {q_sample['question_type']}")
            print(f" - Question: {q_sample['question']}")
            print(f" - Ground Truth: {q_sample['ground_truth']}")
            print(f" - Ground Truth Doc IDs: {q_sample['ground_truth_doc_ids']}")
            
    except Exception as e:
        print(f"\n[LỖI] Khâu sinh bộ test set bị sập: {e}")
        

    # Đoạn test bổ sung cho khâu Data Observability (Thêm vào cuối hàm test() của file test_ingestion.py)
    try:
        from observability.quality import run_data_quality_checks, build_freshness_report
        
        print("\n=== TIẾP TỤC TEST STEP 5: DATA OBSERVABILITY ===")
        
        # 1. Chạy thử Data Quality Check
        quality_res = run_data_quality_checks(df_clean, settings, "baseline_quality_test")
        print("\n--- KẾT QUẢ KIỂM TRA CHẤT LƯỢNG ---")
        print(f"Tổng kết thành công: {quality_res['success']}")
        for check_name, status in quality_res['checks'].items():
            print(f" - {check_name}: {status}")
            
        # 2. Chạy thử Freshness Monitoring
        freshness_path = settings.paths.freshness_report
        freshness_res = build_freshness_report(df_clean, settings, freshness_path)
        print("\n--- KẾT QUẢ GIÁM SÁT ĐỘ TƯƠI MỚI ---")
        print(f" - Tài liệu mới nhất: {freshness_res['latest_published']}")
        print(f" - Tài liệu cũ nhất: {freshness_res['oldest_published']}")
        print(f" - Số dòng bị quá hạn (Stale): {freshness_res['stale_rows']}/{freshness_res['total_rows']}")
        print(f" - Đạt chuẩn Freshness: {freshness_res['is_fresh']}")
        
    except Exception as e:
        print(f"\n[LỖI] Khâu kiểm tra chất lượng dữ liệu bị sập: {e}")

if __name__ == "__main__":
    test()