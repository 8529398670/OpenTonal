#!/usr/bin/env python3
"""Download US patents and applications assigned to Tonal Systems.

Finds documents through Google Patents search, then follows references between
them to pick up granted relatives that the search groups away. Writes:

  patents/pdf/<number>.pdf     original document
  patents/text/<number>.txt    abstract, description and claims
  patents/manifest.csv         number, title, dates, source, SHA-256

Documents already in the manifest are skipped. Numbers that could not be fetched
are listed in patents/failed.txt and tried again on the next run. PDFs missing
from Google Patents come from the USPTO. If Google starts refusing requests, the
run stops asking it and takes everything else from the USPTO, using pdftotext
(poppler) for the text.
Standard library only.
"""
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "patents"
SEARCH = ("https://patents.google.com/xhr/query?url=assignee%3D%22Tonal%2BSystems%22"
          "%26country%3DUS%26num%3D100")
USPTO = "https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/{}"
PAGE = "https://patents.google.com/patent/{}/en"
NUMBER = re.compile(r"US(?:D)?\d+[A-Z]\d")
WORKERS = 3
google_blocked = False


def get_google(url):
    global google_blocked
    if google_blocked:
        return None
    try:
        return get(url)
    except urllib.error.HTTPError as e:
        if e.code not in (429, 503):
            raise
        google_blocked = True
        print("Google Patents is refusing requests; using the USPTO only", file=sys.stderr)
        return None


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except OSError as e:
            if attempt == 2 or getattr(e, "code", 0) in (404, 429, 503):
                raise
            time.sleep(5 * (attempt + 1))


def clean(fragment):
    fragment = re.sub(r"<(?:/p|/div|/li|/h\d|br)[^>]*>", "\n", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def section(page, name):
    m = re.search(rf'<section itemprop="{name}".*?</section>', page, re.S)
    return clean(m.group(0)) if m else ""


def field(page, pattern):
    m = re.search(pattern, page, re.S)
    return clean(m.group(1)) if m else ""


def relatives(page):
    found = set()
    for row in re.findall(r"<tr itemprop=.*?</tr>", page, re.S):
        if "Tonal Systems" in row:
            found |= {n for n in NUMBER.findall(row) if re.search(r"(B\d|S\d)$", n)}
    for row in re.findall(r'<tr itemprop="(?:parentApps|childApps|priorityApps|docdbFamily)".*?</tr>', page, re.S):
        found |= {n for n in NUMBER.findall(row) if re.search(r"B\d$", n)}
    return found


def save_pdf(info):
    number = info["number"]
    if not info["pdf_url"]:
        info["pdf_url"] = USPTO.format(re.sub(r"^US|[A-Z]\d$", "", number))
    path = ROOT / "pdf" / f"{number}.pdf"
    if not path.exists():
        data = get(info["pdf_url"])
        if not data.startswith(b"%PDF"):
            raise ValueError("response is not a PDF")
        path.write_bytes(data)
    info["pdf_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_uspto(number):
    info = dict.fromkeys(("number", "title", "priority", "published", "pdf_url", "pdf_sha256"), "")
    info["number"] = number
    save_pdf(info)
    pdf = ROOT / "pdf" / f"{number}.pdf"
    text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    (ROOT / "text" / f"{number}.txt").write_text(
        f"{number}\n{info['title']}\n{info['pdf_url']}\n\n{text}\n", encoding="utf-8")
    return number, info, set()


def fetch(number):
    try:
        page = get_google(PAGE.format(number))
        if page is None:
            return fetch_uspto(number)
        page = page.decode("utf-8", "replace")
        if "Tonal" not in field(page, r'itemprop="assignee(?:Original|Current)"[^>]*>(.*?)</dd>'):
            return number, None, set()
        info = {
            "number": number,
            "title": field(page, r"<title>[^<]*? - (.*?)(?: - Google Patents)?\s*</title>"),
            "priority": field(page, r'itemprop="priorityDate" datetime="([^"]+)'),
            "published": field(page, r'itemprop="publicationDate" datetime="([^"]+)'),
            "pdf_url": field(page, r'(https://patentimages[^"]*?\.pdf)'),
            "pdf_sha256": "",
        }
        text = "\n\n".join(filter(None, (section(page, s) for s in ("abstract", "description", "claims"))))
        (ROOT / "text" / f"{number}.txt").write_text(
            f"{number}\n{info['title']}\n{PAGE.format(number)}\n\n{text}\n", encoding="utf-8")
        save_pdf(info)
        return number, info, relatives(page)
    except Exception as e:
        print(f"FAILED {number}: {e}", file=sys.stderr)
        return number, None, None


def main():
    for d in ("pdf", "text"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    search = get_google(SEARCH)
    results = json.loads(search)["results"] if search else {"cluster": []}
    todo = {r["patent"]["publication_number"]
            for c in results["cluster"] for r in c.get("result", [])
            if "Tonal" in r["patent"].get("assignee", "")}
    todo |= {"US11745039B2", "US12179055B2"}
    manifest, failures = ROOT / "manifest.csv", ROOT / "failed.txt"
    rows = []
    if manifest.exists():
        with open(manifest, newline="", encoding="utf-8") as f:
            known = list(csv.DictReader(f))
        rows = [r for r in known if r["pdf_sha256"]]
        for r in known:
            if not r["pdf_sha256"]:
                try:
                    save_pdf(r)
                    rows.append(r)
                except Exception as e:
                    print(f"FAILED {r['number']}: {e}", file=sys.stderr)
                    todo.add(r["number"])
    if failures.exists():
        todo |= set(failures.read_text().split())
    seen, failed = {r["number"] for r in rows}, []
    todo -= seen
    with ThreadPoolExecutor(WORKERS) as pool:
        while todo:
            seen |= todo
            found = set()
            for number, info, rel in pool.map(fetch, sorted(todo)):
                if rel is None:
                    failed.append(number)
                elif info:
                    rows.append(info)
                    found |= rel
            todo = found - seen
    rows.sort(key=lambda r: (r["priority"], r["number"]))
    with open(manifest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    failures.unlink(missing_ok=True)
    if failed:
        failures.write_text("\n".join(sorted(failed)) + "\n")
    print(f"{len(rows)} documents, {len(failed)} failed")


if __name__ == "__main__":
    main()
