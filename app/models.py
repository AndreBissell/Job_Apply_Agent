"""SQLAlchemy 2.0 models for the Job Application Assistant.

This is the implementation of ``docs/database-schema.md`` — that document is the
source of truth. Eighteen tables across two halves that meet at ``matches``:

    profile side : profiles, saved_searches, qualifications, experiences,
                   skills, experience_skills, user_cvs, gap_decisions,
                   gap_sightings
    job side     : job_listings, job_skills, screening_questions,
                   job_screening_questions
    bridge       : matches, cover_letters
    letter runs  : letter_runs, letter_run_steps
    spend log    : llm_usage (no foreign keys, so it outlives the rows it describes)

Portability notes (SQLite local dev <-> Postgres hosting):
  * ``BIG_INT_PK`` renders ``BIGINT`` on Postgres but ``INTEGER`` on SQLite, so
    surrogate keys autoincrement correctly on both (SQLite only aliases the
    rowid for an ``INTEGER PRIMARY KEY``).
  * ``DateTime(timezone=True)`` + ``func.now()`` maps to ``TIMESTAMPTZ`` /
    ``CURRENT_TIMESTAMP`` respectively — no dialect-specific SQL is written.
"""

from __future__ import annotations

import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# Surrogate primary key: BIGINT on Postgres, INTEGER (rowid alias) on SQLite.
BIG_INT_PK = BigInteger().with_variant(Integer, "sqlite")

# Foreign-key column type — must match the referenced PK's variant behaviour.
BIG_INT_FK = BigInteger().with_variant(Integer, "sqlite")


