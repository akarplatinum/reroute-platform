#!/usr/bin/env python3
"""
Prefetch GitHub creative-review issues for Hermes autonomous processing
Run this script BEFORE the Hermes cron job
"""
import json
import subprocess
import urllib.request
import re
import os
from pathlib import Path
from datetime import datetime

REPO = "akarplatinum/reroute-video-production"
MANIFEST = Path("/tmp/creative_review_manifest.json")
IMG_DIR = Path("/tmp/creative_review_images")
TRACKER = Path.home() / ".hermes/profiles/default/cron/creative_review_tracker.json"
REF_IMAGE = Path.home() / "higgsfield_reference_2.png"

def log(msg):
    print(f"[{datetime.now().isoformat()}] {msg}")

def get_github_token():
    """Try multiple methods to get GitHub token"""
    # Method 1: Environment variable
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        log("✓ Using GITHUB_TOKEN from environment")
        return token
    
    # Method 2: gh CLI
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )
        token = result.stdout.strip()
        if token:
            log("✓ Using token from gh CLI")
            return token
    except:
        pass
    
    log("✗ No GitHub token available")
    return None

def fetch_issues(token):
    """Fetch issues via gh CLI or API"""
    # Try gh CLI first (easiest)
    try:
        log("Fetching via gh CLI...")
        result = subprocess.run(
            ["gh", "issue", "list",
             "--repo", REPO,
             "--label", "creative-review",
             "--state", "open",
             "--json", "number,title,body,url",
             "--limit", "50"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )
        issues = json.loads(result.stdout)
        log(f"✓ Fetched {len(issues)} issues via gh CLI")
        return issues
    except Exception as e:
        log(f"✗ gh CLI failed: {e}")
    
    # Fallback to API
    if token:
        try:
            log("Fetching via GitHub API...")
            url = f"https://api.github.com/repos/{REPO}/issues?labels=creative-review&state=open&per_page=50"
            req = urllib.request.Request(
                url,
                headers={
                    'Authorization': f'token {token}',
                    'Accept': 'application/vnd.github+json',
                    'User-Agent': 'ReRoute-Creative-Reviewer/1.0'
                }
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                issues = json.loads(response.read())
                # Filter out PRs
                issues = [i for i in issues if 'pull_request' not in i]
                # Normalize to match gh CLI format
                issues = [
                    {
                        "number": i["number"],
                        "title": i["title"],
                        "body": i.get("body", ""),
                        "url": i["html_url"]
                    }
                    for i in issues
                ]
                log(f"✓ Fetched {len(issues)} issues via API")
                return issues
        except Exception as e:
            log(f"✗ API fetch failed: {e}")
    
    return []

def extract_image_url(body):
    """Extract image URL from issue body"""
    if not body:
        return None
    
    patterns = [
        r'https://pub-[a-f0-9]+\.r2\.dev/[^\s\)]+\.png',
        r'https://github\.com/[^\s\)]+/assets/[^\s\)]+\.png',
        r'!\[.*?\]\((https://[^\)]+\.png)\)',
        r'https?://[^\s<>\"{}|\\^`\[\]]+\.png'
    ]
    
    for i, pattern in enumerate(patterns):
        m = re.search(pattern, body, re.IGNORECASE)
        if m:
            return m.group(1) if i == 2 else m.group(0)
    
    return None

def download_image(url, issue_number):
    """Download image from URL"""
    try:
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        filename = IMG_DIR / f"issue_{issue_number}.png"
        
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'ReRoute-Creative-Reviewer/1.0'}
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            with open(filename, 'wb') as f:
                f.write(response.read())
        
        log(f"  ✓ Downloaded image for issue #{issue_number}")
        return str(filename)
    except Exception as e:
        log(f"  ✗ Failed to download image for #{issue_number}: {e}")
        return None

def main():
    log("Starting creative review prefetch")
    
    # Get token
    token = get_github_token()
    
    # Fetch issues
    issues = fetch_issues(token)
    
    if not issues:
        log("No issues found")
        MANIFEST.write_text(json.dumps({
            "issues": [],
            "fetched_at": datetime.now().isoformat(),
            "message": "No open creative-review issues found"
        }, indent=2))
        return
    
    log(f"Found {len(issues)} open issues")
    
    # Load reviewed tracker
    reviewed = []
    if TRACKER.exists():
        try:
            with open(TRACKER) as f:
                reviewed = json.load(f).get("reviewed", [])
        except:
            pass
    
    # Filter unreviewed
    unreviewed = [i for i in issues if i["number"] not in reviewed]
    
    log(f"Unreviewed: {len(unreviewed)}")
    
    if not unreviewed:
        log("All issues already reviewed")
        MANIFEST.write_text(json.dumps({
            "issues": [],
            "fetched_at": datetime.now().isoformat(),
            "message": f"All {len(issues)} issues already reviewed"
        }, indent=2))
        return
    
    # Download images
    for issue in unreviewed:
        number = issue["number"]
        body = issue.get("body", "")
        img_url = extract_image_url(body)
        
        if img_url:
            log(f"Issue #{number}: {issue['title']}")
            local_path = download_image(img_url, number)
            issue["image_url"] = img_url
            issue["local_image"] = local_path
        else:
            log(f"Issue #{number}: No image URL found")
            issue["image_url"] = None
            issue["local_image"] = None
    
    # Write manifest
    manifest_data = {
        "issues": unreviewed,
        "fetched_at": datetime.now().isoformat(),
        "image_dir": str(IMG_DIR),
        "reference_image": str(REF_IMAGE),
        "total_open": len(issues),
        "unreviewed_count": len(unreviewed)
    }
    
    MANIFEST.write_text(json.dumps(manifest_data, indent=2))
    log(f"✓ Manifest written to {MANIFEST}")
    log(f"✓ Prefetch complete - ready for Hermes cron")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
