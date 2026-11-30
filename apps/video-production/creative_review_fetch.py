#!/usr/bin/env python3
"""
Creative Review Automation - Complete Workflow
This script:
1. Fetches open creative-review issues from GitHub
2. Downloads render images
3. Creates analysis report for Hermes to review with vision_analyze
4. Tracks which issues have been reviewed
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
        with urllib.request.urlopen(req) as response:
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

def create_analysis_manifest(issue, image_path):
    """Create a manifest file for Hermes to process."""
    manifest = {
        "issue_number": issue["number"],
        "issue_title": issue["title"],
        "issue_url": issue["html_url"],
        "render_path": str(image_path),
        "reference_path": str(Path.home() / "higgsfield_reference_2.png"),
        "timestamp": datetime.now().isoformat(),
        "quality_criteria": {
            "background": "Dark navy (#1B2232) with ground horizon",
            "bird_anatomy": {
                "body": "Egg/oval shaped, vertically oriented",
                "eyes": "Two circular white eyes with dark pupils",
                "wings": "Darker curved area on right side",
                "feet": "Orange L-shaped feet, thin legs visible",
                "shading": "Split shading with darker tone on right/back",
                "style": "Lineless vector art, NO black outlines"
            },
            "contact_shadows": "Under ALL characters and buildings",
            "store": "Striped awning + warm glowing yellow windows",
            "text_labels": "Clean, readable, no AI garbling",
            "shipping_boxes": "Golden boxes on dashed paths"
        }
    }
    
    manifest_path = image_path.parent / f"issue_{issue['number']}_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    return manifest_path

def main():
    """Main workflow."""
    print("=" * 70)
    print("Creative Review Automation")
    print("Repository: akarplatinum/reroute-video-production")
    print("=" * 70)
    print()
    
    # Fetch issues
    print("📋 Fetching open creative-review issues...")
    issues = fetch_open_issues()
    
    if not issues:
        print("✓ No open creative-review issues found")
        print("\n[SILENT]")
        return 0
    
    print(f"Found {len(issues)} open issue(s)")
    
    # Filter to unreviewed
    reviewed = load_reviewed_issues()
    unreviewed = [i for i in issues if i["number"] not in reviewed]
    
    if not unreviewed:
        print(f"✓ All {len(issues)} issue(s) have been reviewed")
        print("\n[SILENT]")
        return 0
    
    print(f"📝 {len(unreviewed)} unreviewed issue(s) to process\n")
    
    # Create workspace
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    
    manifests = []
    
    for issue in unreviewed:
        print(f"\n{'─' * 70}")
        print(f"Issue #{issue['number']}: {issue['title']}")
        print(f"URL: {issue['html_url']}")
        print(f"Created: {issue['created_at']} by {issue['user']['login']}")
        
        # Extract images
        image_urls = extract_image_urls(issue['body'])
        
        if not image_urls:
            print("⚠️  No images found in issue body")
            
            # Post comment
            comment = ("No render images found in this issue.\n\n"
                      "Please attach the PNG render or provide an R2 URL to the image.\n\n"
                      "Expected: 1920x1080 or 1280x720 PNG of the completed frame.")
            
            subprocess.run([
                "gh", "issue", "comment", str(issue['number']),
                "--repo", REPO,
                "--body", comment
            ], check=False)
            
            # Add needs-changes label
            subprocess.run([
                "gh", "issue", "edit", str(issue['number']),
                "--repo", REPO,
                "--add-label", "needs-changes"
            ], check=False)
            
            save_reviewed_issue(issue['number'])
            continue
        
        print(f"Found {len(image_urls)} image(s):")
        for url in image_urls:
            print(f"  • {url}")
        
        # Download first image
        image_filename = f"issue_{issue['number']}_render.png"
        image_path = WORK_DIR / image_filename
        
        print(f"\n📥 Downloading to {image_path}...")
        if not download_image(image_urls[0], image_path):
            print("❌ Download failed, skipping")
            continue
        
        print(f"✓ Downloaded {image_path.stat().st_size:,} bytes")
        
        # Create manifest
        manifest_path = create_analysis_manifest(issue, image_path)
        manifests.append({
            "issue_number": issue['number'],
            "manifest_path": str(manifest_path),
            "image_path": str(image_path)
        })
        
        print(f"✓ Created analysis manifest: {manifest_path}")
    
    # Create summary for Hermes
    if manifests:
        summary_path = WORK_DIR / "review_summary.json"
        with open(summary_path, "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "total_issues": len(issues),
                "reviewed": len(reviewed),
                "new_to_review": len(manifests),
                "manifests": manifests
            }, f, indent=2)
        
        print(f"\n{'=' * 70}")
        print(f"✓ Prepared {len(manifests)} issue(s) for review")
        print(f"Summary: {summary_path}")
        print()
        print("Next: Hermes will analyze each render using vision_analyze")
        print("=" * 70)
        
        # Output the manifests for Hermes to process
        print("\n" + json.dumps(manifests, indent=2))
        return len(manifests)
    else:
        print("\n[SILENT]")
        return 0

if __name__ == "__main__":
    sys.exit(main())
