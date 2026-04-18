"""Tests for core.elearning.parser — HTML parsing functions."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.elearning.parser import (
    _clean_text,
    _detect_activity_type,
    _extract_id,
    parse_assignment_detail,
    parse_assignment_list,
    parse_course_page,
    parse_folder_contents,
    parse_is_logged_in,
    parse_login_token,
    parse_page_content,
    parse_quiz_detail,
    parse_quiz_list,
    parse_resources_page,
)

# ===========================================================================
# HTML Fixtures
# ===========================================================================

LOGIN_PAGE_HTML = """
<html><body>
<form action="/login/index.php" method="post">
  <input type="hidden" name="logintoken" value="abc123">
  <label for="username">Username</label>
  <input id="username" name="username" type="text">
  <label for="password">Password</label>
  <input id="password" name="password" type="password">
  <button type="submit">Log in</button>
</form>
</body></html>
"""

LOGIN_PAGE_NO_TOKEN_HTML = """
<html><body>
<form action="/login/index.php" method="post">
  <input id="username" name="username" type="text">
</form>
</body></html>
"""

LOGGED_IN_HTML = """
<html><body>
<div class="usermenu">
  <form action="https://elearning.budiluhur.ac.id/login/logout.php" method="post">
    <input type="hidden" name="sesskey" value="xyz">
    <button type="submit">Log out</button>
  </form>
</div>
</body></html>
"""

NOT_LOGGED_IN_HTML = """
<html><body>
<form action="/login/index.php" method="post">
  <input id="username" name="username" type="text">
</form>
</body></html>
"""

AMBIGUOUS_HTML = """
<html><body><div>Some content with no markers</div></body></html>
"""

COURSE_PAGE_HTML = """
<html><body>
<h1 class="h2">Pemrograman Web Lanjut</h1>
<ul>
  <li class="section main" id="section-0">
    <div class="sectionname"><span>Pertemuan 1</span></div>
    <div class="summary"><p>Introduction to Web Dev</p></div>
    <div class="activityinstance">
      <a href="https://elearning.budiluhur.ac.id/mod/quiz/view.php?id=101">
        <span class="instancename">Quiz Pertemuan 1</span>
      </a>
    </div>
    <div class="activityinstance">
      <a href="https://elearning.budiluhur.ac.id/mod/assign/view.php?id=201">
        <span class="instancename">Tugas Pertemuan 1</span>
      </a>
    </div>
    <div class="activityinstance">
      <a href="https://elearning.budiluhur.ac.id/mod/resource/view.php?id=301">
        <span class="instancename">Materi Pertemuan 1</span>
      </a>
    </div>
  </li>
  <li class="section main" id="section-1">
    <div class="sectionname"><span>Pertemuan 2</span></div>
    <div class="summary"></div>
    <div class="activityinstance">
      <a href="https://elearning.budiluhur.ac.id/mod/page/view.php?id=401">
        <span class="instancename">Info Pertemuan 2</span>
      </a>
    </div>
  </li>
</ul>
</body></html>
"""

COURSE_PAGE_EMPTY_HTML = """
<html><body><div>No sections here</div></body></html>
"""

QUIZ_LIST_HTML = """
<html><body>
<table class="generaltable">
  <thead><tr><th>Topic</th><th>Name</th><th>Quiz close</th><th>Grade</th></tr></thead>
  <tbody>
    <tr>
      <td class="cell c0">1</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/quiz/view.php?id=101">Quiz Pertemuan 1</a></td>
      <td class="cell c2">25 December 2024, 11:59 PM</td>
      <td class="cell c3">85.00</td>
    </tr>
    <tr>
      <td class="cell c0">2</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/quiz/view.php?id=102">Quiz Pertemuan 2</a></td>
      <td class="cell c2">30 December 2024, 11:59 PM</td>
      <td class="cell c3">-</td>
    </tr>
  </tbody>
</table>
</body></html>
"""

QUIZ_LIST_EMPTY_HTML = """
<html><body>
<table class="generaltable"><thead><tr><th>Name</th></tr></thead><tbody></tbody></table>
</body></html>
"""

QUIZ_DETAIL_HTML = """
<html><body>
<h1 class="h2">Quiz Pertemuan 1</h1>
<div id="intro"><div class="no-overflow">
  <p>This quiz covers HTML and CSS fundamentals.</p>
</div></div>
<div class="quizinfo">
  <table>
    <tr><th>Attempts allowed</th><td>3</td></tr>
    <tr><th>Close the quiz</th><td>25 December 2024, 11:59 PM</td></tr>
  </table>
</div>
<table class="quizattemptsummary">
  <tr><th>Grade</th><td>85.00 out of 100.00</td></tr>
