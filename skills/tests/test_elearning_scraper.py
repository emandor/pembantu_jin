"""Tests for core.elearning.scraper — MoodleSession HTTP layer."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from unittest.mock import MagicMock, patch, PropertyMock

import pytest
import requests

from core.elearning.models import MoodleConfig
from core.elearning.scraper import MoodleSession
from core.elearning.schema import HEADERS, MAX_RETRIES, RETRY_BACKOFF, URLS


# ===========================================================================
# Helpers
# ===========================================================================

def _make_session(base_url="https://elearning.test", rate=0.0) -> MoodleSession:
    """Create a MoodleSession with rate limiting effectively disabled."""
    cfg = MoodleConfig(base_url=base_url, username="user", password="pass", rate_per_sec=rate)
    return MoodleSession(cfg)


def _mock_response(text="", status_code=200, raise_for_status=None):
    resp = MagicMock(spec=requests.Response)
    resp.text = text
    resp.status_code = status_code
    if raise_for_status:
        resp.raise_for_status.side_effect = raise_for_status
    else:
        resp.raise_for_status.return_value = None
    return resp


# ===========================================================================
# Constructor
# ===========================================================================

class TestMoodleSessionInit:
    def test_stores_config(self):
        ms = _make_session()
        assert ms.config.base_url == "https://elearning.test"
        assert ms.config.username == "user"

    def test_session_headers(self):
        ms = _make_session()
        for k, v in HEADERS.items():
            assert ms.session.headers[k] == v

    def test_initial_last_request_time(self):
        ms = _make_session()
        assert ms._last_request_time == 0.0


# ===========================================================================
# _url
# ===========================================================================

class TestUrl:
    def test_login_url(self):
        ms = _make_session()
        assert ms._url("login") == "https://elearning.test/login/index.php"

    def test_course_view_url(self):
        ms = _make_session()
        url = ms._url("course_view", id="55")
        assert url == "https://elearning.test/course/view.php?id=55"

    def test_quiz_view_url(self):
        ms = _make_session()
        url = ms._url("quiz_view", id="10")
        assert url == "https://elearning.test/mod/quiz/view.php?id=10"


# ===========================================================================
# _rate_limit
# ===========================================================================

class TestRateLimit:
    def test_no_delay_on_first_request(self):
        ms = _make_session(rate=10.0)
        ms._last_request_time = 0.0
        start = time.monotonic()
        ms._rate_limit()
        elapsed = time.monotonic() - start
        assert elapsed < 0.05

    @patch("core.elearning.scraper.time.sleep")
    @patch("core.elearning.scraper.time.monotonic")
    def test_sleeps_when_too_fast(self, mock_monotonic, mock_sleep):
        ms = _make_session(rate=1.0)
        ms._last_request_time = 100.0
        mock_monotonic.return_value = 100.3  # only 0.3s elapsed, need 1.0s
        ms._rate_limit()
        mock_sleep.assert_called_once()
        sleep_arg = mock_sleep.call_args[0][0]
        assert 0.6 < sleep_arg < 0.8

    @patch("core.elearning.scraper.time.sleep")
    @patch("core.elearning.scraper.time.monotonic")
    def test_no_sleep_when_enough_time(self, mock_monotonic, mock_sleep):
        ms = _make_session(rate=1.0)
        ms._last_request_time = 100.0
        mock_monotonic.return_value = 102.0  # 2s elapsed, need 1.0s
        ms._rate_limit()
        mock_sleep.assert_not_called()

    def test_zero_rate_no_delay(self):
        ms = _make_session(rate=0.0)
        ms._last_request_time = 100.0
        # rate_per_sec=0 means delay=0
        start = time.monotonic()
        ms._rate_limit()
        assert time.monotonic() - start < 0.05


# ===========================================================================
# _get
# ===========================================================================

class TestGet:
    def test_returns_text(self):
        ms = _make_session()
        resp = _mock_response(text="<html>ok</html>")
        ms.session.get = MagicMock(return_value=resp)
        assert ms._get("http://example.com") == "<html>ok</html>"

    def test_calls_raise_for_status(self):
        ms = _make_session()
        resp = _mock_response(text="ok")
        ms.session.get = MagicMock(return_value=resp)
        ms._get("http://example.com")
        resp.raise_for_status.assert_called_once()

    @patch("core.elearning.scraper.time.sleep")
    def test_retries_on_failure(self, mock_sleep):
        ms = _make_session()
        fail_resp = _mock_response(raise_for_status=requests.ConnectionError("fail"))
        ok_resp = _mock_response(text="ok")
        ms.session.get = MagicMock(side_effect=[fail_resp, ok_resp])
        result = ms._get("http://example.com")
        assert result == "ok"
        assert ms.session.get.call_count == 2

    @patch("core.elearning.scraper.time.sleep")
    def test_raises_after_max_retries(self, mock_sleep):
        ms = _make_session()
        fail_resp = _mock_response(raise_for_status=requests.ConnectionError("fail"))
        ms.session.get = MagicMock(return_value=fail_resp)
        with pytest.raises(requests.ConnectionError):
            ms._get("http://example.com")
        assert ms.session.get.call_count == MAX_RETRIES

    def test_updates_last_request_time(self):
        ms = _make_session()
        resp = _mock_response(text="ok")
        ms.session.get = MagicMock(return_value=resp)
        ms._get("http://example.com")
        assert ms._last_request_time > 0


# ===========================================================================
# login
# ===========================================================================

class TestLogin:
    def _setup_login_mocks(self, ms, login_html, post_html, verify_html):
        """Wire up _get and _post mocks for the login flow."""
        ms._get = MagicMock(side_effect=[login_html, verify_html])
        ms._post = MagicMock(return_value=post_html)

    def test_successful_login(self):
        ms = _make_session()
        login_page = """
        <html><body>
        <form><input name="logintoken" value="tok123">
        <input id="username" name="username"></form>
        </body></html>
        """
        post_response = "<html>redirecting</html>"
        verify_page = """
        <html><body>
        <form action="https://elearning.test/login/logout.php" method="post">
        <button>Logout</button></form>
        </body></html>
        """
        self._setup_login_mocks(ms, login_page, post_response, verify_page)
        assert ms.login() is True
        ms._post.assert_called_once()
        post_data = ms._post.call_args[1]["data"]
        assert post_data["username"] == "user"
        assert post_data["password"] == "pass"
        assert post_data["logintoken"] == "tok123"

    def test_already_logged_in(self):
        ms = _make_session()
        logged_in_page = """
        <html><body>
        <form action="https://elearning.test/login/logout.php" method="post">
        <button>Logout</button></form>
        </body></html>
        """
        ms._get = MagicMock(return_value=logged_in_page)
        assert ms.login() is True
        ms._get.assert_called_once()

    def test_missing_token(self):
        ms = _make_session()
        no_token_page = """
        <html><body>
        <form><input id="username" name="username"></form>
        </body></html>
        """
        ms._get = MagicMock(return_value=no_token_page)
        assert ms.login() is False

    def test_login_verification_fails(self):
        ms = _make_session()
        login_page = """
        <html><body>
        <form><input name="logintoken" value="tok">
        <input id="username" name="username"></form>
        </body></html>
        """
        still_login_page = """
        <html><body>
        <form><input id="username" name="username"></form>
        </body></html>
        """
        self._setup_login_mocks(ms, login_page, "<html></html>", still_login_page)
        assert ms.login() is False


# ===========================================================================
# Page fetcher methods
# ===========================================================================

class TestPageFetchers:
    def test_get_course_page(self):
        ms = _make_session()
        html = '<html><body><h1 class="h2">Course</h1></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_course_page("55")
        ms._get.assert_called_once_with("https://elearning.test/course/view.php?id=55")
        assert result.id == "55"
        assert result.name == "Course"

    def test_get_quiz_list(self):
        ms = _make_session()
        html = '<html><body><table class="generaltable"><tbody></tbody></table></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_quiz_list("55")
        ms._get.assert_called_once_with("https://elearning.test/mod/quiz/index.php?id=55")
        assert result == []

    def test_get_quiz_detail(self):
        ms = _make_session()
        html = '<html><body><h1 class="h2">Q1</h1></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_quiz_detail("10")
        ms._get.assert_called_once_with("https://elearning.test/mod/quiz/view.php?id=10")
        assert result.id == "10"

    def test_get_assignment_list(self):
        ms = _make_session()
        html = '<html><body><table class="generaltable"><tbody></tbody></table></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_assignment_list("55")
        ms._get.assert_called_once_with("https://elearning.test/mod/assign/index.php?id=55")
        assert result == []

    def test_get_assignment_detail(self):
        ms = _make_session()
        html = '<html><body><h1 class="h2">A1</h1></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_assignment_detail("20")
        assert result.id == "20"

    def test_get_resources(self):
        ms = _make_session()
        html = '<html><body><table class="generaltable"><tbody></tbody></table></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_resources("55")
        ms._get.assert_called_once_with("https://elearning.test/course/resources.php?id=55")
        assert result == []

    def test_get_page_content(self):
        ms = _make_session()
        html = '<html><body><h1 class="h2">Page</h1><div id="region-main"><div class="generalbox"><p>Hello</p></div></div></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_page_content("40")
        assert result.id == "40"
        assert "Hello" in result.text_content

    def test_get_folder_contents(self):
        ms = _make_session()
        html = '<html><body><div class="fp-filename-icon"><a href="/file.pdf?id=50">file.pdf</a></div></body></html>'
        ms._get = MagicMock(return_value=html)
        result = ms.get_folder_contents("60")
        ms._get.assert_called_once_with("https://elearning.test/mod/folder/view.php?id=60")
        assert len(result) == 1
        assert result[0].name == "file.pdf"


# ===========================================================================
# scrape_course orchestration
# ===========================================================================

class TestScrapeCourse:
    def test_scrape_course_calls_fetchers(self):
        ms = _make_session()
        # Mock get_course_page to return a course with activities
        from core.elearning.models import Activity, CourseInfo, CourseSection
        course = CourseInfo(
            id="100", name="Test Course", url="/course/view.php?id=100",
            sections=[
                CourseSection(title="S1", activities=[
                    Activity(id="10", name="Q1", activity_type="quiz", url="/mod/quiz/view.php?id=10"),
                    Activity(id="20", name="A1", activity_type="assign", url="/mod/assign/view.php?id=20"),
                    Activity(id="30", name="P1", activity_type="page", url="/mod/page/view.php?id=30"),
                    Activity(id="40", name="F1", activity_type="folder", url="/mod/folder/view.php?id=40"),
                ]),
            ],
        )
        from core.elearning.models import QuizInfo, AssignmentInfo, PageContent, ResourceInfo
        ms.get_course_page = MagicMock(return_value=course)
        ms.get_quiz_detail = MagicMock(return_value=QuizInfo(id="10", name="Q1", url="/q"))
        ms.get_assignment_detail = MagicMock(return_value=AssignmentInfo(id="20", name="A1", url="/a"))
        ms.get_resources = MagicMock(return_value=[ResourceInfo(id="99", name="R1", url="/r")])
        ms.get_page_content = MagicMock(return_value=PageContent(id="30", name="P1"))
        ms.get_folder_contents = MagicMock(return_value=[ResourceInfo(id="41", name="F1-file", url="/f")])

        result = ms.scrape_course("100")
        assert result.course.name == "Test Course"
        assert len(result.quizzes) == 1
        assert len(result.assignments) == 1
        assert len(result.pages) == 1
        # resources = from get_resources + from get_folder_contents
        assert len(result.resources) == 2

    def test_scrape_course_handles_failures(self):
        ms = _make_session()
        from core.elearning.models import Activity, CourseInfo, CourseSection, QuizInfo
        course = CourseInfo(
            id="100", name="C", url="/c",
            sections=[
                CourseSection(title="S1", activities=[
                    Activity(id="10", name="Q1", activity_type="quiz", url="/q"),
                ]),
            ],
        )
        ms.get_course_page = MagicMock(return_value=course)
        ms.get_quiz_detail = MagicMock(side_effect=requests.ConnectionError("fail"))
        ms.get_resources = MagicMock(side_effect=requests.ConnectionError("fail"))

        result = ms.scrape_course("100")
        assert result.quizzes == []
        assert result.resources == []

    def test_scrape_course_page_fail_returns_early(self):
        ms = _make_session()
        ms.get_course_page = MagicMock(side_effect=Exception("boom"))
        result = ms.scrape_course("100")
        assert result.course is None
        assert result.quizzes == []
