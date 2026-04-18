#!/usr/bin/env python3
"""CLI for Moodle elearning content scraping."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import dotenv_values

from core.elearning.models import MoodleConfig
from core.elearning.scraper import MoodleSession
from core.elearning.content_extractor import (
    extract_course_content,
    format_for_llm,
    save_content,
)
from core.elearning.downloader import ensure_cache_dir, download_and_extract, download_file


DEFAULT_ENV_FILE = os.path.expanduser("~/ubl/gostudentubl/.env")


def _load_config(env_file: str) -> MoodleConfig:
    """Load MoodleConfig from a .env file using python-dotenv."""
    path = os.path.expanduser(env_file)
    if not os.path.isfile(path):
        print(f"Error: env file not found: {path}", file=sys.stderr)
        sys.exit(1)

    values = dotenv_values(path)
    username = values.get("USERNAME", "")
    password = values.get("PASSWORD", "")

    if not username or not password:
        print("Error: USERNAME and PASSWORD must be set in env file", file=sys.stderr)
        sys.exit(1)

    return MoodleConfig(username=username, password=password)


def cmd_login(args):
    """Test login credentials against Moodle."""
    config = _load_config(args.env_file)
    session = MoodleSession(config)

    try:
        session.login()
        print("✓ Login successful")
    except Exception as exc:
        print(f"✗ Login failed: {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_courses(args):
    """List enrolled courses."""
    config = _load_config(args.env_file)
    session = MoodleSession(config)

    try:
        session.login()
    except Exception as exc:
        print(f"✗ Login failed: {exc}", file=sys.stderr)
        sys.exit(1)

    try:
        courses = session.get_enrolled_courses()
    except Exception as exc:
        print(f"Error fetching courses: {exc}", file=sys.stderr)
        sys.exit(1)

    if not courses:
        print("No courses found.")
        return

    print(f"Enrolled courses ({len(courses)}):\n")
    for c in courses:
        print(f"  [{c.id}] {c.name}")
        print(f"        {c.url}")


def cmd_scrape(args):
    """Scrape course content and output as markdown."""
    config = _load_config(args.env_file)
    session = MoodleSession(config)

    try:
        session.login()
    except Exception as exc:
        print(f"✗ Login failed: {exc}", file=sys.stderr)
        sys.exit(1)

    # Filter mode: if any flag is set, scrape only those sections
    filter_active = args.quizzes or args.assignments or args.resources

    if filter_active:
        from core.elearning.models import ScrapedCourse

        course = session.get_course_page(args.course_id)

        scraped = ScrapedCourse(course=course)
        file_texts: dict[str, str] = {}

        if args.quizzes:
            quizzes = session.get_quiz_list(args.course_id)
            for q in quizzes:
                detail = session.get_quiz_detail(q.id)
                if detail and detail.description:
                    q.description = detail.description
            scraped.quizzes = quizzes

        if args.assignments:
            assignments = session.get_assignment_list(args.course_id)
            for a in assignments:
                detail = session.get_assignment_detail(a.id)
                if detail and detail.description:
                    a.description = detail.description
            scraped.assignments = assignments

        if args.resources:
            resources = session.get_resources(args.course_id)
            cache_dir = ensure_cache_dir(config, args.course_id)
            scraped.resources = resources
            file_texts = download_and_extract(session, resources, cache_dir)

        markdown = format_for_llm(scraped, file_texts)
        output_obj = type(
            "ContentOutput", (), {
                "course_id": args.course_id,
                "course_name": course.name if course else args.course_id,
                "markdown": markdown,
                "file_contents": file_texts,
            }
        )()
    else:
        output_obj = extract_course_content(session, args.course_id)

    if args.output:
        from core.elearning.content_extractor import save_content as _save
        from core.elearning.models import ContentOutput

        co = ContentOutput(
            course_id=output_obj.course_id,
            course_name=output_obj.course_name,
            markdown=output_obj.markdown,
            file_contents=output_obj.file_contents,
        )
        path = _save(co, args.output)
        print(f"✓ Saved to {path}")
    else:
        print(output_obj.markdown)


def cmd_download(args):
    """Download all files from a course."""
    config = _load_config(args.env_file)
    session = MoodleSession(config)

    try:
        session.login()
    except Exception as exc:
        print(f"✗ Login failed: {exc}", file=sys.stderr)
        sys.exit(1)

    resources = session.get_resources(args.course_id)
    if not resources:
        print("No downloadable resources found.")
        return

    os.makedirs(args.output, exist_ok=True)
    dest_dir = Path(args.output)
    downloaded = 0
    failed = 0

    for res in resources:
        try:
            local_path = download_file(
                session, res.url, dest_dir
            )
            if local_path:
                print(f"  ✓ {res.name}")
                downloaded += 1
            else:
                print(f"  ✗ {res.name} (no file)", file=sys.stderr)
                failed += 1
        except Exception as exc:
            print(f"  ✗ {res.name}: {exc}", file=sys.stderr)
            failed += 1

    print(f"\nDone: {downloaded} downloaded, {failed} failed")


def main():
    parser = argparse.ArgumentParser(
        description="Moodle elearning content scraper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # login
    p_login = subparsers.add_parser("login", help="Test login credentials")
    p_login.add_argument(
        "--env-file", default=DEFAULT_ENV_FILE, help="Path to .env file"
    )

    # courses
    p_courses = subparsers.add_parser("courses", help="List enrolled courses")
    p_courses.add_argument(
        "--env-file", default=DEFAULT_ENV_FILE, help="Path to .env file"
    )

    # scrape
    p_scrape = subparsers.add_parser("scrape", help="Scrape course content")
    p_scrape.add_argument("--course-id", required=True, help="Moodle course ID")
    p_scrape.add_argument("--quizzes", action="store_true", help="Only scrape quizzes")
    p_scrape.add_argument(
        "--assignments", action="store_true", help="Only scrape assignments"
    )
    p_scrape.add_argument(
        "--resources", action="store_true", help="Only scrape resources"
    )
    p_scrape.add_argument("--output", help="Output directory (default: stdout)")
    p_scrape.add_argument(
        "--env-file", default=DEFAULT_ENV_FILE, help="Path to .env file"
    )

    # download
    p_download = subparsers.add_parser("download", help="Download course files")
    p_download.add_argument("--course-id", required=True, help="Moodle course ID")
    p_download.add_argument("--output", required=True, help="Destination directory")
    p_download.add_argument(
        "--env-file", default=DEFAULT_ENV_FILE, help="Path to .env file"
    )

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    commands = {
        "login": cmd_login,
        "courses": cmd_courses,
        "scrape": cmd_scrape,
        "download": cmd_download,
    }

    try:
        commands[args.command](args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
