def rank_candidates(candidates: list, filters: dict) -> list:
    """
    Mock implementation of ranking candidates based on filters.
    In a real app, this would use LLM reasoning or semantic matching.
    """
    ranked = []
    for c in candidates:
        # Mock calculation
        score = 85
        if filters.get("hard_skills"):
            matched = [s for s in filters["hard_skills"] if s in c.skills]
            missing = [s for s in filters["hard_skills"] if s not in c.skills]
        else:
            matched = c.skills
            missing = []
            
        ranked.append({
            "id": c.id,
            "name": c.name,
            "role": c.role or "Software Engineer",
            "experience": c.experience_years,
            "education": c.education or "B.S.",
            "score": score,
            "reasoning": f"Good match based on {len(matched)} skills.",
            "matchedSkills": matched,
            "missingSkills": missing
        })
    
    # Sort by score descending
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
