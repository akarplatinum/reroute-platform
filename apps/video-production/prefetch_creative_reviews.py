#!/usr/bin/env python3
"""
Pre-fetch script for creative review cron job
Run this manually BEFORE the Hermes cron to prepare issue data:

    python3 ~/reroute-video-production/prefetch_creative_reviews.py

It will:
1. Fetch open creative-review issues from GitHub
2. Download any referenced images
3. Save manifest to /tmp/creative_review_manifest.json
4. Hermes cron can then read this manifest and do the actual vision analysis
"""
import subprocess
import json
import sys
import re
import urllib.request
from pathlib import Path
from datetime import datetime

REPO = "akarplatinum/reroute-video-production"
OUTPUT_MANIFEST = Path("/tmp/creative_review_manifest.json")
DOWNLOAD_DIR = Path("/tmp/creative_review_images")
MEMORY_FILE = Path.home() / ".hermes/profiles/default/memories/github_creative_reviews.json"

def load_reviewed():
    """Load already reviewed issue numbers"""
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE) as f:
                data = json.load(f)
                return set(data.get("reviewed_issues", []))
        except:
            pass
    return set()

def fetch_issues():
    """Fetch open creative-review issues via gh CLI"""
    try:
        result = subprocess.run(
            ['gh', 'issue', 'list',
             '--repo', REPO,
             '--label', 'creative-review',
             '--state', 'open',
             '--json', 'number,title,body,url,labels,createdAt',
             '--limit', '50'],
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )
        return json.loads(result.stdout) if result.stdout else []
    except subprocess.CalledProcessError as e:
        print(f"ERROR: gh CLI failed: {e.stderr}", file=sys.stderr)
        print("\nMake sure you're authenticated:", file=sys.stderr)
        print("  gh auth login", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("ERROR: gh CLI not found. Install it:", file=sys.stderr)
        print("  https://cli.github.com/", file=sys.stderr)
        sys.exit(1)

def extract_image_urls(body):
    """Extract image URLs from issue body"""
    if not body:
        return []
    
    patterns = [
        r'https://[^\s\)]+\.r2\.(?:cloudflarestorage\.com|dev)/[^\s\)]*\.png[^\s\)]*',
        r'https://(?:github\.com|private-user-images\.githubusercontent\.com|user-images\.githubusercontent\.com)/[^\s\)]+\.(?:png|jpg|jpeg)[^\s\)]*',
    ]
    
    urls = []
    for pattern in patterns:
        urls.extend(re.findall(pattern, body, re.IGNORECASE))
    
    return [url.rstrip(')>,.;') for url in urls]

def download_image(url, dest):
    """Download image"""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Creative-Review-Prefetch'})
        with urllib.request.urlopen(req, timeout=30) as response:
            dest.write_bytes(response.read())
        return True
    except Exception as e:
        print(f"  WARNING: Download failed for {url}: {e}", file=sys.stderr)
        return False

def main():
    print(f"=== Creative Review Pre-Fetch ===")
    print(f"Time: {datetime.now().isoformat()}")
    print(f"Repository: {REPO}")
    print()
    
    # Fetch issues
    print("Fetching issues...")
    issues = fetch_issues()
    
    if not issues:
        print("✓ No open creative-review issues found")
        OUTPUT_MANIFEST.write_text(json.dumps({
            'status': 'silent',
            'message': 'No open creative-review issues',
            'fetched_at': datetime.now().isoformat()
        }, indent=2))
        return 0
    
    print(f"Found {len(issues)} open issues with 'creative-review' label")
    
    # Filter to unreviewed
    reviewed = load_reviewed()
    unreviewed = [i for i in issues if i['number'] not in reviewed]
    
    if not unreviewed:
        print(f"✓ All {len(issues)} issues already reviewed")
        OUTPUT_MANIFEST.write_text(json.dumps({
            'status': 'silent',
            'message': f'All {len(issues)} issues already reviewed',
            'fetched_at': datetime.now().isoformat()
        }, indent=2))
        return 0
    
    print(f"Found {len(unreviewed)} unreviewed issues")
    
    # Prepare download directory
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    
    # Process issues
    manifest_issues = []
    for issue in unreviewed:
        num = issue['number']
        title = issue['title']
        print(f"\n[#{num}] {title}")
        
        # Extract images
        urls = extract_image_urls(issue.get('body', ''))
        if not urls:
            print("  ⚠ No images found")
            continue
        
        print(f"  Found {len(urls)} image(s)")
        
        # Download first image
        img_filename = f"issue_{num}.png"
        img_path = DOWNLOAD_DIR / img_filename
        
        print(f"  Downloading to {img_path}...")
        if download_image(urls[0], img_path):
            print("  ✓ Downloaded")
            manifest_issues.append({
                'number': num,
                'title': title,
                'body': issue.get('body', ''),
                'url': issue['url'],
                'created_at': issue.get('createdAt', ''),
                'labels': [l['name'] for l in issue.get('labels', [])],
                'image_url': urls[0],
                'local_image_path': str(img_path),
                'all_image_urls': urls
            })
        else:
            print("  ✗ Download failed")
    
    # Save manifest
    manifest = {
        'status': 'success' if manifest_issues else 'no_images',
        'fetched_at': datetime.now().isoformat(),
        'total_open': len(issues),
        'unreviewed': len(unreviewed),
        'with_images': len(manifest_issues),
        'reference_image': str(Path.home() / 'higgsfield_reference_2.png'),
        'issues': manifest_issues
    }
    
    OUTPUT_MANIFEST.write_text(json.dumps(manifest, indent=2))
    print(f"\n✓ Wrote manifest to {OUTPUT_MANIFEST}")
    print(f"  {len(manifest_issues)} issues ready for review")
    print("\nNow Hermes cron can run and process these issues.")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
