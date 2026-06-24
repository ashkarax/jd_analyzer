import json
import logging
from openai import AsyncOpenAI
from app.config import settings
from app import prompts
import app.schemas as schemas

logger = logging.getLogger("uvicorn.error")

client = AsyncOpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=settings.OPENAI_API_KEY
)

# ─── PYDANTIC INTROSPECTION UTILITIES ─────────────────────────────────
SUGGESTION_FIELDS = list(schemas.ImprovementSuggestion.model_fields.keys())
PRIMARY_SUGGESTION_KEY = SUGGESTION_FIELDS[0] if SUGGESTION_FIELDS else "suggestion"
SUGGESTION_JSON_TEMPLATE = "{" + ", ".join([f'"{field}": "text value"' for field in SUGGESTION_FIELDS]) + "}"

def normalize_keys(data: dict, expected_key: str, alternatives: list[str]) -> dict:
    if expected_key not in data:
        for alt in alternatives:
            if alt in data:
                data[expected_key] = data[alt]
                break
    return data

def fix_nested_suggestions(improvements_list: list) -> list:
    """
    Defensively transforms plain strings into the structured dictionary format
    expected by the ImprovementSuggestion schema.
    """
    normalized = []
    for item in improvements_list:
        if isinstance(item, str):
            obj = {PRIMARY_SUGGESTION_KEY: item}
            for field in SUGGESTION_FIELDS[1:]:
                obj[field] = "General context"
            normalized.append(obj)
        elif isinstance(item, dict):
            normalized.append(item)
    return normalized


# ─── CORE SERVICE METHODS ─────────────────────────────────────────────

async def analyze_single_jd(resume_text: str, jd_text: str) -> schemas.AnalysisResult:
    # Check if matched_keywords field exists dynamically in your schemas.AnalysisResult
    has_matched_keywords = "matched_keywords" in schemas.AnalysisResult.model_fields

    json_format_instruction = (
        f"\nYour response must be a single JSON object structured EXACTLY like this:\n"
        "{\n"
        '  "match_score": 85,\n'
        '  "missing_keywords": ["Python", "FastAPI"],\n'
    )
    if has_matched_keywords:
        json_format_instruction += '  "matched_keywords": ["Docker", "Git"],\n'
        
    json_format_instruction += (
        f'  "improvements": [{SUGGESTION_JSON_TEMPLATE}, {SUGGESTION_JSON_TEMPLATE}]\n'
        "}"
    )

    # Re-introducing the API completion block
    completion = await client.chat.completions.create(
        model=settings.MODEL_NAME,
        messages=[
            {"role": "system", "content": prompts.SYSTEM_CORE_ANALYZER + json_format_instruction},
            {"role": "user", "content": prompts.USER_CORE_ANALYZER.format(resume_text=resume_text, jd_text=jd_text)}
        ],
        response_format={"type": "json_object"},
        temperature=settings.MODEL_TEMPERATURE,
    )
    
    if completion.usage:
        logger.info(
            f"INFO:     [AI METRICS] Single Analysis - Model: {settings.MODEL_NAME} | "
            f"Prompt Tokens: {completion.usage.prompt_tokens} | "
            f"Completion Tokens: {completion.usage.completion_tokens} | "
            f"Total Tokens: {completion.usage.total_tokens}"
        )

    raw_content = completion.choices[0].message.content
    parsed_dict = json.loads(raw_content)

    # Normalize outer keys
    parsed_dict = normalize_keys(parsed_dict, "improvements", ["suggestions", "resume_improvements", "improvement_suggestions"])
    parsed_dict = normalize_keys(parsed_dict, "missing_keywords", ["missing_skills", "keywords"])
    if has_matched_keywords:
        parsed_dict = normalize_keys(parsed_dict, "matched_keywords", ["matching_keywords", "matched_skills", "present_skills"])

    # Clean up nested elements
    if "improvements" in parsed_dict and isinstance(parsed_dict["improvements"], list):
        parsed_dict["improvements"] = fix_nested_suggestions(parsed_dict["improvements"])

    return schemas.AnalysisResult.model_validate(parsed_dict)

