from __future__ import annotations
from hirestack.config import get_settings

def rank_resume(*, resume_text: str, required_skills: str) -> tuple[float, str]:
    """Pluggable LLM ranking. Mock provider scores by skill overlap."""
    if get_settings().llm_provider != "mock":
        raise RuntimeError("Only mock LLM provider is configured")
    skills = [s.strip().lower() for s in required_skills.split(",") if s.strip()]
    text = resume_text.lower()
    if not skills:
        return 0.5, "No required skills configured; neutral score."
    hits = [s for s in skills if s in text]
    score = round(len(hits) / len(skills), 4)
    return score, f"Matched skills: {', '.join(hits) if hits else 'none'}."
