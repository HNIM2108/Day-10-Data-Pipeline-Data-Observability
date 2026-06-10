from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.config import Settings


@dataclass(frozen=True)
class PaperRecord:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    categories: list[str]
    primary_category: str
    published: str
    updated: str
    abs_url: str
    pdf_url: str
    comment: str


def parse_crossref_payload(payload: dict) -> list[PaperRecord]:
    """Parse Crossref payload thành danh sách PaperRecord."""
    records = []
    
    # Kiểm tra tính hợp lệ của cấu trúc JSON trả về từ Crossref API
    if not payload or "message" not in payload or "items" not in payload["message"]:
        return records
        
    items = payload["message"]["items"]
    
    for item in items:
        try:
            # 1. Trích xuất paper_id (Thường dùng DOI làm ID duy nhất cho bài báo học thuật)
            paper_id = item.get("DOI", "").strip()
            if not paper_id:
                continue  # Bỏ qua nếu không có ID định danh
                
            # 2. Trích xuất và chuẩn hóa Title (Crossref trả về một list các string)
            titles = item.get("title", [])
            title = titles[0].strip() if titles else ""
            
            # 3. Trích xuất Summary/Abstract (Nếu không có, để chuỗi rỗng)
            summary = item.get("abstract", "").strip()
            
            # 4. Trích xuất danh sách Authors thành mảng string tên đầy đủ
            authors_list = item.get("author", [])
            authors = []
            for author in authors_list:
                given = author.get("given", "").strip()
                family = author.get("family", "").strip()
                full_name = f"{given} {family}".strip() if given and family else (given or family or "")
                if full_name:
                    authors.append(full_name)
                    
            # 5. Trích xuất Categories (Dựa vào trường subject của Crossref)
            categories = [cat.strip() for cat in item.get("subject", []) if cat.strip()]
            primary_category = categories[0] if categories else "Unknown"
            
            # 6. Trích xuất và chuẩn hóa ngày xuất bản (published)
            # Thường ưu tiên lấy published-print hoặc published-online, nếu không có lấy created
            pub_date_parts = item.get("published-print", item.get("published-online", item.get("created", {})))
            date_parts = pub_date_parts.get("date-parts", [[]])[0]
            
            # Khởi tạo chuỗi ISO mặc định YYYY-MM-DD
            published = "1970-01-01"
            if len(date_parts) >= 1:
                year = date_parts[0]
                month = date_parts[1] if len(date_parts) >= 2 else 1
                day = date_parts[2] if len(date_parts) >= 3 else 1
                published = f"{year:04d}-{month:02d}-{day:02d}"
                
            # Trường updated tạm thời đồng bộ theo published nếu không có mảng riêng biệt
            updated = published
            
            # 7. Trích xuất các liên kết URL
            abs_url = item.get("URL", f"https://doi.org/{paper_id}")
            
            # Tìm link PDF trong mảng link của Crossref
            pdf_url = ""
            links = item.get("link", [])
            for link in links:
                if link.get("content-type") == "application/pdf":
                    pdf_url = link.get("URL", "")
                    break
            if not pdf_url and links:
                pdf_url = links[0].get("URL", "")
                
            comment = str(item.get("container-title", [""])[0])  # Tên tạp chí/hội nghị lưu vào comment
            
            # Ràng buộc chất lượng cơ bản ở tầng ingestion: Bỏ bản ghi nếu trống cả title lẫn summary
            if not title and not summary:
                continue
                
            # Tạo đối tượng PaperRecord
            record = PaperRecord(
                paper_id=paper_id,
                title=title,
                summary=summary,
                authors=authors,
                categories=categories,
                primary_category=primary_category,
                published=published,
                updated=updated,
                abs_url=abs_url,
                pdf_url=pdf_url,
                comment=comment
            )
            records.append(record)
            
        except Exception:
            # Bỏ qua các dòng bị lỗi cấu trúc cục bộ để pipeline chạy liên tục ổn định
            continue
            
    return records


import json
import time
import requests
from pathlib import Path
from core.config import Settings


