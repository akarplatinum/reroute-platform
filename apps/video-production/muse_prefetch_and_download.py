#!/usr/bin/env python3
"""
Muse Creative Review - Complete Autonomous Workflow
Run this before the Hermes cron, or integrate into the cron setup
"""
import json
import subprocess
import sys
import re
import urllib.request
import os
from pathlib import Path
from datetime import datetime

# Configuration
REPO = "akarplatinum/reroute-video-production"
MEMORY_FILE = Path.home() / ".hermes/profiles/default/memories/github_issues_reviewed.json"
REFERENCE_IMAGE = Path.home() / "scene1_higgsfield_styled_720p.png"
DOWNLOAD_DIR = Path("/tmp/creative_review_downloads")

def load_reviewed_issues():
    """Load set of already-reviewed issue numbers"""
    if MEMORY_FILE.exists():
        try:
            content = MEMORY_FILE.read_text().strip()
            if content and content != '[]':
                data = json.loads(content)
                return set(data) if isinstance(data, list) else set()
        except:
            pass
    return set()

def save_reviewed_issue(issue_number):
    """Add issue to reviewed set"""
    reviewed = load_reviewed_issues()
    reviewed.add(issue_number)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(json.dumps(sorted(list(reviewed)), indent=2))

def fetch_issues_gh_cli():
    """Fetch issues using gh CLI"""
    try:
        result = subprocess.run(
            ['gh', 'issue', 'list',
             '--repo', REPO,
             '--label', 'creative-review',
             '--state', 'open',
             '--json', 'number,title,body,url,labels',
             '--limit', '50'],
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )
        return json.loads(result.stdout) if result.stdout else []
    except Exception as e:
        print(f"gh CLI failed: {e}", file=sys.stderr)
        return None

