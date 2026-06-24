from fastapi import FastAPI, File, UploadFile, HTTPException, status

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

def validate_resume(file: UploadFile) -> None:
    """Validates the uploaded file type and size."""
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only PDF files are allowed."
        )
    
    # Note: Checking size via headers is fast, but can be spoofed.
    # A safer approach if headers are missing is checking len(bytes) during read.
    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the 5MB limit."
        )
    if file.size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty."
        )