# ---------------------------------------------------------------------------
# Profile side
# ---------------------------------------------------------------------------
class Profile(Base):
    """The user account. Passwords are always stored hashed, never plain."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    email_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    dob: Mapped[datetime.date | None] = mapped_column(Date)
    visa_status: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    target_role: Mapped[str | None] = mapped_column(Text)
    target_location: Mapped[str | None] = mapped_column(Text)
    preferences: Mapped[str | None] = mapped_column(Text)  # JSON object; see app/preferences.py
    # Explicit "my profile changed" marker. The suggestion miner already derives
    # a revision time from MAX(updated_at) over experiences/skills/qualifications
    # (see app/retention.py::profile_revised_at), but that cannot see a DELETION
    # — removing a skill leaves nothing behind to have a newer timestamp. Bump
    # this from any code path that deletes profile content.
    profile_revised_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Pasted samples of the user's own writing: the letter writer's voice
    # reference (tone and rhythm only, never facts). Not evidence, so editing it
    # does not bump profile_revised_at. See app/llm/letter/style.py.
    writing_sample: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Children — cascade mirrors the DB-level ON DELETE CASCADE so the ORM and
    # the database agree when a profile is removed.
    saved_searches: Mapped[list["SavedSearch"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )
    qualifications: Mapped[list["Qualification"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )
    experiences: Mapped[list["Experience"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )
    skills: Mapped[list["Skill"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )
    cvs: Mapped[list["UserCv"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan", passive_deletes=True
    )


class SavedSearch(Base):
    """Per-user scraper criteria; one user has many searches."""

    __tablename__ = "saved_searches"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    label: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    work_type: Mapped[str | None] = mapped_column(Text)
    salary_min: Mapped[Decimal | None] = mapped_column(Numeric)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), 
        nullable=False, 
        server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="saved_searches")

    __table_args__ = (Index("idx_saved_searches_user", "user_id"),)


class Qualification(Base):
    """Formal credentials: degrees, diplomas, certificates, licenses."""

    __tablename__ = "qualifications"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    qualification_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    institution: Mapped[str | None] = mapped_column(Text)
    field_of_study: Mapped[str | None] = mapped_column(Text)
    grade: Mapped[str | None] = mapped_column(Text)  # free text; scales vary
    start_date: Mapped[datetime.date | None] = mapped_column(Date)
    end_date: Mapped[datetime.date | None] = mapped_column(Date)
    expiry_date: Mapped[datetime.date | None] = mapped_column(Date)
    status: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    # NULL = typed in an editor; 'ask_user' = created from a confirmed gap answer (plan Q12)
    origin: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="qualifications")

    __table_args__ = (Index("idx_qualifications_user", "user_id"),)


class Experience(Base):
    """Everything the user has done — paid or not."""

    __tablename__ = "experiences"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    experience_type: Mapped[str] = mapped_column(Text, nullable=False)
    on_cv: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    organization: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[datetime.date | None] = mapped_column(Date)
    end_date: Mapped[datetime.date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)
    origin: Mapped[str | None] = mapped_column(Text)  # NULL or 'ask_user' (see Qualification)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="experiences")
    # Many-to-many to skills via the experience_skills junction.
    skills: Mapped[list["Skill"]] = relationship(
        secondary="experience_skills",
        back_populates="experiences",
        passive_deletes=True,
    )

    __table_args__ = (Index("idx_experiences_user", "user_id"),)


class Skill(Base):
    """One row per distinct skill per user."""

    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str | None] = mapped_column(Text)
    origin: Mapped[str | None] = mapped_column(Text)  # NULL or 'ask_user' (see Qualification)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="skills")
    experiences: Mapped[list["Experience"]] = relationship(
        secondary="experience_skills",
        back_populates="skills",
        passive_deletes=True,
    )

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_skills_user_name"),
        Index("idx_skills_user", "user_id"),
    )


# Pure junction: composite PK of the two FKs, no extra columns. Relevance of a
# skill to a job is judged by the LLM at generation time, never stored here.
experience_skills = Table(
    "experience_skills",
    Base.metadata,
    Column(
        "experience_id",
        BIG_INT_FK,
        ForeignKey("experiences.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "skill_id",
        BIG_INT_FK,
        ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Index("idx_experience_skills_skill", "skill_id"),  # "evidence for skill X"
)


class UserCv(Base):
    """Master CV(s) at the user level — reused across applications."""

    __tablename__ = "user_cvs"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    label: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str | None] = mapped_column(Text)
    file_path: Mapped[str | None] = mapped_column(Text)
    is_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="cvs")

    __table_args__ = (Index("idx_user_cvs_user", "user_id"),)


# ---------------------------------------------------------------------------
# Job side
# ---------------------------------------------------------------------------
class JobListing(Base):
    """The global pool of scraped jobs — stored once, shared across users."""

    __tablename__ = "job_listings"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    source: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="seek"
    )
    source_job_id: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(Text)
    # Seek's own categorisation, served free on each card (distinct from
    # job_skills, which are LLM-extracted from raw_description later).
    classification: Mapped[str | None] = mapped_column(Text)
    subclassification: Mapped[str | None] = mapped_column(Text)
    work_type: Mapped[str | None] = mapped_column(Text)
    salary: Mapped[str | None] = mapped_column(Text)
    # The Seek search that surfaced this listing, so search performance can be
    # measured (see GET /jobs/search-performance). NULL for jobs opened
    # directly rather than from a results page, and for everything captured
    # before migration c5b21d7f4e3a.
    discovered_query: Mapped[str | None] = mapped_column(Text)
    close_date: Mapped[datetime.date | None] = mapped_column(Date)
    start_date: Mapped[datetime.date | None] = mapped_column(Date)
    qualification_requirements: Mapped[str | None] = mapped_column(Text)
    experience_requirements: Mapped[str | None] = mapped_column(Text)
    raw_description: Mapped[str | None] = mapped_column(Text)
    # LLM-extracted fields (populated by app/llm/extract.py). seniority is a single
    # token; key_responsibilities is a JSON array of short phrases; summary is prose.
    # extracted_at marks a successful extraction (NULL = not yet / needs (re)extracting).
    seniority: Mapped[str | None] = mapped_column(Text)
    key_responsibilities: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    extracted_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # analyze_job's cached output (JSON object) — see docs/database-schema.md.
    requirements_checklist: Mapped[str | None] = mapped_column(Text)
    requirements_checklist_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Stamped by app/llm/quickscreen.py's cheap pre-extraction pass, on both
    # outcomes. quick_screen_score is 0-100 on a real screen; NULL with
    # quick_screen_at set means the screen errored and failed open (job still
    # proceeds to extraction) rather than a genuine low score.
    quick_screen_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    quick_screen_score: Mapped[int | None] = mapped_column(Integer)
    # Flagged when the listing looks closed: a revisit found no description where one
    # was captured (content_script.js::main(), on a page the user opened), or the side
    # panel's background re-check saw it twice (app/availability.py). The backend never
    # visits Seek itself (Seek Access Policy). Cleared again by any later capture that
    # carries a description (POST /ingest). Never set on an applied job.
    expired_detected_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Availability re-checks (app/availability.py, docs/database-schema.md):
    # last_seen_live_at is the last time the listing was seen live (a capture with its
    # page open, or a re-check that found the description). It defaults to creation,
    # because a row is only ever created from a page the user had open. The LLM pipeline
    # only spends on a job seen live recently. availability_checked_at is the last
    # re-check verdict of any kind (drives "due" and the daily cap);
    # availability_misses counts consecutive "description gone" verdicts (two flag it).
    last_seen_live_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc)
    )
    availability_checked_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    availability_misses: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    # How Seek takes applications for this ad: 'quick' (Seek's own Quick Apply flow) or
    # 'external' (the employer's site), read from the detail page's Apply button text
    # (extension/selectors.js detectApplyType). Seeing the Quick Apply flow's "application
    # sent" page sets 'quick' too. NULL = not known yet; treated like 'external'.
    apply_type: Mapped[str | None] = mapped_column(Text)
    date_scraped: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    job_skills: Mapped[list["JobSkill"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", passive_deletes=True
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint(
            "source", "source_job_id", name="uq_job_listings_source_source_job_id"
        ),
        Index("idx_job_listings_scraped", "date_scraped"),
        Index("idx_job_listings_classification", "classification"),  # categorical pre-filter
    )


class JobSkill(Base):
    """Skills extracted from a listing; not FK'd to the user skills table."""

    __tablename__ = "job_skills"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    job_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("job_listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    skill_type: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="hard"
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    job: Mapped["JobListing"] = relationship(back_populates="job_skills")

    __table_args__ = (
        Index("idx_job_skills_job", "job_id"),
        Index("idx_job_skills_name", "name"),  # keyword matching
    )


# ---------------------------------------------------------------------------
# Bridge: matches + cover_letters
# ---------------------------------------------------------------------------
class Match(Base):
    """Per-user relevance linking a profile to a job. ``score`` is the truth."""

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("job_listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    score: Mapped[Decimal | None] = mapped_column(Numeric)  # 0-100, source of truth
    # When ``score`` was last WRITTEN (match_job / quick-screen). Distinct from
    # created_at: a job re-scored against an updated profile keeps its old
    # created_at but must stop counting as stale, which is what the miner's
    # post-profile-update weighting keys off. NULL on rows from before this
    # column existed; read those as created_at.
    scored_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    reasoning: Mapped[str | None] = mapped_column(Text)
    gaps: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="new"
    )
    # Stamped when status transitions to 'applied' (idempotent — re-marking
    # applied does not reset it). Nullable = never applied.
    applied_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # How applied_at was recorded, set together with it (never changed afterwards):
    # 'auto' = the extension saw Seek's Quick Apply "application sent" page
    # (POST /jobs/{id}/quick-apply-sent); 'manual' = the user pressed Mark Applied.
    # NULL on rows applied before migration c4e8a2f6b913.
    applied_via: Mapped[str | None] = mapped_column(Text)
    # The user recorded an interview for this application (Applied tab's "+ Interview").
    # Status stays 'applied' and applied_at stays set, so the GET /jobs?status=applied
    # filter (applied_at IS NOT NULL) is unaffected.
    # NULL = none recorded.
    interview_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Soft delete for the sidebar's bulk "delete jobs below score" action.
    # NULL = visible. The row is kept rather than deleted because the
    # suggestion miner ranks phrases against the baseline of ALL scored
    # matches, and removing the low scorers raises that baseline and flattens
    # the contrast the ranking depends on. Hidden matches stay out of /jobs
    # but still count toward the baseline and toward search-performance yield.
    hidden_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Durable Centrelink evidence, set by POST /jobs/{id}/screenshot — see
    # app/api/main.py. screenshot_path is relative to the app dir (served under
    # /screenshots); overwritten (old file deleted) on repeat capture, so it's
    # always the latest screenshot for this match, not a history of all of them.
    # Screenshots expire (see app/retention.py): the FILE is deleted and
    # screenshot_path nulled after SCREENSHOT_TTL_DAYS, but screenshot_taken_at
    # is kept, so "path NULL + taken_at set" means "captured, since expired" and
    # the application record still shows that evidence once existed.
    screenshot_path: Mapped[str | None] = mapped_column(Text)
    screenshot_taken_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    cv_used_id: Mapped[int | None] = mapped_column(
        BIG_INT_FK,
        ForeignKey("user_cvs.id", ondelete="SET NULL"),
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    profile: Mapped["Profile"] = relationship(back_populates="matches")
    job: Mapped["JobListing"] = relationship(back_populates="matches")
    cv_used: Mapped["UserCv | None"] = relationship()
    cover_letter: Mapped["CoverLetter | None"] = relationship(
        back_populates="match", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_matches_user_job"),
        Index("idx_matches_user_score", "user_id", score.desc()),  # ranked dashboard
        Index("idx_matches_status", "status"),
        Index("idx_matches_created", "created_at"),  # retention sweep / miner window
    )


class CoverLetter(Base):
    """The generated document for a match — one row per match."""

    __tablename__ = "cover_letters"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    match_id: Mapped[int] = mapped_column(
        BIG_INT_FK,
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
    )
    generated_content: Mapped[str | None] = mapped_column(Text)
    edited_content: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="draft"
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    # When generated_content was last written (first draft or a regenerate). Saving edits
    # never moves it, unlike updated_at. NULL only on a row the migration couldn't date.
    generated_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True))

    match: Mapped["Match"] = relationship(back_populates="cover_letter")

    __table_args__ = (UniqueConstraint("match_id", name="uq_cover_letters_match"),)


