"""HTML parsing functions for Moodle elearning pages.

Pure functions that take HTML strings and return data model instances.
No HTTP requests — that's the scraper's job.
"""

import re
from urllib.parse import urlparse, parse_qs

from bs4 import BeautifulSoup

from .models import (
    Activity,
    AssignmentInfo,
    CourseInfo,
    CourseSection,
    PageContent,
    QuizInfo,
    ResourceInfo,
)
from .schema import ACTIVITY_TYPES, SELECTORS

_ID_RE = re.compile(r"id=(\d+)")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _clean_text(s: str | None) -> str:
    """Strip whitespace and normalise non-breaking spaces."""
    if not s:
        return ""
    return s.replace("\u00a0", " ").strip()


def _extract_id(url: str) -> str:
    """Extract the ``id`` query parameter from a Moodle URL."""
    if not url:
        return ""
    m = _ID_RE.search(url)
    if m:
        return m.group(1)
    parsed = parse_qs(urlparse(url).query)
    ids = parsed.get("id", [])
    return ids[0] if ids else ""


def _detect_activity_type(url: str) -> str:
    """Return the activity type string for a Moodle mod URL."""
    if not url:
        return ""
    for pattern, atype in ACTIVITY_TYPES.items():
        if pattern in url:
            return atype
    return ""


# ---------------------------------------------------------------------------
# Login helpers
# ---------------------------------------------------------------------------

def parse_login_token(html: str) -> str:
    """Extract the ``logintoken`` hidden input value from the login page."""
    tag = _soup(html).select_one(SELECTORS["login_token"])
    if tag is None:
        return ""
    return tag.get("value", "")


def parse_is_logged_in(html: str) -> bool:
    """Return True when the page contains a logout form (user is logged in)."""
    soup = _soup(html)
    if soup.select_one(SELECTORS["logout_form"]):
        return True
    # Fallback: if the login username field is present the user is NOT logged in.
    if soup.select_one(SELECTORS["login_check"]):
        return False
    # Ambiguous — assume logged in if neither marker found.
    return True


# ---------------------------------------------------------------------------
# Course page
# ---------------------------------------------------------------------------

def parse_course_page(html: str, course_id: str) -> CourseInfo:
    """Parse ``/course/view.php`` into a :class:`CourseInfo` with sections."""
    soup = _soup(html)

    title_el = soup.select_one(SELECTORS["course_title"])
    course_name = _clean_text(title_el.get_text()) if title_el else ""

    sections: list[CourseSection] = []
    for sec_el in soup.select(SELECTORS["course_sections"]):
        sec_title_el = sec_el.select_one(SELECTORS["section_title"])
        sec_title = _clean_text(sec_title_el.get_text()) if sec_title_el else ""

        sec_summary_el = sec_el.select_one(SELECTORS["section_summary"])
        sec_summary = _clean_text(sec_summary_el.get_text()) if sec_summary_el else ""

        activities: list[Activity] = []
        for link_el in sec_el.select(SELECTORS["activity_link"]):
            href = link_el.get("href", "")
            act_type = _detect_activity_type(href)
            if not act_type:
                continue
            name_el = link_el.select_one(SELECTORS["activity_name"])
            act_name = _clean_text(name_el.get_text()) if name_el else _clean_text(link_el.get_text())
            act_id = _extract_id(href)
            activities.append(Activity(
                id=act_id,
                name=act_name,
                activity_type=act_type,
                url=href,
            ))

        sections.append(CourseSection(
            title=sec_title,
            summary=sec_summary,
            activities=activities,
        ))

    return CourseInfo(
        id=course_id,
        name=course_name,
        url=f"/course/view.php?id={course_id}",
        sections=sections,
    )


# ---------------------------------------------------------------------------
# Quiz list & detail
# ---------------------------------------------------------------------------

