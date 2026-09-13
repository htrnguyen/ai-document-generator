import logging

from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import JSONResponse
from groq import APIConnectionError, APIStatusError

from app.models.state import global_state
from app.core.workflow import DocumentGenerationWorkflow

router = APIRouter()
logger = logging.getLogger(__name__)


def _groq_error_response(exc, model=None):
    if isinstance(exc, APIStatusError):
        status = exc.status_code
        error = exc.body.get("error", {}) if isinstance(exc.body, dict) else {}
        code = error.get("code") if isinstance(error, dict) else None
        detail = error.get("message") if isinstance(error, dict) else None
        logger.warning(
            "Groq request failed: model=%s status=%s code=%s message=%s request_id=%s",
            model,
            status,
            code,
            detail,
            getattr(exc, "request_id", None),
        )
        messages = {
            401: "Groq từ chối API key (401 invalid_api_key).",
            403: "API key hợp lệ nhưng không có quyền dùng model đã chọn (403).",
            429: "Groq đã chạm rate limit (429). Hãy chờ rồi thử lại.",
        }
        message = messages.get(
            status, f"Groq API lỗi HTTP {status} ({code or type(exc).__name__})."
        )
    elif isinstance(exc, APIConnectionError):
        logger.warning("Groq connection failed: type=%s", type(exc).__name__)
        message = "Không thể kết nối tới Groq. Hãy thử lại."
    else:
        logger.exception("Unexpected Groq error: type=%s", type(exc).__name__)
        message = "Không thể gọi Groq API."
    return JSONResponse({"status": "error", "message": message})


@router.post("/api/start")
def start_generation(data: dict, background_tasks: BackgroundTasks):
    if global_state.is_currently_running:
        return JSONResponse(
            {"status": "error", "message": "A generation process is already running."}
        )

    api_key = data.get("api_key")
    num_files = int(data.get("num_files", 1))

    if not (1 <= num_files <= 5):
        return JSONResponse(
            {
                "status": "error",
                "message": "File count must be between 1 and 5 to respect API rate limits.",
            }
        )

    if not api_key:
        return JSONResponse({"status": "error", "message": "API Key is required."})

    from app.services.ai_service import AIService
    try:
        models = AIService.list_models(api_key)
        if not models:
            return JSONResponse(
                {"status": "error", "message": "Groq không trả về model tạo text phù hợp."}
            )
        model = models[0]
    except Exception as exc:
        return _groq_error_response(exc)

    background_tasks.add_task(DocumentGenerationWorkflow.run, api_key, num_files, model)
    return JSONResponse({"status": "success", "message": "Generation started."})


@router.head("/api/status")
@router.get("/api/status")
def get_status():
    return JSONResponse(global_state.get_public_status())


@router.post("/api/reset")
def reset_status():
    if not global_state.is_currently_running:
        global_state.reset()
    return JSONResponse({"status": "success", "message": "State reset."})