# ---------------------------------------------------------------------------
# Cover-letter pipeline runs
# ---------------------------------------------------------------------------
class LetterRun(Base):
    """One execution of the cover-letter pipeline for a match (persisted state)."""

    __tablename__ = "letter_runs"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    match_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    engine: Mapped[str] = mapped_column(Text, nullable=False)  # 'workflow' | 'agent' (evals: 'tools', 'eval-analyze', 'eval-plant')
    # running | waiting_user | answered | done | budget_stopped | failed | cancelled
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="running")
    state: Mapped[str | None] = mapped_column(Text)  # JSON LetterState
    final_draft_version: Mapped[int | None] = mapped_column(Integer)  # the draft handed back (best if not clean)
    tool_calls: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), nullable=False, server_default="0")
    started_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True))

    steps: Mapped[list["LetterRunStep"]] = relationship(
        back_populates="run", passive_deletes=True, order_by="LetterRunStep.seq"
    )

    __table_args__ = (
        Index("idx_letter_runs_match", "match_id"),
        Index("idx_letter_runs_status", "status"),  # waiting_user / answered runs
    )


class LetterRunStep(Base):
    """One tool call within a run."""

    __tablename__ = "letter_run_steps"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("letter_runs.id", ondelete="CASCADE"), nullable=False
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    tool: Mapped[str] = mapped_column(Text, nullable=False)
    args: Mapped[str | None] = mapped_column(Text)  # JSON
    result_summary: Mapped[str | None] = mapped_column(Text)  # JSON
    error: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    run: Mapped["LetterRun"] = relationship(back_populates="steps")

    __table_args__ = (UniqueConstraint("run_id", "seq", name="uq_letter_run_steps_seq"),)


