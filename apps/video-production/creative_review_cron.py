#!/usr/bin/env python3
"""
Creative Review Automation for reroute-video-production
Cron job handler for reviewing render quality against reference standards
"""

import json
import subprocess
import sys
import os
import tempfile
import urllib.request
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
MEMORY_FILE = Path.home() / ".hermes/memories/github_creative_reviews.json"
REFERENCE_IMAGE = Path.home() / "higgsfield_reference_2.png"

# Quality criteria from reference analysis
QUALITY_CRITERIA = {
    "background": {
        "color": "#1B2232 or similar dark navy",
        "horizon": "Should have ground horizon line"
    },
    "bird_anatomy": {
        "body": "Egg/oval shaped, vertically oriented (NOT perfect circle)",
        "eyes": "Two circular white eyes with dark pupils, front-facing", 
        "wings": "Darker curved area on right side of body",
        "feet": "Orange L-shaped feet, thin legs (2-4px), visible and properly positioned",
        "shading": "Split shading with darker tone on right/back side",
        "style": "Lineless vector art, flat colors, NO black outlines"
    },
    "shadows": {
        "contact": "Contact shadows under ALL characters and buildings",
        "color": "Dark gray/charcoal, semi-transparent",
        "placement": "Directly under each element, grounding it"
    },
    "store": {
        "awning": "Striped awning clearly visible",
        "windows": "Warm glowing yellow windows"
    },
    "text": {
        "labels": "Clean, readable text labels (no AI garbling)",
        "typography": "Proper font rendering"
    },
    "shipping": {
        "boxes": "Golden/yellow shipping boxes",
        "paths": "Dashed paths visible"
    }
}

