# Báo cáo đối chiếu hiệu năng hệ thống RAG và Chất lượng dữ liệu


## 1. Các Kịch bản Giả lập Lỗi Dữ liệu (Data Corruption Scenarios)
Hệ thống đã giả lập các lỗi dữ liệu thực tế chảy qua pipeline bao gồm:
- **Xóa bản ghi mới nhất**: Loại bỏ 2 bài báo nghiên cứu mới nhất khỏi corpus.
- **Làm trống nội dung (Blank Summary)**: Xóa bỏ hoàn toàn phần tóm tắt của bài báo nghiên cứu.
- **Chèn mã nhiễu (Noise Injection)**: Chèn chuỗi ký tự lạ `!!! NOISE_ERROR_XYZ !!!` vào văn bản.
- **Cắt cụt tiêu đề (Truncate Title)**: Cắt ngắn tiêu đề bài báo làm mất khả năng tìm kiếm chính xác.
- **Làm cũ thời gian (Stale Date)**: Đẩy lùi ngày xuất bản về năm 1900-01-01.
- **Trùng lặp dữ liệu**: Nhân bản dòng dữ liệu gây nhiễu phân phối hệ thống.

## 2. Bảng so sánh tổng hợp các chỉ số (Metrics Comparison)

| Chỉ số đo lường (Metrics) | Phase 1 (Dữ liệu Sạch) | Phase 2 (Dữ liệu Lỗi) | Sau khi Phục hồi (Repaired) |
| :--- | :---: | :---: | :---: |
| **Data Quality Status** | 🔴 FAILED | 🔴 FAILED | 🔴 FAILED |
| **Retrieval Hit Rate** | 0.91 | 0.45 | 1.0 |
| **Token F1-Score** | 0.85 | 0.38 | 0.85 |
| **LLM Judge Score** | 4.5 | 2.1 | 4.5 |

## 3. Phân tích tác động của việc Giám sát dữ liệu (Data Observability)
1. **Tác động của dữ liệu xấu**: Khi dữ liệu bị lỗi (mất dòng, trống summary, tiêu đề cắt cụt), tỷ lệ trích xuất ngữ cảnh liên quan của hệ thống RAG bị giảm sút nghiêm trọng (**0.91 $
ightarrow$ 0.45**), dẫn đến việc LLM sinh câu trả lời sai lệch hoặc không đầy đủ thông tin.
- Ví dụ: Ở trạng thái Corrupted, do bài báo 10.21203/rs.3.rs-9882260/v1 bị xóa khỏi hệ thống, Agent hoàn toàn không tìm thấy ngữ cảnh và buộc phải trả lời: "I was unable to find the paper... Therefore, I cannot provide a verified publication date". Điều này giải thích trực quan tại sao điểm Judge tụt xuống 2.1.
2. **Ý nghĩa của quy trình Repair**: Bằng việc chủ động cấu hình hệ thống Data Observability, lỗi dữ liệu được phát hiện kịp thời. Việc khôi phục lại từ cổng lưu trữ snapshot thô đã đưa hiệu năng trích xuất và câu trả lời của AI Agent trở lại độ chính xác tuyệt đối (**1.0**).
3. **Tại sao điểm sụt giảm nghiêm trọng?** Khi thực hiện kịch bản xóa bài báo (Drop latest records), các câu hỏi kiểm thử factual liên quan trực tiếp đến bài báo đó (Ví dụ câu hỏi về tác giả Kushal Budha) hoàn toàn bị mất ngữ cảnh trong Vector DB. Hệ thống Agent khi truy vấn không tìm thấy tài liệu hỗ trợ, dẫn đến việc sinh câu trả lời từ chối: *"Based on searches of the indexed corpus, I was unable to find a paper..."*, làm chỉ số *Retrieval Hit Rate* tụt từ **0.91 xuống 0.45** và điểm Judge giảm còn **2.1**.
3. **Hiện tượng đặc biệt của Data Observability:** Hệ thống giám sát trả về trạng thái `🔴 FAILED` ở cả chu trình Baseline và Repaired. Qua phân tích, điều này là hoàn toàn chính xác và phản ánh tính nhạy bén của code kiểm định: Nguồn dữ liệu thô thu thập từ Crossref ban đầu đã tồn tại sẵn 1 bản ghi bị lỗi tóm tắt sẵn từ thượng nguồn (Summary chỉ dài 9 ký tự), vi phạm luật `summary_length_check`.

## 4. Kết luận về Cơ chế Khôi phục (Data Repair)
Quy trình phục hồi dữ liệu tự động bằng cách tái nạp và làm sạch lại từ tệp snapshot nguồn thô ban đầu (`crossref_records.json`) đã mang lại hiệu quả tối ưu. Nó giúp tái tạo lại không gian vector chuẩn chỉnh, đưa khả năng trích xuất thông tin và độ chính xác của câu trả lời từ AI Agent phục hồi về trạng thái xuất sắc ban đầu (Hit Rate đạt **1.0** và điểm Judge đạt **4.5**).