# ---------------------------------------------------------------------------
# Remembered "no" answers + the to-work-on list (plan §5.9)
# ---------------------------------------------------------------------------
class GapDecision(Base):
    """A skill the user said they don't have (an ask_user "No"). Each gap is asked
    once, and the active rows are the to-work-on list. ``skill_key`` is
    ``normalise_skill()`` output and NOT an FK to ``skills``."""

    __tablename__ = "gap_decisions"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    skill_key: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    requirement_text: Mapped[str | None] = mapped_column(Text)
    # The most recent "No": a new "No" to a cleared item reopens the row and resets it.
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    cleared_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True))

    sightings: Mapped[list["GapSighting"]] = relationship(
        back_populates="gap", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("user_id", "skill_key", name="uq_gap_decisions_user_key"),
    )


class GapSighting(Base):
    """One ad that asked for a remembered "no" skill. ``job_id`` is a label, not an
    FK, and the title is copied in, so retention purges of job rows keep the count."""

    __tablename__ = "gap_sightings"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    gap_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("gap_decisions.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(BIG_INT_FK, nullable=False)
    job_title: Mapped[str | None] = mapped_column(Text)
    importance: Mapped[str | None] = mapped_column(Text)  # essential | important | nice_to_have | NULL
    source: Mapped[str] = mapped_column(Text, nullable=False)  # scan | letter_run | seed
    seen_at: Mapped[datetime.datetime] = mapped_column(  # when the ad was seen (job's date_scraped)
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    gap: Mapped["GapDecision"] = relationship(back_populates="sightings")

    __table_args__ = (
        UniqueConstraint("gap_id", "job_id", name="uq_gap_sightings_gap_job"),
        Index("idx_gap_sightings_seen", "seen_at"),
    )


# ---------------------------------------------------------------------------
# Quick Apply question bank (plan §10.1, Phase 9)
# ---------------------------------------------------------------------------
class ScreeningQuestion(Base):
    """One employer question from a Seek Quick Apply form, shared across jobs (and
    users). Identity is ``lib:AU_Q_<n>`` for Seek library questions, else a
    fingerprint of the normalised text, type and options (app/screening/identity.py).
    Never holds an answer: Seek pre-fills those, and the extension never reads them."""

    __tablename__ = "screening_questions"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    identity_key: Mapped[str] = mapped_column(Text, nullable=False)
    library_id: Mapped[str | None] = mapped_column(Text)       # "AU_Q_6"
    library_version: Mapped[str | None] = mapped_column(Text)  # "10", latest seen
    text: Mapped[str] = mapped_column(Text, nullable=False)
    normalised_text: Mapped[str] = mapped_column(Text, nullable=False)
    input_type: Mapped[str] = mapped_column(Text, nullable=False)  # single | multi | dropdown | text
    options: Mapped[str | None] = mapped_column(Text)  # JSON array of labels
    kind: Mapped[str] = mapped_column(Text, nullable=False, server_default="unknown")
    strategy: Mapped[str | None] = mapped_column(Text)
    parameters: Mapped[str | None] = mapped_column(Text)  # JSON object
    classified_by: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="new")
    times_seen: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    first_seen_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_seen_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("identity_key", name="uq_screening_questions_identity_key"),
        Index("idx_screening_questions_status", "status"),
    )


