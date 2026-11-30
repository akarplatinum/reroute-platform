#!/usr/bin/env python3
"""
Automated creative review workflow for reroute-video-production repository.
Fetches open issues with 'creative-review' label, analyzes renders, provides feedback.
"""

import json
import subprocess
import sys
import os
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
MEMORY_FILE = Path.home() / ".hermes/memories/github_creative_reviews.json"

def run_gh_command(args):
    """Execute gh CLI command and return JSON output."""
    try:
        result = subprocess.run(
            ["gh"] + args,
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads(result.stdout) if result.stdout.strip() else []
    except subprocess.CalledProcessError as e:
        print(f"Error running gh command: {e.stderr}", file=sys.stderr)
        return None
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}", file=sys.stderr)
        print(f"Output was: {result.stdout}", file=sys.stderr)
        return None

def load_reviewed_issues():
    """Load list of already reviewed issue numbers."""
    if MEMORY_FILE.exists():
        with open(MEMORY_FILE) as f:
            data = json.load(f)
            return set(data.get("reviewed_issues", []))
    return set()

def save_reviewed_issue(issue_number):
    """Add issue number to reviewed list."""
    reviewed = load_reviewed_issues()
    reviewed.add(issue_number)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(MEMORY_FILE, "w") as f:
        json.dump({"reviewed_issues": sorted(list(reviewed))}, f, indent=2)

def main():
    # Fetch open issues with creative-review label
    issues = run_gh_command([
        "issue", "list",
        "--repo", REPO,
        "--label", "creative-review",
        "--state", "open",
        "--json", "number,title,body,url,labels"
    ])
    
    if issues is None:
        print("Failed to fetch issues", file=sys.stderr)
        return 1
    
    if not issues:
        print("No open creative-review issues found")
        return 0
    
    reviewed = load_reviewed_issues()
    unreviewed = [issue for issue in issues if issue["number"] not in reviewed]
    
    if not unreviewed:
        print("All creative-review issues have been reviewed")
        return 0
    
    print(f"Found {len(unreviewed)} unreviewed issue(s):")
    for issue in unreviewed:
        print(f"\n#{issue['number']}: {issue['title']}")
        print(f"URL: {issue['url']}")
        print(f"Body preview: {issue['body'][:200] if issue['body'] else '(empty)'}...")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
