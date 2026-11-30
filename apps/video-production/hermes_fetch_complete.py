#!/usr/bin/env python3
"""
Complete Muse Creative Review - To be called from Hermes
Fetches issues, downloads images, returns structured data for vision analysis
"""
import json
import subprocess
import sys
import re
import tempfile
import urllib.request
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
REVIEWED_FILE = Path("/home/sean/reroute-video-production/.muse-reviewed-issues.json")

def load_reviewed():
    """Load reviewed issue numbers"""
    if REVIEWED_FILE.exists():
        try:
            with open(REVIEWED_FILE) as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def fetch_issues():
    """Fetch open creative-review issues via gh CLI"""
    try:
        result = subprocess.run(
            ['gh', 'issue', 'list',
             '--repo', REPO,
             '--label', 'creative-review',
             '--state', 'open',
             '--json', 'number,title,body,url',
             '--limit', '50'],
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )
        return json.loads(result.stdout) if result.stdout else []
    except Exception as e:
        print(json.dumps({"error": f"gh CLI failed: {e}"}), file=sys.stderr)
        return []

def extract_image_urls(body):
    """Extract image URLs from issue body"""
    if not body:
        return []
    
    # R2 URLs and GitHub attachments
    r2_pattern = r'https://[^\s\)]+\.r2\.(?:cloudflarestorage\.com|dev)/[^\s\)]*\.png'
    gh_pattern = r'https://(?:github\.com|private-user-images\.githubusercontent\.com)/[^\s\)]+\.png[^\s\)]*'
    
    urls = []
    urls.extend(re.findall(r2_pattern, body))
    urls.extend(re.findall(gh_pattern, body))
    return list(set(urls))

def download_image(url):
    """Download image to temp file, return path"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'} if 'github' in url else {}
        req = urllib.request.Request(url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=30) as response:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png', dir='/tmp') as tmp:
                tmp.write(response.read())
                return tmp.name
    except Exception as e:
        return None

def main():
    """Main execution"""
    reviewed = load_reviewed()
    issues = fetch_issues()
    
    if not issues:
        print(json.dumps({"status": "no_issues", "issues": []}))
        return
    
    # Filter unreviewed issues with images
    unreviewed_with_images = []
    for issue in issues:
        if issue['number'] in reviewed:
            continue
        
        urls = extract_image_urls(issue.get('body', ''))
        if not urls:
            continue
        
        # Download images
        downloads = []
        for url in urls:
            local_path = download_image(url)
            if local_path:
                downloads.append({"url": url, "path": local_path})
        
        if downloads:
            unreviewed_with_images.append({
                "number": issue['number'],
                "title": issue['title'],
                "url": issue['url'],
                "body": issue.get('body', ''),
                "downloads": downloads
            })
    
    print(json.dumps({
        "status": "success",
        "count": len(unreviewed_with_images),
        "issues": unreviewed_with_images
    }, indent=2))

if __name__ == "__main__":
    main()
