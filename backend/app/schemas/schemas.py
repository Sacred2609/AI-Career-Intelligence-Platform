from datetime import date, datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models.models import CompletionStatus, EvidenceSource, ProficiencyLevel


# --- Auth ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    is_active: bool
    created_at: datetime


# --- Academic ---
class AcademicDetailBase(BaseModel):
    institution: str = Field(min_length=2, max_length=200)
    degree: str = Field(min_length=2, max_length=150)
    branch: str = Field(min_length=2, max_length=150)
    current_year: int = Field(ge=1, le=10)
    current_semester: int = Field(ge=1, le=20)
    expected_graduation_year: int = Field(ge=2020, le=2040)


class AcademicDetailResponse(AcademicDetailBase):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    created_at: datetime
    updated_at: datetime


# --- Skills ---
class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=100)
    proficiency: ProficiencyLevel
    evidence_description: Optional[str] = "Self-reported by student"


class SkillUpdate(BaseModel):
    proficiency: Optional[ProficiencyLevel] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)


class StudentSkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    skill_id: UUID
    name: str
    category: str
    proficiency: ProficiencyLevel
    primary_evidence_source: EvidenceSource
    created_at: datetime
    updated_at: datetime


# --- Projects ---
class ProjectCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=5)
    technologies: List[str] = Field(default_factory=list)
    project_url: Optional[str] = Field(default=None, max_length=500)
    github_url: Optional[str] = Field(default=None, max_length=500)
    completion_status: CompletionStatus = CompletionStatus.IN_PROGRESS


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, min_length=5)
    technologies: Optional[List[str]] = None
    project_url: Optional[str] = Field(default=None, max_length=500)
    github_url: Optional[str] = Field(default=None, max_length=500)
    completion_status: Optional[CompletionStatus] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    title: str
    description: str
    technologies: List[str]
    project_url: Optional[str]
    github_url: Optional[str]
    completion_status: CompletionStatus
    created_at: datetime
    updated_at: datetime


# --- Certifications ---
class CertificationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    issuing_organization: str = Field(min_length=2, max_length=200)
    issue_date: date
    credential_url: Optional[str] = Field(default=None, max_length=500)


class CertificationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    issuing_organization: Optional[str] = Field(default=None, min_length=2, max_length=200)
    issue_date: Optional[date] = None
    credential_url: Optional[str] = Field(default=None, max_length=500)


class CertificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    name: str
    issuing_organization: str
    issue_date: date
    credential_url: Optional[str]
    created_at: datetime
    updated_at: datetime


# --- Achievements ---
class AchievementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=5)
    achieved_date: date
    supporting_link: Optional[str] = Field(default=None, max_length=500)


class AchievementUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, min_length=5)
    achieved_date: Optional[date] = None
    supporting_link: Optional[str] = Field(default=None, max_length=500)


class AchievementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    title: str
    description: str
    achieved_date: date
    supporting_link: Optional[str]
    created_at: datetime
    updated_at: datetime


# --- Career Preferences ---
class CareerPreferencesUpdate(BaseModel):
    preferred_domains: List[str] = Field(default_factory=list)
    target_roles: List[str] = Field(default_factory=list)
    preferred_industries: List[str] = Field(default_factory=list)
    short_term_goals: List[str] = Field(default_factory=list)
    long_term_goals: List[str] = Field(default_factory=list)
    learning_preferences: List[str] = Field(default_factory=list)


class CareerPreferencesResponse(CareerPreferencesUpdate):
    pass


# --- Evidence ---
class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    skill_id: UUID
    skill_name: str
    evidence_source: EvidenceSource
    description: str
    related_project_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime


class EvidenceEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    event_type: str
    entity_type: str
    entity_id: Optional[str]
    summary: str
    created_at: datetime


# --- Profile & Completion ---
class ProfileCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    profile_picture_url: Optional[str] = Field(default=None, max_length=500)
    phone_number: Optional[str] = Field(default=None, max_length=30)
    institution: str = Field(min_length=2, max_length=200)
    country: str = Field(min_length=2, max_length=100)
    onboarding_completed: bool = False


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    profile_picture_url: Optional[str] = Field(default=None, max_length=500)
    phone_number: Optional[str] = Field(default=None, max_length=30)
    institution: Optional[str] = Field(default=None, min_length=2, max_length=200)
    country: Optional[str] = Field(default=None, min_length=2, max_length=100)
    onboarding_completed: Optional[bool] = None


class CompletionBreakdown(BaseModel):
    percentage: int
    required_completed: List[str]
    required_missing: List[str]
    optional_completed: List[str]
    optional_missing: List[str]
    suggestions: List[str]


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: UUID
    full_name: str
    email: EmailStr
    profile_picture_url: Optional[str]
    phone_number: Optional[str]
    institution: str
    country: str
    onboarding_completed: bool
    created_at: datetime
    updated_at: datetime
    completion: Optional[CompletionBreakdown] = None
