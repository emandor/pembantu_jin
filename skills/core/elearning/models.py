"""Data models for Moodle elearning content scraping."""

from dataclasses import dataclass, field


@dataclass
class MoodleConfig:
    """Configuration for connecting to a Moodle instance."""

    base_url: str = "https://elearning.budiluhur.ac.id"
    username: str = ""
    password: str = ""
    timeout: int = 15
    rate_per_sec: float = 1.0
    rate_burst: int = 2
    max_file_size_mb: int = 50
    cache_dir: str = "~/.cache/skills/elearning"


@dataclass
class Activity:
    """A single activity (quiz, assignment, resource, page, etc.) within a course section."""

    id: str
    name: str
    activity_type: str  # quiz, assign, resource, page, folder, url
    url: str
    description: str = ""


@dataclass
class CourseSection:
    """A section/topic within a course page."""

    title: str
    summary: str = ""
    activities: list[Activity] = field(default_factory=list)


@dataclass
class CourseInfo:
    """Top-level course information from the course main page."""

    id: str
    name: str
    url: str
    sections: list[CourseSection] = field(default_factory=list)


@dataclass
class QuizInfo:
    """Quiz metadata and content."""

    id: str
    name: str
    url: str
    description: str = ""
    close_date: str = ""
    attempts_allowed: str = ""
    grade: str = ""


@dataclass
class AssignmentInfo:
    """Assignment metadata and content."""

    id: str
    name: str
    url: str
    description: str = ""
    due_date: str = ""
    submission_status: str = ""
    grade: str = ""
    attached_files: list[str] = field(default_factory=list)


@dataclass
class ResourceInfo:
    """A downloadable resource (PDF, DOCX, PPTX, etc.)."""

    id: str
    name: str
    url: str
    file_type: str = ""
    file_size: str = ""


@dataclass
class PageContent:
    """A Moodle page with text content."""

    id: str
    name: str
    html_content: str = ""
    text_content: str = ""


@dataclass
class ScrapedCourse:
    """Aggregate of all scraped content for a single course."""

    course: CourseInfo | None = None
    quizzes: list[QuizInfo] = field(default_factory=list)
    assignments: list[AssignmentInfo] = field(default_factory=list)
    resources: list[ResourceInfo] = field(default_factory=list)
    pages: list[PageContent] = field(default_factory=list)
    downloaded_files: dict[str, str] = field(default_factory=dict)  # url → local path


@dataclass
class ContentOutput:
    """Final LLM-ready output for a course."""

    course_id: str
    course_name: str
    markdown: str = ""
    file_contents: dict[str, str] = field(default_factory=dict)  # filename → extracted text
