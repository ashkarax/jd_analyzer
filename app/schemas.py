from pydantic import BaseModel, Field
from typing import List

# ==========================================
# LLM Structured Output Target Schemas
# ==========================================

class ImprovementSuggestion(BaseModel):
    jd_reference: str = Field(description="Exact phrase, tool, or requirement referenced from the Job Description.")
    suggestion: str = Field(description="Concrete, actionable piece of advice on how to update the resume to reflect this.")

class AnalysisResult(BaseModel):
    match_score: int
    missing_keywords: list[str]
    matched_keywords: list[str]
    improvements: list[ImprovementSuggestion]

class RankedRole(BaseModel):
    role_title: str = Field(description="The title or identifying aspect of the specific JD.")
    match_score: int = Field(description="Match percentage between 0 and 100.", ge=0, le=100)
    primary_reason: str = Field(description="A brief sentence explaining why this role is a strong or weak match.")

class BulkAnalysisResult(BaseModel):
    ranked_roles: List[RankedRole] = Field(description="List of roles ranked from highest match score to lowest.")

class TailoredTipsResult(BaseModel):
    executive_summary: str = Field(description="A 2-3 sentence strategic pitch on how to reposition the profile.")
    bullet_point_rewrites: List[str] = Field(description="4-5 concrete examples of how to rewrite existing resume bullet points using action verbs and metrics.")
    interview_prep_focus: List[str] = Field(description="Top 3 technical or architectural topics the user should brush up on for this specific role.")

# ==========================================
# Frontend API Response Schemas
# ==========================================

class StandardResponse(BaseModel):
    status: str
    data: AnalysisResult

class BulkResponse(BaseModel):
    status: str
    data: BulkAnalysisResult

class TipsResponse(BaseModel):
    status: str
    data: TailoredTipsResult