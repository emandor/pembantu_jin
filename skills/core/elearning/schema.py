"""Constants, URL templates, and CSS selectors for Moodle scraping."""

BASE_URL = "https://elearning.budiluhur.ac.id"

# URL templates — use .format(base=BASE_URL, id=xxx)
URLS = {
    "login": "{base}/login/index.php",
    "logout": "{base}/login/logout.php",
    "courses": "{base}/grade/report/overview/index.php",
    "course_view": "{base}/course/view.php?id={id}",
    "quiz_index": "{base}/mod/quiz/index.php?id={id}",
    "quiz_view": "{base}/mod/quiz/view.php?id={id}",
    "assign_index": "{base}/mod/assign/index.php?id={id}",
    "assign_view": "{base}/mod/assign/view.php?id={id}",
    "resources": "{base}/course/resources.php?id={id}",
    "resource_view": "{base}/mod/resource/view.php?id={id}",
    "page_view": "{base}/mod/page/view.php?id={id}",
    "folder_view": "{base}/mod/folder/view.php?id={id}",
}

# CSS selectors for parsing different Moodle pages
SELECTORS = {
    # Login page
    "login_token": 'input[name="logintoken"]',
    "logout_form": 'form[action*="logout.php"]',
    "login_check": "#username",

    # Course main page (/course/view.php)
    "course_title": "h1.h2",
    "course_sections": "li.section.main",
    "section_title": ".sectionname",
    "section_summary": ".summary",
    "activity_link": ".activityinstance a",
    "activity_name": ".instancename",
    "activity_icon": ".activityicon",

    # Quiz/Assignment/Resource listings (.generaltable)
    "table_rows": ".generaltable tbody tr",
    "cell": "td",

    # Quiz detail page
    "quiz_info": ".quizinfo",
    "quiz_description": "#intro .no-overflow",
    "quiz_attempts_table": ".quizattemptsummary",
    "quiz_attempt_button": 'button[type="submit"], input[type="submit"]',

    # Assignment detail page
    "assign_description": "#intro .no-overflow",
    "assign_summary_table": ".submissionsummarytable tr",
    "assign_files": ".fileuploadsubmission a",

    # Resource / Page / Folder
    "page_content": "#region-main .generalbox",
    "resource_link": ".resourceworkaround a",
    "folder_files": ".fp-filename-icon a",
}

# Activity type detection from URL patterns
ACTIVITY_TYPES = {
    "/mod/quiz/": "quiz",
    "/mod/assign/": "assign",
    "/mod/resource/": "resource",
    "/mod/page/": "page",
    "/mod/folder/": "folder",
    "/mod/url/": "url",
    "/mod/forum/": "forum",
    "/mod/label/": "label",
    "/mod/book/": "book",
}

# Supported file types for text extraction
FILE_EXTRACTORS = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".pptx": "pptx",
    ".doc": "docx",
    ".ppt": "pptx",
    ".txt": "text",
    ".md": "text",
    ".csv": "text",
}

# Default request headers
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
}

# Rate limiting defaults
DEFAULT_RATE_DELAY = 1.0  # seconds between requests
DEFAULT_TIMEOUT = 15  # seconds
MAX_RETRIES = 3
RETRY_BACKOFF = 0.5  # seconds base backoff
