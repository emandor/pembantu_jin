"""Tests for core.elearning.models dataclasses."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.elearning.models import (
    Activity,
    AssignmentInfo,
    ContentOutput,
    CourseInfo,
    CourseSection,
    MoodleConfig,
    PageContent,
    QuizInfo,
    ResourceInfo,
    ScrapedCourse,
)


# ---------------------------------------------------------------------------
# MoodleConfig
# ---------------------------------------------------------------------------

class TestMoodleConfig:
    def test_defaults(self):
        cfg = MoodleConfig()
        assert cfg.base_url == "https://elearning.budiluhur.ac.id"
        assert cfg.username == ""
        assert cfg.password == ""
        assert cfg.timeout == 15
        assert cfg.rate_per_sec == 1.0
        assert cfg.rate_burst == 2
        assert cfg.max_file_size_mb == 50
        assert cfg.cache_dir == "~/.cache/skills/elearning"

    def test_custom_values(self):
        cfg = MoodleConfig(
            base_url="https://example.com",
            username="user",
            password="pass",
            timeout=30,
            rate_per_sec=2.0,
            rate_burst=5,
            max_file_size_mb=100,
            cache_dir="/custom/path",
        )
        assert cfg.base_url == "https://example.com"
        assert cfg.username == "user"
        assert cfg.password == "pass"
        assert cfg.timeout == 30
        assert cfg.rate_per_sec == 2.0
        assert cfg.rate_burst == 5
        assert cfg.max_file_size_mb == 100
        assert cfg.cache_dir == "/custom/path"

    def test_empty_strings(self):
        cfg = MoodleConfig(base_url="", username="", password="")
        assert cfg.base_url == ""
        assert cfg.username == ""


# ---------------------------------------------------------------------------
# Activity
# ---------------------------------------------------------------------------

class TestActivity:
    def test_required_fields(self):
        a = Activity(id="1", name="Quiz 1", activity_type="quiz", url="/mod/quiz/view.php?id=1")
        assert a.id == "1"
        assert a.name == "Quiz 1"
        assert a.activity_type == "quiz"
        assert a.url == "/mod/quiz/view.php?id=1"

    def test_default_description(self):
        a = Activity(id="1", name="Q", activity_type="quiz", url="/q")
        assert a.description == ""

    def test_custom_description(self):
        a = Activity(id="1", name="Q", activity_type="quiz", url="/q", description="desc")
        assert a.description == "desc"

    def test_empty_strings(self):
        a = Activity(id="", name="", activity_type="", url="")
        assert a.id == ""
        assert a.name == ""


# ---------------------------------------------------------------------------
# CourseSection
# ---------------------------------------------------------------------------

class TestCourseSection:
    def test_defaults(self):
        s = CourseSection(title="Week 1")
        assert s.title == "Week 1"
        assert s.summary == ""
        assert s.activities == []

    def test_with_activities(self):
        act = Activity(id="1", name="A", activity_type="quiz", url="/q")
        s = CourseSection(title="T", activities=[act])
        assert len(s.activities) == 1
        assert s.activities[0].name == "A"

    def test_empty_list_not_shared(self):
        s1 = CourseSection(title="A")
        s2 = CourseSection(title="B")
        s1.activities.append(Activity(id="1", name="X", activity_type="quiz", url="/q"))
        assert len(s2.activities) == 0


# ---------------------------------------------------------------------------
# CourseInfo
# ---------------------------------------------------------------------------

class TestCourseInfo:
    def test_required_and_defaults(self):
        c = CourseInfo(id="100", name="CS101", url="/course/view.php?id=100")
        assert c.id == "100"
        assert c.name == "CS101"
        assert c.sections == []

    def test_with_sections(self):
        s = CourseSection(title="Week 1")
        c = CourseInfo(id="1", name="C", url="/c", sections=[s])
        assert len(c.sections) == 1


# ---------------------------------------------------------------------------
# QuizInfo
# ---------------------------------------------------------------------------

class TestQuizInfo:
    def test_required_and_defaults(self):
        q = QuizInfo(id="10", name="Midterm", url="/mod/quiz/view.php?id=10")
        assert q.id == "10"
        assert q.name == "Midterm"
        assert q.description == ""
        assert q.close_date == ""
        assert q.attempts_allowed == ""
        assert q.grade == ""

    def test_all_fields(self):
        q = QuizInfo(
            id="10", name="Q", url="/q",
            description="Desc", close_date="2024-12-31",
            attempts_allowed="3", grade="85",
        )
        assert q.description == "Desc"
        assert q.close_date == "2024-12-31"
        assert q.attempts_allowed == "3"
        assert q.grade == "85"


# ---------------------------------------------------------------------------
# AssignmentInfo
# ---------------------------------------------------------------------------

class TestAssignmentInfo:
    def test_required_and_defaults(self):
        a = AssignmentInfo(id="20", name="HW1", url="/mod/assign/view.php?id=20")
        assert a.attached_files == []
        assert a.due_date == ""
        assert a.submission_status == ""
        assert a.grade == ""

    def test_with_files(self):
        a = AssignmentInfo(id="20", name="HW1", url="/a", attached_files=["f1.pdf", "f2.docx"])
        assert len(a.attached_files) == 2

    def test_empty_list_not_shared(self):
        a1 = AssignmentInfo(id="1", name="A", url="/a")
        a2 = AssignmentInfo(id="2", name="B", url="/b")
        a1.attached_files.append("file.pdf")
        assert len(a2.attached_files) == 0


# ---------------------------------------------------------------------------
# ResourceInfo
# ---------------------------------------------------------------------------

class TestResourceInfo:
    def test_required_and_defaults(self):
        r = ResourceInfo(id="30", name="Slides", url="/mod/resource/view.php?id=30")
        assert r.file_type == ""
        assert r.file_size == ""

    def test_custom(self):
        r = ResourceInfo(id="30", name="S", url="/r", file_type="pdf", file_size="2 MB")
        assert r.file_type == "pdf"
        assert r.file_size == "2 MB"


# ---------------------------------------------------------------------------
# PageContent
# ---------------------------------------------------------------------------

class TestPageContent:
    def test_defaults(self):
        p = PageContent(id="40", name="Info")
        assert p.html_content == ""
        assert p.text_content == ""

    def test_custom(self):
        p = PageContent(id="40", name="Info", html_content="<p>Hi</p>", text_content="Hi")
        assert p.html_content == "<p>Hi</p>"
        assert p.text_content == "Hi"


# ---------------------------------------------------------------------------
# ScrapedCourse
# ---------------------------------------------------------------------------

class TestScrapedCourse:
    def test_defaults(self):
        sc = ScrapedCourse()
        assert sc.course is None
        assert sc.quizzes == []
        assert sc.assignments == []
        assert sc.resources == []
        assert sc.pages == []
        assert sc.downloaded_files == {}

    def test_list_isolation(self):
        sc1 = ScrapedCourse()
        sc2 = ScrapedCourse()
        sc1.quizzes.append(QuizInfo(id="1", name="Q", url="/q"))
        assert len(sc2.quizzes) == 0

    def test_dict_isolation(self):
        sc1 = ScrapedCourse()
        sc2 = ScrapedCourse()
        sc1.downloaded_files["url"] = "path"
        assert len(sc2.downloaded_files) == 0


# ---------------------------------------------------------------------------
# ContentOutput
# ---------------------------------------------------------------------------

class TestContentOutput:
    def test_required_and_defaults(self):
        co = ContentOutput(course_id="100", course_name="CS101")
        assert co.course_id == "100"
        assert co.course_name == "CS101"
        assert co.markdown == ""
        assert co.file_contents == {}

    def test_dict_isolation(self):
        c1 = ContentOutput(course_id="1", course_name="A")
        c2 = ContentOutput(course_id="2", course_name="B")
        c1.file_contents["f"] = "text"
        assert len(c2.file_contents) == 0