class JobScreeningQuestion(Base):
    """A bank question on one job's form, in order, with Seek's per-form ids. No
    relationship on JobListing on purpose: job deletes rely on the DB cascade."""

    __tablename__ = "job_screening_questions"

    job_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("job_listings.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("screening_questions.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    seek_question_id: Mapped[str] = mapped_column(Text, nullable=False)
    field_name: Mapped[str] = mapped_column(Text, nullable=False)
    option_values: Mapped[str | None] = mapped_column(Text)  # JSON [{"value", "label"}]
    # JSON: the app's draft answer to an open-ended question (Phase 9c, app/screening/drafts.py)
    draft: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_seen_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    question: Mapped["ScreeningQuestion"] = relationship()

    __table_args__ = (
        Index("idx_job_screening_questions_question", "question_id"),
    )


# ---------------------------------------------------------------------------
# Centrelink evidence bundles (docs/centrelink-ease-apply-plan.md, part 2)
# ---------------------------------------------------------------------------
class EvidenceBundle(Base):
    """One PDF of Quick Apply screenshots made for upload to Centrelink. The file lives
    in ``<screenshots folder>/centrelink_ready/<filename>`` and is kept forever; deleting
    the row (Undo) puts its applications back as unreported."""

    __tablename__ = "evidence_bundles"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    job_count: Mapped[int] = mapped_column(Integer, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    items: Mapped[list["EvidenceBundleItem"]] = relationship(
        back_populates="bundle", passive_deletes=True
    )


class EvidenceBundleItem(Base):
    """An application whose screenshot went into a bundle, i.e. has been reported.
    ``match_id`` is unique: an application is reported once. "Unreported" = applied,
    with a screenshot, and no row here."""

    __tablename__ = "evidence_bundle_items"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    bundle_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("evidence_bundles.id", ondelete="CASCADE"), nullable=False
    )
    match_id: Mapped[int] = mapped_column(
        BIG_INT_FK, ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )

    bundle: Mapped["EvidenceBundle"] = relationship(back_populates="items")

    __table_args__ = (
        UniqueConstraint("match_id", name="uq_evidence_bundle_items_match"),
        Index("idx_evidence_bundle_items_bundle", "bundle_id"),
    )


# ---------------------------------------------------------------------------
# LLM cost tracking
# ---------------------------------------------------------------------------
class LlmUsage(Base):
    """One row per LLM call: tokens + estimated USD. Feeds the budget guard.

    ``job_id`` / ``match_id`` / ``run_id`` are plain labels, deliberately NOT
    foreign keys: the spend log must outlive the rows it describes (a retention
    purge or a deleted match must not erase what was already spent, or the
    total-budget cap would quietly reset).
    """

    __tablename__ = "llm_usage"

    id: Mapped[int] = mapped_column(BIG_INT_PK, primary_key=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    task: Mapped[str] = mapped_column(Text, nullable=False)  # 'extract', 'match', ...
    tier: Mapped[str] = mapped_column(Text, nullable=False)  # 'small' | 'mid' | 'strong'
    model: Mapped[str] = mapped_column(Text, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    thinking_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    cached_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), nullable=False, server_default="0")
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    job_id: Mapped[int | None] = mapped_column(BIG_INT_FK)
    match_id: Mapped[int | None] = mapped_column(BIG_INT_FK)
    run_id: Mapped[int | None] = mapped_column(BIG_INT_FK)
    # Which tier the provider says served the call: 'standard' | 'flex' (Flex PayGo, billed at
    # client.FLEX_DISCOUNT of the price). NULL = said nothing, or a row from before the column: standard.
    service_tier: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (Index("idx_llm_usage_created", "created_at"),)
