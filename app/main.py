import json
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.services import pdf_service, ai_service
from app import schemas
from app.helpers import pdf_validate

app = FastAPI(
    title="JD Analyzer API Engine", 
    description="High-speed ATS optimization simulation API backend."
)

# Enable CORS for easy cross-origin integrations (e.g., local development or direct frontend hosting)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/api/v1/analyze", response_model=schemas.StandardResponse)
async def analyze_endpoint(
    resume: UploadFile = File(...),
    jd_text: str = Form(...)
):
    pdf_validate.validate_resume(resume)
    
    if not jd_text.strip() or len(jd_text.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Job description text is too short or empty."
        )
    
    file_bytes = await resume.read()
    # Double-check byte length if file.size wasn't provided by the client
    if len(file_bytes) > pdf_validate.MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds 5MB.")

    resume_text = pdf_service.extract_text_from_pdf(file_bytes)
    if not resume_text.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Could not extract readable text from the PDF.")
    
    result = await ai_service.analyze_single_jd(resume_text=resume_text, jd_text=jd_text)
    return schemas.StandardResponse(status="success", data=result)


@app.post("/api/v1/bulk-analyze", response_model=schemas.BulkResponse)
async def bulk_analyze_endpoint(
    resume: UploadFile = File(...),
    jds_json: str = Form(..., description="A serialized JSON string containing an array of 2 to 5 strings representing JDs.")
):
    pdf_validate.validate_resume(resume)

    # Parse and validate the JSON structure
    try:
        jds_list = json.loads(jds_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="jds_json must be a valid JSON payload.")

    if not isinstance(jds_list, list):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="jds_json must contain a list/array.")

    # Enforce constraints: at least 2, at most 5
    num_jds = len(jds_list)
    if num_jds < 2 or num_jds > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bulk analysis requires between 2 and 5 job descriptions. Provided: {num_jds}."
        )

    # Ensure all elements are valid strings
    cleaned_jds = [jd.strip() for jd in jds_list if isinstance(jd, str) and jd.strip()]
    if len(cleaned_jds) != num_jds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All job descriptions in the array must be non-empty strings."
        )

    file_bytes = await resume.read()
    resume_text = pdf_service.extract_text_from_pdf(file_bytes)
    if not resume_text.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Could not extract readable text from the PDF.")
    
    result = await ai_service.analyze_bulk_jds(resume_text=resume_text, jds=cleaned_jds)
    return schemas.BulkResponse(status="success", data=result)


@app.post("/api/v1/tailored-tips", response_model=schemas.TipsResponse)
async def tailored_tips_endpoint(
    resume: UploadFile = File(...),
    jd_text: str = Form(...)
):
    pdf_validate.validate_resume(resume)
    
    if not jd_text.strip() or len(jd_text.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Job description text is too short or empty."
        )
        
    file_bytes = await resume.read()
    resume_text = pdf_service.extract_text_from_pdf(file_bytes)
    if not resume_text.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Could not extract readable text from the PDF.")
    
    result = await ai_service.generate_tailored_tips(resume_text=resume_text, jd_text=jd_text)
    return schemas.TipsResponse(status="success", data=result)