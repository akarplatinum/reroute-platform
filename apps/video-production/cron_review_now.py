#!/usr/bin/env python3
"""
Autonomous creative review - fetch, analyze, comment
Run from Hermes cron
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
REFERENCE_IMAGE = "/home/sean/higgsfield_reference_2.png"
MEMORY_FILE = Path.home() / ".hermes/memories/github_creative_reviews.json"
WORK_DIR = Path.home() / "reroute-video-production/creative_review_workspace"

def run_gh(args):
    """Execute gh CLI command"""
    try:
        result = subprocess.run(
            ["gh"] + args,
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"gh error: {e.stderr}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"gh exception: {e}", file=sys.stderr)
        return None

def load_reviewed():
    """Load set of reviewed issue numbers"""
    if MEMORY_FILE.exists():
        with open(MEMORY_FILE) as f:
            data = json.load(f)
            return set(data.get("reviewed_issues", []))
    return set()

def mark_reviewed(issue_number):
    """Save issue as reviewed"""
    reviewed = load_reviewed()
    reviewed.add(issue_number)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(MEMORY_FILE, "w") as f:
        json.dump({"reviewed_issues": sorted(list(reviewed))}, f, indent=2)

def extract_image_urls(body):
    """Extract image URLs from issue body"""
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
    """Download image from URL"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            with open(output_path, 'wb') as f:
                f.write(response.read())
        return True
    except Exception as e:
        print(f"Download failed: {e}", file=sys.stderr)
        return False

def main():
    """Fetch and process issues"""
    
    # Fetch open creative-review issues
    output = run_gh([
        "issue", "list",
        "--repo", REPO,
        "--label", "creative-review",
        "--state", "open",
        "--json", "number,title,body,url,labels",
        "--limit", "100"
    ])
    
    if output is None:
        return {"error": "Failed to fetch issues from GitHub"}
    
    try:
        issues = json.loads(output)
    except json.JSONDecodeError as e:
        return {"error": f"Failed to parse GitHub response: {e}"}
    
    if not issues:
        return {"status": "silent", "message": "No open creative-review issues"}
    
    # Filter to unreviewed
    reviewed = load_reviewed()
    unreviewed = [i for i in issues if i["number"] not in reviewed]
    
    if not unreviewed:
        return {
            "status": "silent",
            "message": f"All {len(issues)} issues have been reviewed"
        }
    
    # Create workspace
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    
    for issue in unreviewed:
        issue_num = issue["number"]
        title = issue["title"]
        body = issue.get("body", "")
        url = issue["url"]
        
        # Extract image URLs
        image_urls = extract_image_urls(body)
        
        if not image_urls:
            results.append({
                "issue": issue_num,
                "title": title,
                "status": "skipped",
                "reason": "no images found"
            })
            continue
        
        # Download first image
        image_path = WORK_DIR / f"issue_{issue_num}_render.png"
        
        if not download_image(image_urls[0], image_path):
            results.append({
                "issue": issue_num,
                "title": title,
                "status": "failed",
                "reason": "download failed"
            })
            continue
        
        # Image ready for analysis - return to Hermes for vision_analyze
        results.append({
            "issue": issue_num,
            "title": title,
            "url": url,
            "image_url": image_urls[0],
            "local_path": str(image_path),
            "status": "ready_for_review"
        })
    
    return {
        "status": "success",
        "total_issues": len(issues),
        "unreviewed": len(unreviewed),
        "ready_for_review": [r for r in results if r["status"] == "ready_for_review"],
        "skipped": [r for r in results if r["status"] != "ready_for_review"]
    }

if __name__ == "__main__":
    result = main()
    print(json.dumps(result, indent=2))