def fetch_issues_api():
    """Fallback: fetch via GitHub REST API"""
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        # Try .hermes/.env
        env_path = Path.home() / '.hermes' / '.env'
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith('GITHUB_TOKEN='):
                    token = line.split('=', 1)[1].strip().strip('"\'')
                    break
    
    if not token:
        return None
    
    try:
        url = f'https://api.github.com/repos/{REPO}/issues?labels=creative-review&state=open&per_page=50'
        req = urllib.request.Request(
            url,
            headers={
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'Muse-Creative-Review'
            }
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            issues = json.loads(response.read().decode())
            # Filter out PRs
            return [i for i in issues if 'pull_request' not in i]
    except Exception as e:
        print(f"API fetch failed: {e}", file=sys.stderr)
        return None

def extract_image_urls(body):
    """Extract image URLs from issue body"""
    if not body:
        return []
    
    patterns = [
        r'https://pub-[a-f0-9]+\.r2\.dev/[^\s\)]+\.png',
        r'https://[^\s]+\.r2\.cloudflarestorage\.com/[^\s\)]+\.png',
        r'https://github\.com/user-attachments/assets/[^\s\)]+',
    ]
    
    urls = []
    for pattern in patterns:
        urls.extend(re.findall(pattern, body, re.IGNORECASE))
    
    return [url.rstrip(')>,.;') for url in urls]

def download_image(url, dest_path):
    """Download image from URL"""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Muse-Agent'})
        with urllib.request.urlopen(req, timeout=60) as response:
            dest_path.write_bytes(response.read())
        return True
    except Exception as e:
        print(f"Download failed for {url}: {e}", file=sys.stderr)
        return False

def post_github_comment(issue_number, comment_body):
    """Post a comment to GitHub issue"""
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        env_path = Path.home() / '.hermes' / '.env'
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith('GITHUB_TOKEN='):
                    token = line.split('=', 1)[1].strip().strip('"\'')
                    break
    
    if not token:
        return False
    
    try:
        url = f'https://api.github.com/repos/{REPO}/issues/{issue_number}/comments'
        req = urllib.request.Request(
            url,
            data=json.dumps({'body': comment_body}).encode(),
            headers={
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'Content-Type': 'application/json',
                'User-Agent': 'Muse-Agent'
            },
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status == 201
    except Exception as e:
        print(f"Failed to post comment: {e}", file=sys.stderr)
        return False

def add_github_label(issue_number, label):
    """Add label to GitHub issue"""
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        env_path = Path.home() / '.hermes' / '.env'
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith('GITHUB_TOKEN='):
                    token = line.split('=', 1)[1].strip().strip('"\'')
                    break
    
    if not token:
        return False
    
    try:
        url = f'https://api.github.com/repos/{REPO}/issues/{issue_number}/labels'
        req = urllib.request.Request(
            url,
            data=json.dumps({'labels': [label]}).encode(),
            headers={
                'Authorization': f'token {token}',
                'Accept': 'application/vnd.github.v3+json',
                'Content-Type': 'application/json',
                'User-Agent': 'Muse-Agent'
            },
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status == 200
    except Exception as e:
        print(f"Failed to add label: {e}", file=sys.stderr)
        return False

def main():
    """Main workflow"""
    print(f"=== Muse Creative Review ===")
    print(f"Time: {datetime.now().isoformat()}")
    print()
    
    # Fetch issues
    print("Fetching issues...")
    issues = fetch_issues_gh_cli()
    if issues is None:
        print("  gh CLI failed, trying API...")
        issues = fetch_issues_api()
    
    if issues is None:
        print("ERROR: Could not fetch issues")
        return {"error": "Failed to fetch issues"}
    
    if not issues:
        print("✓ No open creative-review issues")
        return {"status": "silent", "message": "No issues to review"}
    
    print(f"Found {len(issues)} open issues")
    
    # Filter unreviewed
    reviewed = load_reviewed_issues()
    unreviewed = [i for i in issues if i['number'] not in reviewed]
    
    if not unreviewed:
        print(f"✓ All {len(issues)} issues already reviewed")
        return {"status": "silent", "message": "All issues reviewed"}
    
    print(f"Found {len(unreviewed)} unreviewed issues")
    print()
    
    # Process each unreviewed issue
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    
    for issue in unreviewed:
        num = issue['number']
        title = issue['title']
        print(f"[#{num}] {title}")
        
        # Extract image URL
        urls = extract_image_urls(issue.get('body', ''))
        if not urls:
            print("  ⚠ No image URL found - skipping")
            continue
        
        image_url = urls[0]
        print(f"  Image: {image_url[:80]}...")
        
        # Download image
        local_path = DOWNLOAD_DIR / f"issue_{num}.png"
        print(f"  Downloading...")
        if not download_image(image_url, local_path):
            print("  ✗ Download failed")
            continue
        
        print(f"  ✓ Downloaded to {local_path}")
        
        # At this point, Hermes would use vision_analyze to review
        # For now, save the data for Hermes to process
        results.append({
            'issue_number': num,
            'title': title,
            'url': issue['url'],
            'image_url': image_url,
            'local_image_path': str(local_path),
            'status': 'downloaded_ready_for_review'
        })
        
        print()
    
    # Save manifest for Hermes
    manifest = {
        'timestamp': datetime.now().isoformat(),
        'total_open': len(issues),
        'unreviewed': len(unreviewed),
        'downloaded': len(results),
        'reference_image': str(REFERENCE_IMAGE),
        'issues': results
    }
    
    manifest_path = Path('/tmp/creative_review_manifest.json')
    manifest_path.write_text(json.dumps(manifest, indent=2))
    
    print(f"✓ Wrote manifest to {manifest_path}")
    print(f"  {len(results)} issues ready for Hermes vision analysis")
    
    return manifest

if __name__ == '__main__':
    result = main()
    if isinstance(result, dict) and result.get('status') == 'silent':
        sys.exit(0)
    print(json.dumps(result, indent=2))
