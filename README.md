---
title: Groq PDF Gen
emoji: 🚀
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
---

# Groq PDF Generator 🚀

**Groq PDF Generator** tự động chọn chủ đề hữu ích, tạo nội dung bằng Groq và xuất hàng loạt tài liệu PDF. Model mặc định là `openai/gpt-oss-20b`; có thể đổi bằng biến môi trường `GROQ_MODEL`.

Tốc độ mặc định dùng 2 request song song và tối đa 1.200 token mỗi tài liệu để nằm trong free-tier 8K TPM. Có thể chỉnh bằng `GENERATION_WORKERS` (1-4) và `DOCUMENT_MAX_TOKENS`.

---

## 🌟 Tính Năng Nổi Bật

- **Sinh Ý Tưởng Ngẫu Nhiên**: Groq AI tự chọn các chủ đề cụ thể, hữu ích và tạo nội dung ở ngôn ngữ phù hợp.
- **Model theo tài khoản**: Backend tự chọn model ưu tiên đang khả dụng, tránh phụ thuộc vào model đã bị gỡ.
- **Trình Bày Tự Động (PDF)**: Sử dụng thư viện `ReportLab` và phông chữ tùy chỉnh (`SVN-Arial`) để dàn trang tự động 100% PDF tiếng Việt không bị lỗi font hay bố cục.
- **Xử Lý Hàng Loạt (Batch Processing)**: Tạo tối đa 5 file PDF mỗi lượt và đóng gói thành một tệp `.zip`.
- **Quyền Riêng Tư Tuyệt Đối**: 
  - API Key chỉ sử dụng tạm thời trên RAM để xử lý, không bao giờ sao lưu hay lưu vết (Logs).
  - Tệp tải xuống (ZIP) được truyền tải trung gian và thiết lập tự hủy qua `tmpfiles.org`.
- **Giao Diện Thanh Lịch**: Thiết kế UI mang cảm hứng macOS tinh gọn, tích hợp đầy đủ Modal Hướng dẫn và Chính sách. 

---

## 🛠️ Trải Nghiệm & Cài Đặt

### 1. Triển Khai Trực Tiếp Lên Hugging Face Spaces (Khuyên Dùng)

Dự án đã được tích hợp sẵn 100% tài nguyên (`Dockerfile` & `requirements.txt`) để máy chủ Hugging Face có thể Build và Chạy ngay lập tức:
1. Tạo một tài khoản Hugging Face, tạo không gian mới (New Space) dạng **Docker Blank**.
2. **Setup Github Actions**: Cấp mã **Hugging Face Access Token** (quyền Write) và đính kèm vào Secrets (`HF_TOKEN`) của GitHub này.
3. Kịch bản `.github/workflows/deploy-hf.yml` sẽ thực thi, kéo bản cập nhật lên Space liên tục mỗi khi có Push.

### 2. Cài Đặt và Chạy Tại Máy Tính (Local)

**Yêu cầu môi trường:** Python 3.10+

1. **Clone mã nguồn:**
   ```bash
   git clone https://github.com/htrnguyen/cerebras-pdf-gen.git
   cd cerebras-pdf-gen
   ```
2. **Cài đặt thư viện:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Chạy Server Backend:**
   ```bash
   python main.py
   # Hệ thống sẽ khởi chạy tại: http://localhost:8000
   ```

---

## 🏛️ Kiến Trúc Mã Nguồn (Clean OOP Architecture)

Ứng dụng chia làm Backend và Website Tĩnh:
- `main.py`: Entrypoint của ứng dụng. Cung cấp API Router FastAPI cực nhẹ.
- `app/api/endpoints.py`: Xử lý HTTP Request để khởi chạy đa luồng Background Tasks.
- `app/core/workflow.py`: Bộ điều hướng chính (Orchestrator).
- `app/services/...`: Tầng dịch vụ chuyên biệt (Generation, PDF ReportLab, ZIP Storage, Fallback Prompts).
- `app/models/state.py`: Global State - quản lý tiến trình (0-100%).
- `static/`: Frontend tĩnh, giao diện siêu tốc với CSS Tailwind nhúng trực tiếp.

---

## 📜 Giấy Phép & Tuyên Bố Trách Nhiệm

Dự án này là một công cụ giúp tạo nội dung dựa trên AI tạo sinh:
- **Tác giả không chịu trách nhiệm:** Với độ chính xác, bản quyền, hoặc lỗi kiến thức (hallucinations) có trong các File PDF được hệ thống sinh ra. Mọi tác vụ sử dụng dữ liệu phụ thuộc vào quyết định của phía người dùng cuối. 
- Giấy phép Mã Nguồn: **MIT License**. Bạn được tự do phân phối, tùy biến nhưng cần giữ lại bản quyền khai sinh.
