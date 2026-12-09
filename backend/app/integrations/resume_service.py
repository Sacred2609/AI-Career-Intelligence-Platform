import os
import uuid
from abc import ABC, abstractmethod
from fastapi import HTTPException, UploadFile, status
from app.core.config import get_settings

settings = get_settings()


class ResumeStorageInterface(ABC):
    @abstractmethod
    async def save_resume(self, student_id: str, file: UploadFile) -> str:
        pass


class LocalResumeStorageHook(ResumeStorageInterface):
    """Phase 1 hook: Validates PDF type & size and stores file safely."""

    ALLOWED_CONTENT_TYPES = {"application/pdf"}

    async def save_resume(self, student_id: str, file: UploadFile) -> str:
        if file.content_type not in self.ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are supported for resume upload.",
            )

        content = await file.read()
        max_bytes = settings.MAX_RESUME_SIZE_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Resume file exceeds maximum size of {settings.MAX_RESUME_SIZE_MB} MB.",
            )

        if not content.startswith(b"%PDF"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file signature.",
            )

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        safe_filename = f"{student_id}_{uuid.uuid4().hex}.pdf"
        dest_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
        with open(dest_path, "wb") as f:
            f.write(content)
        return dest_path
