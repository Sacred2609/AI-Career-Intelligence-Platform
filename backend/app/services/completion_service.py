from app.models.models import StudentProfile
from app.schemas.schemas import CompletionBreakdown


def calculate_profile_completion(profile: StudentProfile) -> CompletionBreakdown:
    """Deterministic, rule-based profile completion calculator."""
    required_completed: list[str] = []
    required_missing: list[str] = []
    optional_completed: list[str] = []
    optional_missing: list[str] = []
    suggestions: list[str] = []

    # Required sections (weight: 70% total)
    if profile.full_name and profile.email and profile.institution and profile.country:
        required_completed.append("Basic Information")
    else:
        required_missing.append("Basic Information")
        suggestions.append("Complete your basic profile information (name, email, institution, country).")

    if profile.academic_details is not None:
        required_completed.append("Academic Details")
    else:
        required_missing.append("Academic Details")
        suggestions.append("Add your degree, branch, and expected graduation year.")

    if len(profile.student_skills) > 0:
        required_completed.append("Skills")
    else:
        required_missing.append("Skills")
        suggestions.append("Add at least one technical or non-technical skill.")

    if any(i.interest_type == "target_role" for i in profile.career_interests):
        required_completed.append("Target Career Role")
    else:
        required_missing.append("Target Career Role")
        suggestions.append("Specify at least one target career role in Career Preferences.")

    # Optional sections (weight: 30% total)
    if len(profile.projects) > 0:
        optional_completed.append("Projects")
    else:
        optional_missing.append("Projects")
        suggestions.append("Add a project to showcase applied skills.")

    if len(profile.certifications) > 0:
        optional_completed.append("Certifications")
    else:
        optional_missing.append("Certifications")
        suggestions.append("Add any relevant certifications you have earned.")

    if len(profile.achievements) > 0:
        optional_completed.append("Achievements")
    else:
        optional_missing.append("Achievements")
        suggestions.append("Add hackathons, awards, or academic achievements.")

    if len(profile.career_goals) > 0 or len(profile.learning_preferences) > 0:
        optional_completed.append("Career Goals & Learning Preferences")
    else:
        optional_missing.append("Career Goals & Learning Preferences")
        suggestions.append("Set your short-term/long-term goals and learning preferences.")

    req_score = (len(required_completed) / 4) * 70
    opt_score = (len(optional_completed) / 4) * 30
    percentage = round(req_score + opt_score)

    return CompletionBreakdown(
        percentage=percentage,
        required_completed=required_completed,
        required_missing=required_missing,
        optional_completed=optional_completed,
        optional_missing=optional_missing,
        suggestions=suggestions,
    )