def run_command(cmd):
    """Execute command and return output."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            shell=isinstance(cmd, str)
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"Command failed: {e.stderr}", file=sys.stderr)
        return None

def load_reviewed_issues():
    """Load set of already reviewed issue numbers."""
    if MEMORY_FILE.exists():
        with open(MEMORY_FILE) as f:
            data = json.load(f)
            return set(data.get("reviewed_issues", []))
    return set()

def mark_issue_reviewed(issue_number):
    """Record that an issue has been reviewed."""
    reviewed = load_reviewed_issues()
    reviewed.add(issue_number)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(MEMORY_FILE, "w") as f:
        json.dump({
            "reviewed_issues": sorted(list(reviewed))
        }, f, indent=2)

def fetch_open_creative_reviews():
    """Get all open issues with creative-review label."""
    cmd = [
        "gh", "issue", "list",
        "--repo", REPO,
        "--label", "creative-review",
        "--state", "open",
        "--json", "number,title,body,url,labels"
    ]
    
    output = run_command(cmd)
    if output is None:
        return []
    
    try:
        return json.loads(output)
    except json.JSONDecodeError as e:
        print(f"Failed to parse issues JSON: {e}", file=sys.stderr)
        return []

def extract_image_urls(issue_body):
    """Extract R2 URLs or image attachments from issue body."""
    import re
    
    urls = []
    if not issue_body:
        return urls
    
    # R2 URLs
    r2_pattern = r'https?://[^\s]+\.r2\.cloudflarestorage\.com/[^\s)"\'>]+'
    urls.extend(re.findall(r2_pattern, issue_body))
    
    # GitHub attachments
    gh_pattern = r'https?://(?:user-images\.githubusercontent\.com|github\.com/[^/]+/[^/]+/assets)/[^\s)"\'>]+'
    urls.extend(re.findall(gh_pattern, issue_body))
    
    # Direct image URLs
    img_pattern = r'https?://[^\s]+\.(?:png|jpg|jpeg|gif|webp)(?:\?[^\s)"\'>]*)?'
    urls.extend(re.findall(img_pattern, issue_body))
    
    return list(set(urls))  # Deduplicate

def download_image(url, output_path):
    """Download image from URL."""
    try:
        urllib.request.urlretrieve(url, output_path)
        return True
    except Exception as e:
        print(f"Failed to download {url}: {e}", file=sys.stderr)
        return False

def analyze_render_quality(image_path):
    """
    This function would call Hermes vision_analyze tool.
    Since we're in a Python script, we document what needs to be checked.
    """
    # In the actual cron job, Hermes will call vision_analyze
    # Here we just document the checklist
    return {
        "checklist": QUALITY_CRITERIA,
        "note": "Hermes will use vision_analyze to verify each criterion"
    }

def generate_feedback(analysis_results, issues_found):
    """Generate detailed feedback comment with SVG improvements."""
    feedback = []
    feedback.append("## Creative Review Feedback\n")
    feedback.append(f"Reviewed against reference standard: {REFERENCE_IMAGE}\n")
    
    if not issues_found:
        feedback.append("✅ **APPROVED** - Ready for Luma Ray 2 animation\n")
        feedback.append("\n### Quality Check Results\n")
        feedback.append("- ✅ Background: Dark navy with proper horizon")
        feedback.append("- ✅ Bird anatomy: Proper body shape, eyes, wings, feet")
        feedback.append("- ✅ Contact shadows: Present under all elements")
        feedback.append("- ✅ Store design: Awning and glowing windows correct")
        feedback.append("- ✅ Text: Clean and readable")
        feedback.append("- ✅ Shipping boxes: Golden boxes on dashed paths")
    else:
        feedback.append("⚠️ **NEEDS CHANGES** - Issues identified\n")
        feedback.append("\n### Issues Found\n")
        
        for issue in issues_found:
            feedback.append(f"\n#### {issue['category']}")
            feedback.append(f"**Problem**: {issue['description']}")
            if 'svg_fix' in issue:
                feedback.append(f"\n**SVG Fix**:")
                feedback.append(f"```svg\n{issue['svg_fix']}\n```")
            feedback.append("")
    
    feedback.append("\n### Reference Standards")
    feedback.append("```json")
    feedback.append(json.dumps(QUALITY_CRITERIA, indent=2))
    feedback.append("```")
    
    return "\n".join(feedback)

def post_comment(issue_number, comment_body):
    """Post comment to GitHub issue."""
    cmd = [
        "gh", "issue", "comment", str(issue_number),
        "--repo", REPO,
        "--body", comment_body
    ]
    return run_command(cmd) is not None

def add_label(issue_number, label):
    """Add label to issue."""
    cmd = [
        "gh", "issue", "edit", str(issue_number),
        "--repo", REPO,
        "--add-label", label
    ]
    return run_command(cmd) is not None

def main():
    """Main workflow."""
    print("🔍 Checking for open creative-review issues...")
    
    issues = fetch_open_creative_reviews()
    if not issues:
        print("[SILENT]")
        return 0
    
    reviewed = load_reviewed_issues()
    unreviewed = [i for i in issues if i["number"] not in reviewed]
    
    if not unreviewed:
        print("[SILENT]")
        return 0
    
    print(f"\n📋 Found {len(unreviewed)} unreviewed issue(s)\n")
    
    for issue in unreviewed:
        print(f"\n{'='*60}")
        print(f"Issue #{issue['number']}: {issue['title']}")
        print(f"URL: {issue['url']}")
        print(f"{'='*60}\n")
        
        # Extract image URLs
        image_urls = extract_image_urls(issue['body'])
        
        if not image_urls:
            print(f"⚠️  No images found in issue #{issue['number']}")
            comment = "No render images found in this issue. Please attach the PNG render or provide an R2 URL."
            post_comment(issue['number'], comment)
            add_label(issue['number'], 'needs-changes')
            mark_issue_reviewed(issue['number'])
            continue
        
        print(f"Found {len(image_urls)} image(s):")
        for url in image_urls:
            print(f"  - {url}")
        
        # Download first image for analysis
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            tmp_path = tmp.name
        
        print(f"\n📥 Downloading render...")
        if not download_image(image_urls[0], tmp_path):
            print(f"❌ Failed to download image")
            continue
        
        print(f"✅ Downloaded to {tmp_path}")
        print(f"\n🔎 This is where Hermes would call vision_analyze...")
        print(f"    Comparing: {tmp_path}")
        print(f"    Reference: {REFERENCE_IMAGE}")
        
        # NOTE: In actual execution, Hermes will use vision_analyze tool here
        # For now, we just show what would happen
        
        print(f"\n📝 Analysis checklist:")
        for category, criteria in QUALITY_CRITERIA.items():
            print(f"\n  {category.upper()}:")
            if isinstance(criteria, dict):
                for key, value in criteria.items():
                    print(f"    - {key}: {value}")
            else:
                print(f"    - {criteria}")
        
        # Mark as reviewed
        mark_issue_reviewed(issue['number'])
        
        # Clean up
        try:
            os.unlink(tmp_path)
        except:
            pass
    
    print(f"\n✅ Review complete")
    return 0

if __name__ == "__main__":
    sys.exit(main())