</table>
</body></html>
"""

QUIZ_DETAIL_MINIMAL_HTML = """
<html><body>
<h1 class="h2">Minimal Quiz</h1>
</body></html>
"""

QUIZ_DETAIL_PLIST_HTML = """
<html><body>
<h1 class="h2">Quiz P-Style</h1>
<div class="quizinfo">
  <p>Attempts allowed: 5</p>
  <p>Close: 31 January 2025, 11:59 PM</p>
</div>
</body></html>
"""

ASSIGNMENT_LIST_HTML = """
<html><body>
<table class="generaltable">
  <thead><tr><th>Topic</th><th>Assignment name</th><th>Due date</th><th>Submission</th><th>Grade</th></tr></thead>
  <tbody>
    <tr>
      <td class="cell c0">1</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/assign/view.php?id=201">Tugas Pertemuan 1</a></td>
      <td class="cell c2">20 December 2024</td>
      <td class="cell c3">Submitted</td>
      <td class="cell c4">90.00</td>
    </tr>
    <tr>
      <td class="cell c0">2</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/assign/view.php?id=202">Tugas Pertemuan 2</a></td>
      <td class="cell c2">27 December 2024</td>
      <td class="cell c3">Not submitted</td>
      <td class="cell c4">-</td>
    </tr>
  </tbody>
</table>
</body></html>
"""

ASSIGNMENT_LIST_EMPTY_HTML = """
<html><body>
<table class="generaltable"><tbody></tbody></table>
</body></html>
"""

ASSIGNMENT_DETAIL_HTML = """
<html><body>
<h1 class="h2">Tugas Pertemuan 1</h1>
<div id="intro"><div class="no-overflow">
  <p>Create a responsive webpage using Bootstrap.</p>
</div></div>
<table class="submissionsummarytable">
  <tr><th>Submission status</th><td>Submitted for grading</td></tr>
  <tr><th>Due date</th><td>20 December 2024, 11:59 PM</td></tr>
  <tr><th>Grade</th><td>90.00 / 100.00</td></tr>
  <tr><th>File submissions</th><td><a href="/file1.pdf">tugas1.pdf</a> <a href="/file2.zip">tugas1.zip</a></td></tr>
</table>
<div class="fileuploadsubmission">
  <a href="/extra.docx">extra_notes.docx</a>
</div>
</body></html>
"""

ASSIGNMENT_DETAIL_MINIMAL_HTML = """
<html><body>
<h1 class="h2">Tugas Minimal</h1>
</body></html>
"""

RESOURCES_PAGE_HTML = """
<html><body>
<table class="generaltable">
  <thead><tr><th>Topic</th><th>Name</th><th>Type</th><th>Size</th></tr></thead>
  <tbody>
    <tr>
      <td class="cell c0">1</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/resource/view.php?id=301">Slide Pertemuan 1</a></td>
      <td class="cell c2">PDF</td>
      <td class="cell c3">2.5 MB</td>
    </tr>
    <tr>
      <td class="cell c0">2</td>
      <td class="cell c1"><a href="https://elearning.budiluhur.ac.id/mod/resource/view.php?id=302">Modul Pertemuan 2</a></td>
      <td class="cell c2">DOCX</td>
      <td class="cell c3">1.2 MB</td>
    </tr>
  </tbody>
</table>
</body></html>
"""

RESOURCES_EMPTY_HTML = """
<html><body>
<table class="generaltable"><tbody></tbody></table>
</body></html>
"""

PAGE_CONTENT_HTML = """
<html><body>
<h1 class="h2">Informasi Perkuliahan</h1>
<div id="region-main">
  <div class="generalbox">
    <p>Selamat datang di mata kuliah Pemrograman Web.</p>
    <ul><li>Jadwal: Senin, 10:00-12:00</li></ul>
  </div>
</div>
</body></html>
"""

PAGE_CONTENT_EMPTY_HTML = """
<html><body><div>Nothing here</div></body></html>
"""

FOLDER_CONTENTS_HTML = """
<html><body>
<div class="filemanager">
  <div class="fp-filename-icon">
    <a href="https://elearning.budiluhur.ac.id/pluginfile.php/12345/mod_folder/content/0/lecture1.pdf?id=501">
      <span class="fp-filename">lecture1.pdf</span>
    </a>
  </div>
  <div class="fp-filename-icon">
    <a href="https://elearning.budiluhur.ac.id/pluginfile.php/12345/mod_folder/content/0/lecture2.pptx?id=502">
      <span class="fp-filename">lecture2.pptx</span>
    </a>
  </div>