def parse_quiz_list(html: str, course_id: str) -> list[QuizInfo]:
    """Parse ``/mod/quiz/index.php`` table rows into :class:`QuizInfo` items."""
    soup = _soup(html)
    quizzes: list[QuizInfo] = []

    for row in soup.select(SELECTORS["table_rows"]):
        cells = row.select(SELECTORS["cell"])
        if len(cells) < 2:
            continue

        # c0 = topic/section number, c1 = quiz name + link
        name_el = cells[1].select_one("a") if len(cells) > 1 else None
        if name_el is None:
            # Try c0 as the name column (layout varies)
            name_el = cells[0].select_one("a")
        if name_el is None:
            continue

        name = _clean_text(name_el.get_text())
        link = name_el.get("href", "")
        quiz_id = _extract_id(link)
        if not quiz_id:
            continue

        close_date = _clean_text(cells[2].get_text()) if len(cells) > 2 else ""
        grade = _clean_text(cells[3].get_text()) if len(cells) > 3 else ""

        quizzes.append(QuizInfo(
            id=quiz_id,
            name=name,
            url=link,
            close_date=close_date,
            grade=grade,
        ))

    return quizzes


def parse_quiz_detail(html: str, quiz_id: str) -> QuizInfo:
    """Parse ``/mod/quiz/view.php`` into a single :class:`QuizInfo`."""
    soup = _soup(html)

    title_el = soup.select_one(SELECTORS["course_title"])
    name = _clean_text(title_el.get_text()) if title_el else ""

    desc_el = soup.select_one(SELECTORS["quiz_description"])
    description = _clean_text(desc_el.get_text()) if desc_el else ""

    close_date = ""
    attempts_allowed = ""

    # Parse .quizinfo block — may use table rows or <p>/<li> elements.
    info_block = soup.select_one(SELECTORS["quiz_info"])
    if info_block:
        for row in info_block.select("tr"):
            label = _clean_text(row.select_one("th").get_text()).lower() if row.select_one("th") else ""
            value = _clean_text(row.select_one("td").get_text()) if row.select_one("td") else ""
            if "attempts allowed" in label:
                attempts_allowed = value
            elif "close" in label:
                close_date = value

        for el in info_block.select("p, li"):
            text = _clean_text(el.get_text())
            lower = text.lower()
            if lower.startswith("attempts allowed"):
                attempts_allowed = text.split(":", 1)[-1].strip()
            elif lower.startswith("close"):
                close_date = text.split(":", 1)[-1].strip()

    # Parse attempt summary table for grade.
    grade = ""
    attempts_table = soup.select_one(SELECTORS["quiz_attempts_table"])
    if attempts_table:
        for row in attempts_table.select("tr"):
            label = _clean_text(row.select_one("th").get_text()).lower() if row.select_one("th") else ""
            value = _clean_text(row.select_one("td").get_text()) if row.select_one("td") else ""
            if "grade" in label:
                grade = value

    return QuizInfo(
        id=quiz_id,
        name=name,
        url=f"/mod/quiz/view.php?id={quiz_id}",
        description=description,
        close_date=close_date,
        attempts_allowed=attempts_allowed,
        grade=grade,
    )


# ---------------------------------------------------------------------------
# Assignment list & detail
# ---------------------------------------------------------------------------

def parse_assignment_list(html: str, course_id: str) -> list[AssignmentInfo]:
    """Parse ``/mod/assign/index.php`` table rows."""
    soup = _soup(html)
    assignments: list[AssignmentInfo] = []

    for row in soup.select(SELECTORS["table_rows"]):
        cells = row.select(SELECTORS["cell"])
        if len(cells) < 2:
            continue

        name_el = cells[1].select_one("a") if len(cells) > 1 else None
        if name_el is None:
            name_el = cells[0].select_one("a")
        if name_el is None:
            continue

        name = _clean_text(name_el.get_text())
        link = name_el.get("href", "")
        assign_id = _extract_id(link)
        if not assign_id:
            continue

        due_date = _clean_text(cells[2].get_text()) if len(cells) > 2 else ""
        submission_status = _clean_text(cells[3].get_text()) if len(cells) > 3 else ""
        grade = _clean_text(cells[4].get_text()) if len(cells) > 4 else ""

        assignments.append(AssignmentInfo(
            id=assign_id,
            name=name,
            url=link,
            due_date=due_date,
            submission_status=submission_status,
            grade=grade,
        ))

    return assignments


