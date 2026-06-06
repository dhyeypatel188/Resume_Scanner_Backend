import json
import logging
import re
from typing import List, Dict, Any
from app.config import settings

logger = logging.getLogger("app.services.llm")
logging.basicConfig(level=logging.INFO)

# Optional imports
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


# ──────────────────────────────────────────────────────────────────────────────
# Intent keyword maps
# ──────────────────────────────────────────────────────────────────────────────
FRESHER_KEYWORDS = [
    "fresher", "freshers", "entry level", "entry-level", "no experience",
    "0 experience", "0 years", "beginner", "new graduate", "fresh graduate",
    "graduate", "intern", "internship", "junior", "just graduated",
    "recently graduated", "0 year", "less experience",
]
SENIOR_KEYWORDS = [
    "senior", "experienced", "lead", "architect", "principal",
    "expert", "veteran", "seasoned", "sr.", "sr ",
]
MID_KEYWORDS = ["mid level", "mid-level", "intermediate", "associate"]


def _get_fallback_response(message: str, candidates: list) -> Dict[str, Any]:
    """
    Rule-based heuristic fallback used when no LLM API key is set.
    Handles natural language intents: fresher, senior, skill queries, etc.
    Always returns a 'filters' dict when intent is detected so the frontend
    dashboard updates accordingly.
    """
    msg = message.lower()

    # ── 1. Detect semantic intent ──────────────────────────────────────────
    is_fresher = any(kw in msg for kw in FRESHER_KEYWORDS)
    is_senior  = any(kw in msg for kw in SENIOR_KEYWORDS)
    is_mid     = any(kw in msg for kw in MID_KEYWORDS)

    # ── 2. Parse explicit numeric experience ("3 years", "5+ yrs") ─────────
    min_exp: float | None = None
    max_exp: float | None = None

    num_match = re.search(r'(\d+)\s*\+?\s*(?:years?|yrs?)', msg)
    if num_match:
        min_exp = float(num_match.group(1))

    # Override with intent-based bounds only if no explicit number was given
    if min_exp is None and max_exp is None:
        if is_fresher:
            max_exp = 1.0           # ≤ 1 year
        elif is_senior:
            min_exp = 5.0           # ≥ 5 years
        elif is_mid:
            min_exp = 2.0
            max_exp = 5.0

    # ── 3. Parse skill keywords ────────────────────────────────────────────
    from app.services.pdf_parser import COMMON_SKILLS
    words = set(re.findall(r'[a-zA-Z0-9+#.]+', msg))
    matched_skills: List[str] = []
    for skill in COMMON_SKILLS:
        skill_lower = skill.lower()
        if skill_lower in words or skill_lower in msg:
            if skill not in matched_skills:
                matched_skills.append(skill)

    # ── 4. Filter candidates ───────────────────────────────────────────────
    matched: List = []
    for c in candidates:
        exp = float(c.experience_years or 0)

        if min_exp is not None and exp < min_exp:
            continue
        if max_exp is not None and exp > max_exp:
            continue

        c_skills_lower = {s.lower() for s in (c.skills or [])}
        if any(sk.lower() not in c_skills_lower for sk in matched_skills):
            continue

        matched.append(c)

    # Sort: ascending exp for fresher queries, descending for everything else
    matched.sort(key=lambda c: float(c.experience_years or 0), reverse=not is_fresher)

    # ── 5. Build filters dict (always populated when intent detected) ───────
    filters_dict: Dict[str, Any] = {}
    if min_exp is not None:
        filters_dict["min_experience"] = min_exp
    if max_exp is not None:
        filters_dict["max_experience"] = max_exp
    if matched_skills:
        filters_dict["hard_skills"] = matched_skills

    # ── 6. Compose natural-language response ──────────────────────────────
    if not filters_dict and not matched:
        # Completely unrecognised – show everyone ranked by exp
        matched = sorted(candidates, key=lambda c: float(c.experience_years or 0), reverse=True)
        response_text = (
            "I couldn't extract specific criteria from your query. "
            "Showing **all candidates** ranked by experience.\n\n"
            "Try asking things like:\n"
            "- *\"find freshers who know Python\"*\n"
            "- *\"show senior DevOps engineers\"*\n"
            "- *\"candidates with React and 3+ years\"*"
        )
    elif not matched:
        parts = []
        if matched_skills:
            parts.append(f"skills **{', '.join(matched_skills)}**")
        if min_exp is not None:
            parts.append(f"min experience **{min_exp} yrs**")
        if max_exp is not None:
            parts.append(f"max experience **{max_exp} yrs**")
        response_text = (
            f"No candidates found matching {', '.join(parts)}. "
            "Try uploading more resumes or broadening your search."
        )
    else:
        rows = []
        for c in matched[:5]:
            exp_val = float(c.experience_years or 0)
            exp_label = "Fresher (0 yrs)" if exp_val == 0 else f"{exp_val} yrs exp"
            skills_str = ", ".join((c.skills or [])[:5]) or "—"
            rows.append(
                f"- **{c.name}** ({c.role or 'Software Professional'}): "
                f"{exp_label}. Skills: {skills_str}"
            )

        if is_fresher:
            intent_label = "fresher / entry-level"
        elif is_senior:
            intent_label = "senior / experienced"
        elif is_mid:
            intent_label = "mid-level"
        elif matched_skills:
            intent_label = f"candidates with {', '.join(matched_skills)}"
        else:
            intent_label = "your criteria"

        response_text = (
            f"Here are the top **{len(matched[:5])}** {intent_label} candidates:\n\n"
            + "\n".join(rows)
            + "\n\nThe dashboard filters have been updated — check the results on the left."
        )

    return {
        "response_text": response_text,
        "filters": filters_dict if filters_dict else None,
        "candidate_ids": [c.id for c in matched],
    }