def fetch_source_records(settings: Settings) -> list[PaperRecord]:
    """Gọi Crossref API, cài đặt cơ chế retry cho lỗi 429/503, lưu dữ liệu thô và trả về danh sách PaperRecord."""
    # 1. Khởi tạo tham số truy vấn từ Settings
    # Thường Crossref sử dụng tham số 'query' để tìm kiếm chung và 'rows' để giới hạn số lượng trả về
    params = {
        "query": settings.source_query,
        "rows": settings.max_results
    }
    
    # Nếu cấu hình hệ thống có bộ lọc bổ sung (filter), nạp vào tham số API
    if hasattr(settings, "source_filter") and settings.source_filter:
        params["filter"] = settings.source_filter

    url = "https://api.crossref.org/works"
    
    # 2. Cài đặt cơ chế Retry thủ công chống nghẽn hệ thống (Mục 2 Rubric)
    max_retries = 5
    backoff_factor = 2
    response_json = None
    
    for attempt in range(max_retries):
        try:
            # Gửi request kèm theo một User-Agent lịch sự theo khuyến nghị của Crossref API
            headers = {"User-Agent": "DataPipelineObservabilityLab/1.0 (mailto:student@vinuni.edu.vn)"}
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            # Nếu gặp mã lỗi 429 (Too Many Requests) hoặc 503 (Service Unavailable)
            if response.status_code in [429, 503]:
                sleep_time = backoff_factor ** attempt
                print(f"[Warning] API trả về mã lỗi {response.status_code}. Đang thử lại lần {attempt + 1}/{max_retries} sau {sleep_time} giây...")
                time.sleep(sleep_time)
                continue
                
            # Đảm bảo quăng lỗi nếu gặp các mã trạng thái HTTP lỗi khác (ví dụ: 400, 500)
            response.raise_for_status()
            response_json = response.json()
            break  # Thành công, thoát khỏi vòng lặp retry
            
        except requests.RequestException as e:
            if attempt == max_retries - 1:
                print(f"[Error] Đã thử tối đa {max_retries} lần nhưng gọi API vẫn thất bại: {e}")
                raise e
            sleep_time = backoff_factor ** attempt
            time.sleep(sleep_time)

    if not response_json:
        return []

    # 3. Tạo thư mục chứa dữ liệu thô nếu chưa tồn tại
    raw_api_path = Path(settings.paths.raw_api_response)
    raw_records_path = Path(settings.paths.raw_records_json)
    
    raw_api_path.parent.mkdir(parents=True, exist_ok=True)
    raw_records_path.parent.mkdir(parents=True, exist_ok=True)

    # 4. Ghi dữ liệu phản hồi gốc (Raw API response) từ mạng xuống đĩa
    with open(raw_api_path, "w", encoding="utf-8") as f:
        json.dump(response_json, f, ensure_ascii=False, indent=4)
    print(f"[Ingestion] Đã lưu phản hồi thô từ API tại: {raw_api_path}")

    # 5. Parse dữ liệu payload thành danh sách các đối tượng PaperRecord
    records = parse_crossref_payload(response_json)

    # 6. Chuyển đổi danh sách PaperRecord thành mảng JSON để lưu trữ snapshot bản ghi thô
    records_serialized = []
    for r in records:
        # Chuyển đổi thuộc tính của frozen dataclass thành dict để dễ ghi JSON
        records_serialized.append(r.__dict__)

    with open(raw_records_path, "w", encoding="utf-8") as f:
        json.dump(records_serialized, f, ensure_ascii=False, indent=4)
    print(f"[Ingestion] Đã lưu danh sách {len(records)} bản ghi thô đã parse tại: {raw_records_path}")

    return records



def load_raw_records(path: Path) -> list[PaperRecord]:
    """Đọc tệp JSON snapshot bản ghi thô và chuyển đổi ngược lại thành danh sách đối tượng PaperRecord."""
    records = []
    path = Path(path)
    
    if not path.exists():
        print(f"[Warning] Tệp snapshot không tồn tại tại đường dẫn: {path}")
        return records

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    for item in data:
        # Ánh xạ ngược dữ liệu dict từ file thành đối tượng Class PaperRecord hoàn chỉnh
        record = PaperRecord(
            paper_id=item.get("paper_id", ""),
            title=item.get("title", ""),
            summary=item.get("summary", ""),
            authors=item.get("authors", []),
            categories=item.get("categories", []),
            primary_category=item.get("primary_category", "Unknown"),
            published=item.get("published", ""),
            updated=item.get("updated", ""),
            abs_url=item.get("abs_url", ""),
            pdf_url=item.get("pdf_url", ""),
            comment=item.get("comment", "")
        )
        records.append(record)
        
    print(f"[Ingestion] Đã khôi phục thành công {len(records)} bản ghi từ snapshot: {path}")
    return records


# def load_raw_records(path: Path) -> list[PaperRecord]:
#     """TODO(student): doc JSON snapshot va map thanh `PaperRecord`."""
#     raise NotImplementedError("Student task: implement raw record loading.")