def parse_assignment_detail(html: str, assign_id: str) -> AssignmentInfo:
    """Parse ``/mod/assign/view.php`` into a single :class:`AssignmentInfo`."""
    soup = _soup(html)

    title_el = soup.select_one(SELECTORS["course_title"])
    name = _clean_text(title_el.get_text()) if title_el else ""

    desc_el = soup.select_one(SELECTORS["assign_description"])
    description = _clean_text(desc_el.get_text()) if desc_el else ""

    due_date = ""
    submission_status = ""
    grade = ""
    attached_files: list[str] = []

    for row in soup.select(SELECTORS["assign_summary_table"]):
        th = row.select_one("th")
        td = row.select_one("td")
        if th is None or td is None:
            continue
        label = _clean_text(th.get_text()).lower()
        value = _clean_text(td.get_text())

        if "submission status" in label:
            submission_status = value
        elif "grading status" in label:
            pass  # not mapped to model but parsed for completeness
        elif "due date" in label:
            due_date = value
        elif "grade" in label:
            grade = value
        elif "file submissions" in label:
            for a in td.select("a"):
                fname = _clean_text(a.get_text())
                if fname:
                    attached_files.append(fname)
            if not attached_files and value:
                attached_files.append(value)

    # Also pick up files from the dedicated selector.
    for a in soup.select(SELECTORS["assign_files"]):
        fname = _clean_text(a.get_text())
        if fname and fname not in attached_files:
            attached_files.append(fname)

    return AssignmentInfo(
        id=assign_id,
        name=name,
        url=f"/mod/assign/view.php?id={assign_id}",
        description=description,
        due_date=due_date,
        submission_status=submission_status,
        grade=grade,
        attached_files=attached_files,
    )


# ---------------------------------------------------------------------------
# Resources / Page / Folder
# ---------------------------------------------------------------------------

def parse_resources_page(html: str) -> list[ResourceInfo]:
    """Parse ``/course/resources.php`` table rows."""
    soup = _soup(html)
    resources: list[ResourceInfo] = []

    for row in soup.select(SELECTORS["table_rows"]):
        cells = row.select(SELECTORS["cell"])
        if len(cells) < 2:
            continue

        name_el = cells[1].select_one("a") if len(cells) > 1 else cells[0].select_one("a")
        if name_el is None:
            continue

        name = _clean_text(name_el.get_text())
        link = name_el.get("href", "")
        res_id = _extract_id(link)
        if not res_id:
            continue

        file_type = ""
        file_size = ""
        # Some Moodle themes put type/size in later columns.
        if len(cells) > 2:
            file_type = _clean_text(cells[2].get_text())
        if len(cells) > 3:
            file_size = _clean_text(cells[3].get_text())

        resources.append(ResourceInfo(
            id=res_id,
            name=name,
            url=link,
            file_type=file_type,
            file_size=file_size,
        ))

    return resources


def parse_page_content(html: str, page_id: str) -> PageContent:
    """Parse ``/mod/page/view.php`` into a :class:`PageContent`."""
    soup = _soup(html)

    title_el = soup.select_one(SELECTORS["course_title"])
    name = _clean_text(title_el.get_text()) if title_el else ""

    content_el = soup.select_one(SELECTORS["page_content"])
    html_content = str(content_el) if content_el else ""
    text_content = _clean_text(content_el.get_text()) if content_el else ""

    return PageContent(
        id=page_id,
        name=name,
        html_content=html_content,
        text_content=text_content,
    )


def parse_folder_contents(html: str) -> list[ResourceInfo]:
    """Parse ``/mod/folder/view.php`` file list."""
    soup = _soup(html)
    resources: list[ResourceInfo] = []

    for a in soup.select(SELECTORS["folder_files"]):
        name = _clean_text(a.get_text())
        link = a.get("href", "")
        if not name or not link:
            continue
        res_id = _extract_id(link)
        resources.append(ResourceInfo(
            id=res_id,
            name=name,
            url=link,
        ))

    return resources
