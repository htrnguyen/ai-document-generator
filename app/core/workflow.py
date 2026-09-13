from concurrent.futures import ThreadPoolExecutor, as_completed
import traceback
import io
import os
from app.models.state import global_state
from app.services.ai_service import AIService
from app.services.pdf_service import PDFService
from app.services.storage_service import StorageService

class DocumentGenerationWorkflow:
    @staticmethod
    def run(api_key: str, num_files: int, model: str = None):
        """Background task to sequence the generator calls."""
        global_state.start_generation(num_files)
        
        try:
            ai_service = AIService(api_key=api_key, model=model)

            # ponytail: cap concurrency at 4; raise only when Groq quota permits.
            workers = min(num_files, max(1, min(4, int(os.getenv("GENERATION_WORKERS", "2")))))
            global_state.add_message(f"Generating {num_files} documents with {workers} parallel requests...")

            def create_document(index):
                _, base_filename, content = ai_service.generate_single_document_content()
                with io.BytesIO() as pdf_buffer:
                    if not PDFService.create_pdf(pdf_buffer, content):
                        raise RuntimeError("PDF writing failed internally")
                    return index, base_filename, pdf_buffer.getvalue()

            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    executor.submit(create_document, i): i
                    for i in range(1, num_files + 1)
                }
                for future in as_completed(futures):
                    i = futures[future]
                    try:
                        _, base_filename, pdf_bytes = future.result()
                        global_state.increment_completed(f"{base_filename}.pdf", pdf_bytes)
                        global_state.add_message(f"[{i}] Created: {base_filename}.pdf")
                    except Exception as e:
                        traceback.print_exc()
                        global_state.increment_failed()
                        global_state.add_message(f"[{i}] Failed: {str(e)[:100]}")

            # Upload phase if at least one file succeeded
            status = global_state.get_public_status()
            if status["completed"] > 0:
                global_state.add_message(f"Zipping {status['completed']} files in memory...")
                
                try:
                    pdf_data = global_state.get_and_clear_pdf_data()
                    download_url = StorageService.upload_pdfs_as_zip(pdf_data)
                    global_state.set_download_url(download_url)
                    global_state.add_message(f"Upload successful! Direct URL: {download_url}")
                except Exception as upload_err:
                    global_state.add_message(f"Upload logic failed: {str(upload_err)}")

        except Exception as e:
            traceback.print_exc()
            err_str = str(e)
            if "401" in err_str or "Wrong API Key" in err_str:
                global_state.add_message("Lỗi: API Key không hợp lệ hoặc đã hết hạn.")
            else:
                global_state.add_message(f"Lỗi khởi tạo hệ thống: {err_str[:80]}")
        finally:
            global_state.stop_generation()
            global_state.add_message("Process finished.")
