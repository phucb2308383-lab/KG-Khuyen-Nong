# Đồ thị tri thức khuyến nông từ phụ đề video YouTube

Niên luận ngành Khoa học máy tính, Đại học Cần Thơ.
Sinh viên: Lê Minh Phúc (B2308383). GVHD: TS. Lưu Tiến Đạo.

Trích xuất thực thể và quan hệ bằng từ điển và luật (không dùng LLM).

## Yêu cầu
- Python 3.9 trở lên, Git
- Neo4j (Neo4j Desktop), chỉ cần khi muốn nạp đồ thị vào Neo4j

## Cài đặt (Windows)
    git clone https://github.com/phucb2308383-lab/KG-Khuyen-Nong.git
    cd KG-Khuyen-Nong
    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

Trên Linux/macOS: dùng `python3` thay `py`, kích hoạt bằng `source .venv/bin/activate`.

## Chạy nhanh (dùng kg.json có sẵn)
    python app.py

Mở http://127.0.0.1:8000

## Xây lại đồ thị
    python build_kg.py

Phụ đề đã lưu trong `phu_de.json`; video chưa có trong tệp này sẽ được tải từ YouTube (cần mạng).

Thêm video: `python build_kg.py --add <link>`

## Nạp vào Neo4j (tùy chọn)
1. Tạo và khởi động một database trong Neo4j Desktop.
2. Sao chép `.env.example` thành `.env`, điền mật khẩu của database.
3. Chạy `python build_kg.py --neo4j` (chương trình hỏi trước khi xóa dữ liệu cũ).

## Kiểm thử và đánh giá
    python test_extraction.py
    python evaluate.py

## Các tệp chính
| Tệp | Vai trò |
|---|---|
| build_kg.py | Tải phụ đề, xây đồ thị, nạp Neo4j |
| extractor.py, lexicon.py | Luật trích xuất và từ điển |
| qa.py | Hỏi đáp bằng luật |
| app.py, index.html | Giao diện web |
| doi_chieu.py, tai_lieu.json | Đối chiếu tài liệu |
| evaluate.py, questions.json, reviews.json | Đánh giá |

Lưu ý: đồ thị không dùng để khuyến cáo phun thuốc thực tế.