# ──────────────────────────────────────────────────────────────────────────────
# Main entry point
# ──────────────────────────────────────────────────────────────────────────────
def query_llm(message: str, history: List[Dict[str, Any]], candidates: list) -> Dict[str, Any]:
    """
    Routes the query to Gemini → OpenAI → heuristic fallback in that order.
    """
    use_gemini = bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY not in ("", "mock-api-key"))
    use_openai = bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY not in ("", "mock-api-key"))

    if not (use_gemini or use_openai):
        logger.info("No LLM API keys configured – using heuristic fallback.")
        return _get_fallback_response(message, candidates)

    # Build candidate context for the LLM prompt
    candidates_data = [
        {
            "id": c.id,
            "name": c.name,
            "role": c.role or "Software Professional",
            "experience_years": c.experience_years,
            "education": c.education or "Not Specified",
            "skills": c.skills or [],
            "certifications": c.certifications or [],
        }
        for c in candidates
    ]

    system_prompt = (
        "You are an AI Recruiting Assistant for a Resume Screener application. "
        "You help recruiters find candidates by skills, experience, seniority, etc.\n\n"
        "CANDIDATE DATABASE:\n"
        f"{json.dumps(candidates_data, indent=2)}\n\n"
        "INSTRUCTIONS:\n"
        "1. Analyse the user's message and conversation history.\n"
        "2. Identify matching candidates from the database above.\n"
        "3. Return ONLY a raw JSON object (no markdown code fences) with exactly these keys:\n"
        "   - response_text (string): a friendly markdown answer listing matching candidates\n"
        "   - filters (object|null): structured search filters with any of these optional fields:\n"
        "       hard_skills: List[str], domain: str, min_experience: float, "
        "max_experience: float, education: str, location: str, certifications: List[str]\n"
        "   - candidate_ids (List[int]): IDs of matching candidates\n"
        "IMPORTANT: 'freshers' means candidates with experience_years <= 1. "
        "Set max_experience: 1 in filters for such queries."
    )

    history_str = "".join(
        f"{'User' if m.get('sender') == 'user' else 'Assistant'}: {m.get('text')}\n"
        for m in history
    )
    user_prompt = f"{history_str}User: {message}\nAssistant:"

    # ── Try Gemini ─────────────────────────────────────────────────────────
    if use_gemini and HAS_GEMINI:
        try:
            logger.info("Invoking Gemini API…")
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(
                contents=f"{system_prompt}\n\nCONVERSATION:\n{user_prompt}",
                generation_config={"response_mime_type": "application/json"},
            )
            result = json.loads(response.text.strip())
            return {
                "response_text": result.get("response_text", ""),
                "filters": result.get("filters"),
                "candidate_ids": result.get("candidate_ids", []),
            }
        except Exception as e:
            logger.error(f"Gemini error: {e} – falling back.")

    # ── Try OpenAI ─────────────────────────────────────────────────────────
    if use_openai and HAS_OPENAI:
        try:
            logger.info("Invoking OpenAI API…")
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
            result = json.loads(response.choices[0].message.content.strip())
            return {
                "response_text": result.get("response_text", ""),
                "filters": result.get("filters"),
                "candidate_ids": result.get("candidate_ids", []),
            }
        except Exception as e:
            logger.error(f"OpenAI error: {e} – falling back.")

    logger.info("All LLM calls failed – using heuristic fallback.")
    return _get_fallback_response(message, candidates)