async def analyze_bulk_jds(resume_text: str, jds: list[str]) -> schemas.BulkAnalysisResult:
    # Serialize incoming JDs for the prompt
    jds_serialized = ""
    for idx, jd in enumerate(jds, 1):
        jds_serialized += f"\n[POSITION LOG #{idx}]\n{jd}\n-----------------------\n"

    # Match the LLM instruction perfectly to your RankedRole schema
    json_format_instruction = (
        "\nYour response must be a single JSON object matching this structure EXACTLY:\n"
        "{\n"
        '  "ranked_roles": [\n'
        '    {\n'
        '      "role_title": "Exact title or identifying phrase of the JD",\n'
        '      "match_score": 85,\n'
        '      "primary_reason": "A brief, punchy sentence explaining why this role is a strong or weak match based on the resume."\n'
        '    }\n'
        '  ]\n'
        "}"
    )

    completion = await client.chat.completions.create(
        model=settings.MODEL_NAME,
        messages=[
            {"role": "system", "content": prompts.SYSTEM_BULK_ANALYZER + json_format_instruction},
            {"role": "user", "content": prompts.USER_BULK_ANALYZER.format(resume_text=resume_text, jds_serialized=jds_serialized)}
        ],
        response_format={"type": "json_object"},
        temperature=settings.MODEL_TEMPERATURE,
    )
    
    if completion.usage:
        logger.info(
            f"INFO:     [AI METRICS] Bulk Analysis - Model: {settings.MODEL_NAME} | "
            f"Prompt Tokens: {completion.usage.prompt_tokens} | "
            f"Completion Tokens: {completion.usage.completion_tokens} | "
            f"Total Tokens: {completion.usage.total_tokens}"
        )

    raw_content = completion.choices[0].message.content
    parsed_dict = json.loads(raw_content)

    # Outer Normalization: Ensure the root list key matches 'ranked_roles'
    parsed_dict = normalize_keys(parsed_dict, "ranked_roles", ["analyses", "results", "roles", "ranked_analyses"])

    # Inner Normalization: Ensure items inside the array match RankedRole fields
    if "ranked_roles" in parsed_dict and isinstance(parsed_dict["ranked_roles"], list):
        for item in parsed_dict["ranked_roles"]:
            if isinstance(item, dict):
                item = normalize_keys(item, "role_title", ["title", "job_title", "role"])
                item = normalize_keys(item, "match_score", ["score", "match_percentage", "percentage"])
                item = normalize_keys(item, "primary_reason", ["reason", "match_reason", "explanation"])

    return schemas.BulkAnalysisResult.model_validate(parsed_dict)

async def generate_tailored_tips(resume_text: str, jd_text: str) -> schemas.TailoredTipsResult:
    # Explicitly define the exact 3 fields your Pydantic schema expects
    json_format_instruction = (
        "\nYour response must be a single JSON object structured EXACTLY like this:\n"
        "{\n"
        '  "executive_summary": "A short, strategic paragraph explaining how the candidate should position themselves for this role.",\n'
        '  "bullet_point_rewrites": [\n'
        '    "Original bullet point -> Rewritten bullet point matching the JD requirements with metrics.",\n'
        '    "Another original bullet -> Rewritten bullet with relevant tech keywords."\n'
        '  ],\n'
        '  "interview_prep_focus": [\n'
        '    "Key concept or technical domain 1 to focus on during prep based on resume gaps.",\n'
        '    "Key concept or technical domain 2 to focus on during prep based on resume gaps."\n'
        '  ]\n'
        "}"
    )

    completion = await client.chat.completions.create(
        model=settings.MODEL_NAME,
        messages=[
            {"role": "system", "content": prompts.SYSTEM_TAILORED_TIPS + json_format_instruction},
            {"role": "user", "content": prompts.USER_TAILORED_TIPS.format(resume_text=resume_text, jd_text=jd_text)}
        ],
        response_format={"type": "json_object"},
        temperature=settings.MODEL_TEMPERATURE,
    )
    
    if completion.usage:
        logger.info(
            f"INFO:     [AI METRICS] Tailored Tips - Model: {settings.MODEL_NAME} | "
            f"Prompt Tokens: {completion.usage.prompt_tokens} | "
            f"Completion Tokens: {completion.usage.completion_tokens} | "
            f"Total Tokens: {completion.usage.total_tokens}"
        )

    raw_content = completion.choices[0].message.content
    parsed_dict = json.loads(raw_content)
    
    # Defensive normalization layers to prevent any unexpected drift in casing or key phrasing
    parsed_dict = normalize_keys(parsed_dict, "executive_summary", ["summary", "exec_summary", "executiveSummary"])
    parsed_dict = normalize_keys(parsed_dict, "bullet_point_rewrites", ["bullet_rewrites", "rewrites", "bulletPointRewrites"])
    parsed_dict = normalize_keys(parsed_dict, "interview_prep_focus", ["interview_prep", "prep_focus", "interviewPrepFocus"])

    return schemas.TailoredTipsResult.model_validate(parsed_dict)