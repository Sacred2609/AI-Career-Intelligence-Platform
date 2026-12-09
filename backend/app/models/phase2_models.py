import enum
import uuid
from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.models import ProficiencyLevel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SkillImportance(str, enum.Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class GapClassification(str, enum.Enum):
    DEMONSTRATED = "DEMONSTRATED"
    DEVELOPING = "DEVELOPING"
    MISSING = "MISSING"
    NOT_YET_ASSESSED = "NOT_YET_ASSESSED"


class GapPriority(str, enum.Enum):
    CRITICAL = "Critical Priority"
    HIGH = "High Priority"
    MEDIUM = "Medium Priority"
    LOW = "Low Priority"


class RecommendationStatus(str, enum.Enum):
    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class CareerRole(Base):
    __tablename__ = "career_roles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    review_status: Mapped[str] = mapped_column(String(60), default="Curated - Pending External Review", nullable=False)
    last_reviewed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    required_skills: Mapped[list["RoleRequiredSkill"]] = relationship(back_populates="role", cascade="all, delete-orphan")
    sources: Mapped[list["RoleProfileSource"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class RoleProfileSource(Base):
    __tablename__ = "role_profile_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    role: Mapped["CareerRole"] = relationship(back_populates="sources")


class SkillCatalog(Base):
    __tablename__ = "skill_catalog"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    resources: Mapped[list["SkillResource"]] = relationship(back_populates="skill", cascade="all, delete-orphan")


class SkillPrerequisite(Base):
    __tablename__ = "skill_prerequisites"
    __table_args__ = (UniqueConstraint("skill_id", "prerequisite_skill_id", name="uq_skill_prereq"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    prerequisite_skill_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="CASCADE"), nullable=False, index=True)


class SkillResource(Base):
    __tablename__ = "skill_resources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)  # Documentation, Course, Practice, Article
    difficulty_level: Mapped[str] = mapped_column(String(40), nullable=False)  # Beginner, Intermediate, Advanced
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    skill: Mapped["SkillCatalog"] = relationship(back_populates="resources")


class RoleRequiredSkill(Base):
    __tablename__ = "role_required_skills"
    __table_args__ = (UniqueConstraint("role_id", "skill_id", name="uq_role_req_skill"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    expected_proficiency: Mapped[ProficiencyLevel] = mapped_column(SAEnum(ProficiencyLevel), nullable=False)
    importance: Mapped[SkillImportance] = mapped_column(SAEnum(SkillImportance), nullable=False)
    prerequisite_skill_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="SET NULL"), nullable=True)
    why_required: Mapped[str] = mapped_column(Text, nullable=False)

    role: Mapped["CareerRole"] = relationship(back_populates="required_skills")
    skill: Mapped["SkillCatalog"] = relationship(foreign_keys=[skill_id])
    prerequisite_skill: Mapped["SkillCatalog | None"] = relationship(foreign_keys=[prerequisite_skill_id])


class ScoringRubric(Base):
    __tablename__ = "scoring_rubrics"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    self_reported_weight: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    project_evidence_weight: Mapped[float] = mapped_column(Float, default=0.35, nullable=False)
    assessed_evidence_weight: Mapped[float] = mapped_column(Float, default=0.40, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SkillGapAnalysis(Base):
    __tablename__ = "skill_gap_analyses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    career_role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    rubric_version: Mapped[str] = mapped_column(String(40), nullable=False)
    analysis_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    analysis_summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    career_role: Mapped["CareerRole"] = relationship()
    results: Mapped[list["SkillGapResult"]] = relationship(back_populates="analysis", cascade="all, delete-orphan")


class SkillGapResult(Base):
    __tablename__ = "skill_gap_results"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_gap_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="CASCADE"), nullable=False, index=True)
    classification: Mapped[GapClassification] = mapped_column(SAEnum(GapClassification), nullable=False)
    required_proficiency: Mapped[ProficiencyLevel] = mapped_column(SAEnum(ProficiencyLevel), nullable=False)
    supported_proficiency: Mapped[ProficiencyLevel | None] = mapped_column(SAEnum(ProficiencyLevel), nullable=True)
    evidence_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    importance: Mapped[SkillImportance] = mapped_column(SAEnum(SkillImportance), nullable=False)
    priority: Mapped[GapPriority] = mapped_column(SAEnum(GapPriority), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    priority_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_snapshot: Mapped[str] = mapped_column(Text, nullable=False)

    analysis: Mapped["SkillGapAnalysis"] = relationship(back_populates="results")
    skill: Mapped["SkillCatalog"] = relationship()
    recommendations: Mapped[list["SkillRecommendation"]] = relationship(back_populates="gap_result", cascade="all, delete-orphan")


class SkillRecommendation(Base):
    __tablename__ = "skill_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    gap_result_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_gap_results.id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    resource_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    resource_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)

    gap_result: Mapped["SkillGapResult"] = relationship(back_populates="recommendations")
    progress: Mapped["RecommendationProgress | None"] = relationship(back_populates="recommendation", uselist=False, cascade="all, delete-orphan")


class RecommendationProgress(Base):
    __tablename__ = "recommendation_progress"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    recommendation_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_recommendations.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    status: Mapped[RecommendationStatus] = mapped_column(SAEnum(RecommendationStatus), default=RecommendationStatus.NOT_STARTED, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    recommendation: Mapped["SkillRecommendation"] = relationship(back_populates="progress")
