"""Reads the resume file and the job description (link or pasted text)."""
import io
import json
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh) personal-job-research"}
MIN_CHARS = 400
# These sites do not allow automated reading, so we ask you to paste instead.
PASTE_ONLY = ("linkedin.com",)


class InputError(Exception):
    pass


def read_resume(name: str, data: bytes) -> str:
    name = name.lower()
    if name.endswith(".pdf"):
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    elif name.endswith(".docx"):
        import docx

        doc = docx.Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                lines.extend(cell.text for cell in row.cells)
        text = "\n".join(lines)
    else:
        text = data.decode("utf-8", errors="ignore")
    if len(text.strip()) < 100:
        raise InputError("Could not read text from the resume. Is it a scanned image?")
    return text


def must_paste(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in PASTE_ONLY)


def jobposting_from_html(html: str) -> str:
    """Many career sites embed the job as structured 'JobPosting' data."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                org = item.get("hiringOrganization") or {}
                company = org.get("name", "") if isinstance(org, dict) else str(org)
                body = BeautifulSoup(item.get("description", ""), "html.parser").get_text("\n")
                extra = ""
                for key in ("jobLocation", "baseSalary", "experienceRequirements"):
                    if item.get(key):
                        extra += f"\n{key}: {json.dumps(item[key])}"
                return f"{item.get('title', '')}\nCompany: {company}\n{body}{extra}"
    return ""


def text_from_html(html: str) -> str:
    import trafilatura

    return trafilatura.extract(html) or ""


def render_with_browser(url: str) -> str:
    """For pages that only appear after JavaScript runs."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url, timeout=45000)
            page.wait_for_timeout(4000)
            return page.content()
        finally:
            browser.close()


def read_job_link(url: str) -> str:
    if urlparse(url).scheme not in ("http", "https"):
        raise InputError("The link must start with http:// or https://")
    if must_paste(url):
        raise InputError("LinkedIn does not allow automated reading. Copy the job text and paste it.")
    getters = (
        lambda: requests.get(url, headers=HEADERS, timeout=30).text,
        lambda: render_with_browser(url),
    )
    for get in getters:
        try:
            html = get()
            text = jobposting_from_html(html)
            if len(text) < MIN_CHARS:
                text = text_from_html(html)
            if len(text) >= MIN_CHARS:
                return text
        except Exception:
            continue
    raise InputError("Could not read that page. Copy the job text and paste it.")
