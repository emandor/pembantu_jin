"""HTTP session management and page fetching for Moodle elearning scraping."""

import logging
import time

import requests

from .models import (
    AssignmentInfo,
    CourseInfo,
    MoodleConfig,
    PageContent,
    QuizInfo,
    ResourceInfo,
    ScrapedCourse,
)
from .schema import HEADERS, MAX_RETRIES, RETRY_BACKOFF, URLS

logger = logging.getLogger(__name__)


class MoodleSession:
    """Manages an authenticated Moodle HTTP session with rate limiting and retries."""

    def __init__(self, config: MoodleConfig) -> None:
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._last_request_time: float = 0.0

    # -- internal helpers --

    def _rate_limit(self) -> None:
        """Sleep if needed to maintain config.rate_per_sec."""
        if self._last_request_time == 0.0:
            return
        delay = (1.0 / self.config.rate_per_sec) if self.config.rate_per_sec > 0 else 0
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < delay:
            time.sleep(delay - elapsed)

    def _url(self, key: str, **kwargs: str) -> str:
        """Build a URL from URLS template with base=config.base_url."""
        return URLS[key].format(base=self.config.base_url, **kwargs)

    def _get(self, url: str) -> str:
        """Rate-limited GET with retries. Returns response text."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._rate_limit()
                self._last_request_time = time.monotonic()
                resp = self.session.get(url, timeout=self.config.timeout)
                resp.raise_for_status()
                return resp.text
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    logger.error("GET %s failed after %d attempts: %s", url, MAX_RETRIES, exc)
                    raise
                wait = RETRY_BACKOFF * (2 ** (attempt - 1))
                logger.warning("GET %s attempt %d failed (%s), retrying in %.1fs", url, attempt, exc, wait)
                time.sleep(wait)
        return ""  # unreachable, satisfies type checker

    def _post(self, url: str, data: dict) -> str:
        """Rate-limited POST with retries. Returns response text."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._rate_limit()
                self._last_request_time = time.monotonic()
                resp = self.session.post(url, data=data, timeout=self.config.timeout)
                resp.raise_for_status()
                return resp.text
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    logger.error("POST %s failed after %d attempts: %s", url, MAX_RETRIES, exc)
                    raise
                wait = RETRY_BACKOFF * (2 ** (attempt - 1))
                logger.warning("POST %s attempt %d failed (%s), retrying in %.1fs", url, attempt, exc, wait)
                time.sleep(wait)
        return ""

    def _get_raw(self, url: str) -> requests.Response:
        """Rate-limited GET returning the raw Response (for downloads)."""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self._rate_limit()
                self._last_request_time = time.monotonic()
                resp = self.session.get(url, timeout=self.config.timeout, stream=True)
                resp.raise_for_status()
                return resp
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    logger.error("GET (raw) %s failed after %d attempts: %s", url, MAX_RETRIES, exc)
                    raise
                wait = RETRY_BACKOFF * (2 ** (attempt - 1))
                logger.warning("GET (raw) %s attempt %d failed (%s), retrying in %.1fs", url, attempt, exc, wait)
                time.sleep(wait)
        raise RuntimeError("unreachable")

    # -- authentication --

    def login(self) -> bool:
        """Authenticate with Moodle. Returns True on success."""
        from .parser import parse_is_logged_in, parse_login_token

        logger.info("Logging in to %s as %s", self.config.base_url, self.config.username)

        # Step 1: GET login page
        login_url = self._url("login")
        html = self._get(login_url)

        # Step 2: Already logged in?
        if parse_is_logged_in(html):
            logger.info("Already logged in")
            return True

        # Step 3: Extract logintoken
        token = parse_login_token(html)
        if not token:
            logger.error("Could not extract logintoken from login page")
            return False

        # Step 4: POST credentials
        self._post(login_url, data={
            "username": self.config.username,
            "password": self.config.password,
            "logintoken": token,
        })

        # Step 5: Verify login by checking courses page
        courses_html = self._get(self._url("courses"))
        if parse_is_logged_in(courses_html):
            logger.info("Login successful")
            return True

        logger.error("Login verification failed — still seeing login form")
        return False

    def logout(self) -> None:
        """Log out of the Moodle session."""
        try:
            self._get(self._url("logout"))
            logger.info("Logged out")
        except requests.RequestException as exc:
            logger.warning("Logout request failed: %s", exc)

    # -- page fetchers --

    def get_course_page(self, course_id: str) -> CourseInfo:
        from .parser import parse_course_page

        html = self._get(self._url("course_view", id=course_id))
        return parse_course_page(html, course_id)

    def get_quiz_list(self, course_id: str) -> list[QuizInfo]:
        from .parser import parse_quiz_list

        html = self._get(self._url("quiz_index", id=course_id))
        return parse_quiz_list(html, course_id)

    def get_quiz_detail(self, quiz_id: str) -> QuizInfo:
        from .parser import parse_quiz_detail

        html = self._get(self._url("quiz_view", id=quiz_id))
        return parse_quiz_detail(html, quiz_id)

    def get_assignment_list(self, course_id: str) -> list[AssignmentInfo]:
        from .parser import parse_assignment_list

        html = self._get(self._url("assign_index", id=course_id))
        return parse_assignment_list(html, course_id)

    def get_assignment_detail(self, assign_id: str) -> AssignmentInfo:
        from .parser import parse_assignment_detail

        html = self._get(self._url("assign_view", id=assign_id))
        return parse_assignment_detail(html, assign_id)

    def get_resources(self, course_id: str) -> list[ResourceInfo]:
        from .parser import parse_resources_page

        html = self._get(self._url("resources", id=course_id))
        return parse_resources_page(html)

    def get_page_content(self, page_id: str) -> PageContent:
        from .parser import parse_page_content

        html = self._get(self._url("page_view", id=page_id))
        return parse_page_content(html, page_id)

    def get_folder_contents(self, folder_id: str) -> list[ResourceInfo]:
        from .parser import parse_folder_contents

        html = self._get(self._url("folder_view", id=folder_id))
        return parse_folder_contents(html)

    # -- orchestration --

    def scrape_course(self, course_id: str) -> ScrapedCourse:
        """Scrape all available content for a single course."""
        result = ScrapedCourse()

        # Course page
        try:
            result.course = self.get_course_page(course_id)
            logger.info("Scraped course page: %s", result.course.name)
        except Exception as exc:
            logger.warning("Failed to scrape course page %s: %s", course_id, exc)
            return result

        # Identify activity types from course sections
        quiz_ids: list[str] = []
        assign_ids: list[str] = []
        page_ids: list[str] = []
        folder_ids: list[str] = []

        for section in result.course.sections:
            for activity in section.activities:
                if activity.activity_type == "quiz":
                    quiz_ids.append(activity.id)
                elif activity.activity_type == "assign":
                    assign_ids.append(activity.id)
                elif activity.activity_type == "page":
                    page_ids.append(activity.id)
                elif activity.activity_type == "folder":
                    folder_ids.append(activity.id)

        # Quizzes
        for qid in quiz_ids:
            try:
                result.quizzes.append(self.get_quiz_detail(qid))
            except Exception as exc:
                logger.warning("Failed to scrape quiz %s: %s", qid, exc)

        # Assignments
        for aid in assign_ids:
            try:
                result.assignments.append(self.get_assignment_detail(aid))
            except Exception as exc:
                logger.warning("Failed to scrape assignment %s: %s", aid, exc)

        # Resources (from resources index page)
        try:
            result.resources = self.get_resources(course_id)
        except Exception as exc:
            logger.warning("Failed to scrape resources for course %s: %s", course_id, exc)

        # Pages
        for pid in page_ids:
            try:
                result.pages.append(self.get_page_content(pid))
            except Exception as exc:
                logger.warning("Failed to scrape page %s: %s", pid, exc)

        # Folders — merge into resources
        for fid in folder_ids:
            try:
                result.resources.extend(self.get_folder_contents(fid))
            except Exception as exc:
                logger.warning("Failed to scrape folder %s: %s", fid, exc)

        logger.info(
            "Course %s scrape complete: %d quizzes, %d assignments, %d resources, %d pages",
            course_id,
            len(result.quizzes),
            len(result.assignments),
            len(result.resources),
            len(result.pages),
        )
        return result
