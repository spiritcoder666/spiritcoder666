"""Fill the "Recently pushed" block of the profile README from my public repos.

Runs in GitHub Actions (.github/workflows/update-readme.yml). Standard library only.
Lists the 5 most recently pushed public, non-fork, non-archived repos (skipping this
profile repo and practice-log repos) and rewrites the text between the README markers.
"""

import json
import os
import re
import textwrap
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "spiritcoder666")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- recent_pushes starts -->", "<!-- recent_pushes ends -->"
SKIP = {USER.lower(), "leetcode", "neetcode-submissions", "priv", "prep"}


def fetch_repos():
    url = f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=30&type=owner"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def build_lines(repos):
    lines = []
    for repo in repos:
        if repo.get("fork") or repo.get("private") or repo.get("archived"):
            continue
        if repo["name"].lower() in SKIP:
            continue
        desc = " ".join((repo.get("description") or "").split())
        lang = repo.get("language")
        detail = textwrap.shorten(desc, 80, placeholder="…") if desc else (lang or "")
        date = repo["pushed_at"][:10]
        line = f"- [{repo['name']}]({repo['html_url']})"
        if detail:
            line += f" — {detail}"
        lines.append(f"{line} · {date}")
        if len(lines) == 5:
            break
    return lines or ["_Updates automatically every day from my public repos._"]


def main():
    text = README.read_text(encoding="utf-8")
    block = "\n".join(build_lines(fetch_repos()))
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    # The blank lines matter: without them GitHub shows the list as raw text inside the <td>.
    new_text = pattern.sub(lambda _: f"{START}\n\n{block}\n\n{END}", text)
    if new_text != text:
        README.write_text(new_text, encoding="utf-8")
        print("README updated")
    else:
        print("No change")


if __name__ == "__main__":
    main()