</div>
</body></html>
"""

FOLDER_EMPTY_HTML = """
<html><body><div class="filemanager"></div></body></html>
"""


# ===========================================================================
# Helper tests
# ===========================================================================

class TestCleanText:
    def test_strips_whitespace(self):
        assert _clean_text("  hello  ") == "hello"

    def test_replaces_nbsp(self):
        assert _clean_text("hello\u00a0world") == "hello world"

    def test_none_returns_empty(self):
        assert _clean_text(None) == ""

    def test_empty_returns_empty(self):
        assert _clean_text("") == ""


class TestExtractId:
    def test_standard_url(self):
        assert _extract_id("/mod/quiz/view.php?id=101") == "101"

    def test_url_with_extra_params(self):
        assert _extract_id("/course/view.php?id=55&section=3") == "55"

    def test_empty_url(self):
        assert _extract_id("") == ""

    def test_no_id(self):
        assert _extract_id("/some/path") == ""


class TestDetectActivityType:
    def test_quiz(self):
        assert _detect_activity_type("/mod/quiz/view.php?id=1") == "quiz"

    def test_assign(self):
        assert _detect_activity_type("/mod/assign/view.php?id=2") == "assign"

    def test_resource(self):
        assert _detect_activity_type("/mod/resource/view.php?id=3") == "resource"

    def test_page(self):
        assert _detect_activity_type("/mod/page/view.php?id=4") == "page"

    def test_folder(self):
        assert _detect_activity_type("/mod/folder/view.php?id=5") == "folder"

    def test_url_type(self):
        assert _detect_activity_type("/mod/url/view.php?id=6") == "url"

    def test_unknown(self):
        assert _detect_activity_type("/some/other/path") == ""

    def test_empty(self):
        assert _detect_activity_type("") == ""


# ===========================================================================
# Login helpers
# ===========================================================================

class TestParseLoginToken:
    def test_extracts_token(self):
        assert parse_login_token(LOGIN_PAGE_HTML) == "abc123"

    def test_missing_token_returns_empty(self):
        assert parse_login_token(LOGIN_PAGE_NO_TOKEN_HTML) == ""

    def test_empty_html(self):
        assert parse_login_token("<html></html>") == ""


class TestParseIsLoggedIn:
    def test_logged_in(self):
        assert parse_is_logged_in(LOGGED_IN_HTML) is True

    def test_not_logged_in(self):
        assert parse_is_logged_in(NOT_LOGGED_IN_HTML) is False

    def test_ambiguous_assumes_logged_in(self):
        assert parse_is_logged_in(AMBIGUOUS_HTML) is True


# ===========================================================================
# Course page
# ===========================================================================

class TestParsCoursePage:
    def test_parses_title(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        assert info.name == "Pemrograman Web Lanjut"
        assert info.id == "100"
        assert info.url == "/course/view.php?id=100"

    def test_parses_sections(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        assert len(info.sections) == 2
        assert info.sections[0].title == "Pertemuan 1"
        assert info.sections[1].title == "Pertemuan 2"

    def test_section_summary(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        assert "Introduction to Web Dev" in info.sections[0].summary

    def test_parses_activities(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        sec0 = info.sections[0]
        assert len(sec0.activities) == 3
        types = [a.activity_type for a in sec0.activities]
        assert "quiz" in types
        assert "assign" in types
        assert "resource" in types

    def test_activity_ids(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        quiz = [a for a in info.sections[0].activities if a.activity_type == "quiz"][0]
        assert quiz.id == "101"
        assert quiz.name == "Quiz Pertemuan 1"

    def test_second_section_activities(self):
        info = parse_course_page(COURSE_PAGE_HTML, "100")
        sec1 = info.sections[1]
        assert len(sec1.activities) == 1
        assert sec1.activities[0].activity_type == "page"

    def test_empty_page(self):
        info = parse_course_page(COURSE_PAGE_EMPTY_HTML, "999")
        assert info.name == ""
        assert info.sections == []


# ===========================================================================
# Quiz list & detail
# ===========================================================================

class TestParseQuizList:
    def test_parses_rows(self):
        quizzes = parse_quiz_list(QUIZ_LIST_HTML, "100")
        assert len(quizzes) == 2

    def test_first_quiz(self):
        quizzes = parse_quiz_list(QUIZ_LIST_HTML, "100")
        q = quizzes[0]
        assert q.id == "101"
        assert q.name == "Quiz Pertemuan 1"
        assert "25 December 2024" in q.close_date
        assert q.grade == "85.00"

    def test_second_quiz(self):
        quizzes = parse_quiz_list(QUIZ_LIST_HTML, "100")
        q = quizzes[1]
        assert q.id == "102"
        assert q.name == "Quiz Pertemuan 2"
        assert q.grade == "-"

    def test_empty_table(self):
        quizzes = parse_quiz_list(QUIZ_LIST_EMPTY_HTML, "100")
        assert quizzes == []


class TestParseQuizDetail:
    def test_full_detail(self):
        q = parse_quiz_detail(QUIZ_DETAIL_HTML, "101")
        assert q.id == "101"
        assert q.name == "Quiz Pertemuan 1"
        assert "HTML and CSS" in q.description
        assert q.attempts_allowed == "3"
        assert "25 December 2024" in q.close_date
        assert "85.00" in q.grade

    def test_minimal_detail(self):
        q = parse_quiz_detail(QUIZ_DETAIL_MINIMAL_HTML, "999")
        assert q.name == "Minimal Quiz"
        assert q.description == ""
        assert q.close_date == ""
        assert q.attempts_allowed == ""
        assert q.grade == ""

    def test_p_style_info(self):
        q = parse_quiz_detail(QUIZ_DETAIL_PLIST_HTML, "200")
        assert q.attempts_allowed == "5"
        assert "31 January 2025" in q.close_date


# ===========================================================================
# Assignment list & detail
# ===========================================================================

class TestParseAssignmentList:
    def test_parses_rows(self):
        assignments = parse_assignment_list(ASSIGNMENT_LIST_HTML, "100")
        assert len(assignments) == 2

    def test_first_assignment(self):
        a = parse_assignment_list(ASSIGNMENT_LIST_HTML, "100")[0]
        assert a.id == "201"
        assert a.name == "Tugas Pertemuan 1"
        assert "20 December 2024" in a.due_date
        assert a.submission_status == "Submitted"
        assert a.grade == "90.00"

    def test_second_assignment(self):
        a = parse_assignment_list(ASSIGNMENT_LIST_HTML, "100")[1]
        assert a.id == "202"
        assert a.submission_status == "Not submitted"
        assert a.grade == "-"

    def test_empty_table(self):
        assert parse_assignment_list(ASSIGNMENT_LIST_EMPTY_HTML, "100") == []


class TestParseAssignmentDetail:
    def test_full_detail(self):
        a = parse_assignment_detail(ASSIGNMENT_DETAIL_HTML, "201")
        assert a.id == "201"
        assert a.name == "Tugas Pertemuan 1"
        assert "responsive webpage" in a.description
        assert "20 December 2024" in a.due_date
        assert "Submitted for grading" in a.submission_status
        assert "90.00" in a.grade

    def test_attached_files(self):
        a = parse_assignment_detail(ASSIGNMENT_DETAIL_HTML, "201")
        assert "tugas1.pdf" in a.attached_files
        assert "tugas1.zip" in a.attached_files
        assert "extra_notes.docx" in a.attached_files

    def test_minimal_detail(self):
        a = parse_assignment_detail(ASSIGNMENT_DETAIL_MINIMAL_HTML, "999")
        assert a.name == "Tugas Minimal"
        assert a.description == ""
        assert a.due_date == ""
        assert a.attached_files == []


# ===========================================================================
# Resources / Page / Folder
# ===========================================================================

class TestParseResourcesPage:
    def test_parses_rows(self):
        resources = parse_resources_page(RESOURCES_PAGE_HTML)
        assert len(resources) == 2

    def test_first_resource(self):
        r = parse_resources_page(RESOURCES_PAGE_HTML)[0]
        assert r.id == "301"
        assert r.name == "Slide Pertemuan 1"
        assert r.file_type == "PDF"
        assert r.file_size == "2.5 MB"

    def test_empty_table(self):
        assert parse_resources_page(RESOURCES_EMPTY_HTML) == []


class TestParsePageContent:
    def test_parses_content(self):
        p = parse_page_content(PAGE_CONTENT_HTML, "401")
        assert p.id == "401"
        assert p.name == "Informasi Perkuliahan"
        assert "Selamat datang" in p.text_content
        assert "<p>" in p.html_content

    def test_empty_page(self):
        p = parse_page_content(PAGE_CONTENT_EMPTY_HTML, "999")
        assert p.name == ""
        assert p.html_content == ""
        assert p.text_content == ""


class TestParseFolderContents:
    def test_parses_files(self):
        files = parse_folder_contents(FOLDER_CONTENTS_HTML)
        assert len(files) == 2
        names = [f.name for f in files]
        assert "lecture1.pdf" in names
        assert "lecture2.pptx" in names

    def test_file_urls(self):
        files = parse_folder_contents(FOLDER_CONTENTS_HTML)
        assert "pluginfile.php" in files[0].url

    def test_file_ids(self):
        files = parse_folder_contents(FOLDER_CONTENTS_HTML)
        assert files[0].id == "501"
        assert files[1].id == "502"

    def test_empty_folder(self):
        assert parse_folder_contents(FOLDER_EMPTY_HTML) == []
