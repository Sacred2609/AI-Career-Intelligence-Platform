import enum
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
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


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TaskType(str, enum.Enum):
    LEARNING = "Learning"
    PRACTICE = "Practice"
    CODING_EXERCISE = "Coding Exercise"
    PROJECT = "Project"
    REVISION = "Revision"
    ASSESSMENT = "Assessment"
    RESEARCH = "Research"


class TaskStatus(str, enum.Enum):
    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    BLOCKED = "Blocked"


class LearningPace(str, enum.Enum):
    RELAXED = "Relaxed"
    BALANCED = "Balanced"
    INTENSIVE = "Intensive"


class RoadmapPreference(Base):
    __tablename__ = "roadmap_preferences"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    hours_per_week: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    preferred_days: Mapped[str] = mapped_column(String(200), default="Mon,Wed,Fri,Sat", nullable=False)
    session_duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    preferred_format: Mapped[str] = mapped_column(String(100), default="Hands-on Projects & Docs", nullable=False)
    learning_pace: Mapped[LearningPace] = mapped_column(SAEnum(LearningPace), default=LearningPace.BALANCED, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Roadmap(Base):
    __tablename__ = "roadmaps"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    career_role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("career_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Active", nullable=False)
    workload_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    career_role = relationship("CareerRole")
    semesters: Mapped[list["RoadmapSemester"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")
    versions: Mapped[list["RoadmapVersion"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")
    milestones: Mapped[list["RoadmapMilestone"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")
    change_history: Mapped[list["RoadmapChangeHistory"]] = relationship(back_populates="roadmap", cascade="all, delete-orphan")


class RoadmapVersion(Base):
    __tablename__ = "roadmap_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    generation_reason: Mapped[str] = mapped_column(Text, nullable=False)
    snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="versions")


class RoadmapSemester(Base):
    __tablename__ = "roadmap_semesters"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    objectives: Mapped[str] = mapped_column(Text, nullable=False)
    expected_outcomes: Mapped[str] = mapped_column(Text, nullable=False)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="semesters")
    months: Mapped[list["RoadmapMonth"]] = relationship(back_populates="semester", cascade="all, delete-orphan")


class RoadmapMonth(Base):
    __tablename__ = "roadmap_months"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    semester_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    month_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    objectives: Mapped[str] = mapped_column(Text, nullable=False)
    completion_criteria: Mapped[str] = mapped_column(Text, nullable=False)

    semester: Mapped["RoadmapSemester"] = relationship(back_populates="months")
    weeks: Mapped[list["RoadmapWeek"]] = relationship(back_populates="month", cascade="all, delete-orphan")


class RoadmapWeek(Base):
    __tablename__ = "roadmap_weeks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    month_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_months.id", ondelete="CASCADE"), nullable=False, index=True)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    objectives: Mapped[str] = mapped_column(Text, nullable=False)

    month: Mapped["RoadmapMonth"] = relationship(back_populates="weeks")
    tasks: Mapped[list["RoadmapTask"]] = relationship(back_populates="week", cascade="all, delete-orphan")


class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    month_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_months.id", ondelete="CASCADE"), nullable=False, index=True)
    week_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_weeks.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    task_type: Mapped[TaskType] = mapped_column(SAEnum(TaskType), nullable=False)
    associated_skill_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_catalog.id", ondelete="SET NULL"), nullable=True)
    associated_gap_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("skill_gap_results.id", ondelete="SET NULL"), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(40), nullable=False)
    estimated_duration_hours: Mapped[float] = mapped_column(Float, nullable=False)
    learning_objective: Mapped[str] = mapped_column(Text, nullable=False)
    practical_exercise: Mapped[str] = mapped_column(Text, nullable=False)
    expected_deliverable: Mapped[str] = mapped_column(Text, nullable=False)
    completion_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation_reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(SAEnum(TaskStatus), default=TaskStatus.NOT_STARTED, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    week: Mapped["RoadmapWeek"] = relationship(back_populates="tasks")
    associated_skill = relationship("SkillCatalog")
    resources: Mapped[list["RoadmapResource"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    progress: Mapped["TaskProgress | None"] = relationship(back_populates="task", uselist=False, cascade="all, delete-orphan")


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (UniqueConstraint("task_id", "prerequisite_task_id", name="uq_task_dep"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    prerequisite_task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_tasks.id", ondelete="CASCADE"), nullable=False, index=True)


class RoadmapResource(Base):
    __tablename__ = "roadmap_resources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    platform: Mapped[str] = mapped_column(String(100), default="Official Docs", nullable=False)
    cost_category: Mapped[str] = mapped_column(String(40), default="Free", nullable=False)


    task: Mapped["RoadmapTask"] = relationship(back_populates="resources")


class RoadmapMilestone(Base):
    __tablename__ = "roadmap_milestones"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    completion_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    is_completed: Mapped[bool] = mapped_column(default=False, nullable=False)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="milestones")


class TaskProgress(Base):
    __tablename__ = "task_progress"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmap_tasks.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    status: Mapped[TaskStatus] = mapped_column(SAEnum(TaskStatus), default=TaskStatus.NOT_STARTED, nullable=False)
    progress_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    task: Mapped["RoadmapTask"] = relationship(back_populates="progress")


class RoadmapChangeHistory(Base):
    __tablename__ = "roadmap_change_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    roadmap_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_version: Mapped[int] = mapped_column(Integer, nullable=False)
    new_version: Mapped[int] = mapped_column(Integer, nullable=False)
    change_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    roadmap: Mapped["Roadmap"] = relationship(back_populates="change_history")
