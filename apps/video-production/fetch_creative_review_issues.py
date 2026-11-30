#!/usr/bin/env python3
"""
GitHub Creative Review - Fetch Issues
Uses gh CLI to fetch open creative-review issues from akarplatinum/reroute-video-production
"""

import subprocess
import json
import sys

REPO = "akarplatinum/reroute-video-production"

def main():
    """Fetch open issues with creative-review label."""
    cmd = [
        "gh", "api",
        f"/repos/{REPO}/issues",
        "-f", "state=open",
        "-f", "labels=creative-review",
        "-f", "per_page=100"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        issues = json.loads(result.stdout)
        
        # Filter out pull requests (GitHub API returns PRs in /issues endpoint)
        issues = [i for i in issues if 'pull_request' not in i]
        
        if not issues:
            print("[]")  # Empty array for no issues
            return 0
        
        # Output structured JSON
        output = []
        for issue in issues:
            output.append({
                "number": issue["number"],
                "title": issue["title"],
                "body": issue["body"],
                "url": issue["html_url"],
                "labels": [label["name"] for label in issue["labels"]],
                "created_at": issue["created_at"],
                "user": issue["user"]["login"]
            })
        
        print(json.dumps(output, indent=2))
        return 0
        
    except subprocess.CalledProcessError as e:
        print(f"Error fetching issues: {e.stderr}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
