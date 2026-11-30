#!/usr/bin/env python3
"""
Autonomous Creative Review for GitHub Issues
Fetches open creative-review issues and analyzes them using vision_analyze
"""
import json
import subprocess
import sys
import os
import re
import urllib.request
from pathlib import Path
from datetime import datetime

REPO = "akarplatinum/reroute-video-production"
MEMORY_DIR = Path.home() / ".hermes/memories"
REVIEWED_FILE = MEMORY_DIR / "github_creative_reviews.json"
WORK_DIR = Path.home() / "reroute-video-production/creative_review_workspace"

def run_gh_api(endpoint, params=None):
    """Execute gh api command."""
    cmd = ["gh", "api", endpoint]
    if params:
        for key, value in params.items():
            cmd.extend(["-f", f"{key}={value}"])
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"GitHub API error: {e.stderr}", file=sys.stderr)
        return None
    except json.JSONDecodeError:
        print(f"Failed to parse GitHub API response", file=sys.stderr)
        return None

def load_reviewed_issues():
    """Load set of previously reviewed issue numbers."""
    if REVIEWED_FILE.exists():
        with open(REVIEWED_FILE) as f:
            data = json.load(f)
            return set(data.get("reviewed_issues", []))
    return set()

def save_reviewed_issue(issue_number):
    """Mark an issue as reviewed."""
    reviewed = load_reviewed_issues()
    reviewed.add(issue_number)
    REVIEWED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(REVIEWED_FILE, "w") as f:
        json.dump({"reviewed_issues": sorted(list(reviewed))}, f, indent=2)

def extract_image_urls(body):
    """Extract image URLs from issue body."""
    if not body:
        return []
    
    patterns = [
        r'https://[^\s]+\.r2\.cloudflarestorage\.com/[^\s)"\'>]+',
        r'https://user-images\.githubusercontent\.com/[^\s)"\'>]+',
        r'https://github\.com/[^/]+/[^/]+/assets/[^\s)"\'>]+',
        r'https://[^\s]+\.(?:png|jpg|jpeg|gif|webp)(?:\?[^\s)"\'>]*)?'
    ]
    
    urls = []
    for pattern in patterns:
        urls.extend(re.findall(pattern, body, re.IGNORECASE))
    
    return list(set(urls))

def download_image(url, output_path):
    """Download image from URL."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            with open(output_path, 'wb') as f:
                f.write(response.read())
        return True
    except Exception as e:
        print(f"Download failed for {url}: {e}", file=sys.stderr)
        return False

def fetch_open_issues():
    """Get all open issues with creative-review label."""
    issues = run_gh_api(
        f"/repos/{REPO}/issues",
        {"state": "open", "labels": "creative-review", "per_page": "100"}
    )
    
    if issues is None:
        return []
    
    # Filter out pull requests
    return [i for i in issues if 'pull_request' not in i]

def main():
    """Main workflow - just output the data for Hermes to process."""
    
    # Fetch issues
    issues = fetch_open_issues()
    
    if not issues:
        return {"status": "silent", "message": "No open creative-review issues found"}
    
    # Filter to unreviewed
    reviewed = load_reviewed_issues()
    unreviewed = [i for i in issues if i["number"] not in reviewed]
    
    if not unreviewed:
        return {"status": "silent", "message": f"All {len(issues)} issue(s) have been reviewed"}
    
    # Create workspace
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    
    for issue in unreviewed:
        # Extract images
        image_urls = extract_image_urls(issue.get('body', ''))
        
        issue_data = {
            "number": issue["number"],
            "title": issue["title"],
            "url": issue["html_url"],
            "created_at": issue["created_at"],
            "author": issue["user"]["login"],
            "image_urls": image_urls,
            "body_preview": (issue.get('body', '') or '')[:500]
        }
        
        if not image_urls:
            issue_data["status"] = "no_images"
            results.append(issue_data)
            continue
        
        # Download first image
        image_filename = f"issue_{issue['number']}_render.png"
        image_path = WORK_DIR / image_filename
        
        if download_image(image_urls[0], image_path):
            issue_data["status"] = "ready_for_review"
            issue_data["local_image_path"] = str(image_path)
            issue_data["image_size_bytes"] = image_path.stat().st_size
        else:
            issue_data["status"] = "download_failed"
        
        results.append(issue_data)
    
    return {
        "status": "success",
        "total_issues": len(issues),
        "reviewed_count": len(reviewed),
        "unreviewed_count": len(unreviewed),
        "issues": results
    }

if __name__ == "__main__":
    result = main()
    print(json.dumps(result, indent=2))
