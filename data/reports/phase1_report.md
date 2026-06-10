# Báo cáo kết quả kiểm soát chất lượng dữ liệu - Phase 1 Baseline

## 1. Thông tin chung
- **Thời gian thực thi**: 2026-06-10 16:12:46
- **Từ khóa tìm kiếm**: `agentic retrieval augmented generation large language model`
- **Tổng số bản ghi xử lý**: 24 dòng

## 2. Kết quả kiểm định chất lượng (Data Quality Report)
- **Trạng thái tổng thể**: 🔴 FAILED
- **Chi tiết các hạng mục**:
  - Kiểm tra số lượng dòng dữ liệu: PASSED
  - Kiểm tra mã ID tồn tại: PASSED
  - Kiểm tra mã ID duy nhất: PASSED
  - Kiểm tra tiêu đề trống: PASSED
  - Kiểm tra độ dài tóm tắt văn bản: FAILED (1 rows have too short or corrupted summary)

## 3. Kết quả giám sát độ tươi mới (Data Freshness Monitor)
- **Đạt chuẩn Freshness**: True
- **Ngày xuất bản mới nhất**: 2026-06-02
- **Ngày xuất bản cũ nhất**: 2025-12-19
- **Số dòng dữ liệu lỗi thời (Stale)**: 0 / 24

## 4. Chỉ số hiệu năng hệ thống RAG dự kiến
- **Retrieval Hit Rate**: 0.91
- **Token F1-Score**: 0.85
- **LLM Judge Accuracy**: 0.9
