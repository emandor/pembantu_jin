"""Unified content extraction and LLM-ready formatting for Moodle courses."""

import os
from html import unescape
import re

from .models import (
    MoodleConfig,
    CourseInfo,
    CourseSection,
    Activity,
    QuizInfo,
    AssignmentInfo,
    ResourceInfo,
    PageContent,
    ScrapedCourse,
    ContentOutput,
)
from .scraper import MoodleSession
from .downloader import ensure_cache_dir, download_and_extract


def extract_course_content(session: MoodleSession, course_id: str) -> ContentOutput:
    """Orchestrate full course content extraction.

    Steps:
    1. Fetch course page structure (sections + activities)
    2. Fetch and enrich quizzes with detail descriptions
    3. Fetch and enrich assignments with detail descriptions
    4. Fetch resources and download/extract text from files
    5. Collect page content from course sections
    6. Build ScrapedCourse, format as markdown, return ContentOutput
    """
    # 1. Course page
    course = session.get_course_page(course_id)

    # 2. Quizzes
    quizzes = session.get_quiz_list(course_id)
    for quiz in quizzes:
        detail = session.get_quiz_detail(quiz.id)
        if detail and detail.description:
            quiz.description = detail.description
        if detail and detail.close_date:
            quiz.close_date = detail.close_date
        if detail and detail.attempts_allowed:
            quiz.attempts_allowed = detail.attempts_allowed

    # 3. Assignments
    assignments = session.get_assignment_list(course_id)
    for assign in assignments:
        detail = session.get_assignment_detail(assign.id)
        if detail and detail.description:
            assign.description = detail.description
        if detail and detail.due_date:
            assign.due_date = detail.due_date
        if detail and detail.submission_status:
            assign.submission_status = detail.submission_status

    # 4. Resources + file downloads
    resources = session.get_resources(course_id)
    cache_dir = ensure_cache_dir(session.config, course_id)
    file_texts: dict[str, str] = {}
    downloaded: dict[str, str] = {}

    file_texts = download_and_extract(session, resources, cache_dir)
    for res in resources:
        if res.url:
            # Track downloaded files for the output
            local_candidate = cache_dir / res.name
            if local_candidate.exists():
                downloaded[res.url] = str(local_candidate)

    # 5. Page content from course sections
    pages: list[PageContent] = []
    if course and course.sections:
        for section in course.sections:
            for activity in section.activities:
                if activity.activity_type == "page":
                    try:
                        page = session.get_page_content(activity.id)
                        if page:
                            pages.append(page)
                    except Exception:
                        continue

    # 6. Assemble and format
    scraped = ScrapedCourse(
        course=course,
        quizzes=quizzes,
        assignments=assignments,
        resources=resources,
        pages=pages,
        downloaded_files=downloaded,
    )

    markdown = format_for_llm(scraped, file_texts)

    return ContentOutput(
        course_id=course_id,
        course_name=course.name if course else course_id,
        markdown=markdown,
        file_contents=file_texts,
    )


def _strip_html(html: str) -> str:
    """Minimal HTML tag removal and entity decoding."""
    text = re.sub(r"<br\s*/?>", "\n", html)
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)
    return text.strip()


def format_for_llm(
    scraped: ScrapedCourse, file_texts: dict[str, str] | None = None
) -> str:
    """Format scraped course data into structured markdown for LLM consumption."""
    file_texts = file_texts or {}
    parts: list[str] = []

    # Header
    course_name = scraped.course.name if scraped.course else "Unknown Course"
    parts.append(f"# Course: {course_name}\n")

    # Course structure
    if scraped.course and scraped.course.sections:
        parts.append("## Course Structure\n")
        for section in scraped.course.sections:
            parts.append(f"### Section: {section.title}")
            if section.summary:
                summary = _strip_html(section.summary)
                if summary:
                    parts.append(summary)
            for activity in section.activities:
                parts.append(
                    f"- [{activity.activity_type.title()}]: {activity.name}"
                )
            parts.append("")

    # Quizzes
    if scraped.quizzes:
        parts.append("## Quizzes\n")
        for quiz in scraped.quizzes:
            parts.append(f"### {quiz.name}")
            if quiz.close_date:
                parts.append(f"- Close Date: {quiz.close_date}")
            if quiz.attempts_allowed:
                parts.append(f"- Attempts: {quiz.attempts_allowed}")
            if quiz.grade:
                parts.append(f"- Grade: {quiz.grade}")
            if quiz.description:
                desc = _strip_html(quiz.description)
                if desc:
                    parts.append(desc)
            parts.append("")

    # Assignments
    if scraped.assignments:
        parts.append("## Assignments\n")
        for assign in scraped.assignments:
            parts.append(f"### {assign.name}")
            if assign.due_date:
                parts.append(f"- Due Date: {assign.due_date}")
            if assign.submission_status:
                parts.append(f"- Status: {assign.submission_status}")
            if assign.grade:
                parts.append(f"- Grade: {assign.grade}")
            if assign.description:
                desc = _strip_html(assign.description)
                if desc:
                    parts.append(desc)
            parts.append("")

    # Resources
    if scraped.resources:
        parts.append("## Resources\n")
        for res in scraped.resources:
            type_label = f" ({res.file_type})" if res.file_type else ""
            parts.append(f"### {res.name}{type_label}")
            if res.file_size:
                parts.append(f"- Size: {res.file_size}")
            text = file_texts.get(res.name, "")
            if text:
                parts.append(text.strip())
            parts.append("")

    # Pages
    if scraped.pages:
        parts.append("## Pages\n")
        for page in scraped.pages:
            parts.append(f"### {page.name}")
            content = page.text_content or _strip_html(page.html_content)
            if content:
                parts.append(content.strip())
            parts.append("")

    return "\n".join(parts).rstrip() + "\n"


def save_content(output: ContentOutput, output_dir: str) -> str:
    """Save content output as a markdown file. Returns the file path."""
    os.makedirs(output_dir, exist_ok=True)
    safe_name = re.sub(r"[^\w\s-]", "", output.course_name).strip()
    safe_name = re.sub(r"\s+", "_", safe_name) or output.course_id
    filepath = os.path.join(output_dir, f"{safe_name}.md")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(output.markdown)

    return filepath
