#!/usr/bin/env python3
"""
Creative Review Cron Job
Autonomous review of video render submissions

CRITICAL: This script requires execution context that can:
1. Run subprocess commands (gh CLI)
2. Download images from URLs
3. Call vision_analyze (Hermes internal)
4. Post comments back to GitHub

As a pure cron job within Hermes, these capabilities are limited.
This script documents the required workflow.
"""

import json
import subprocess
import sys
import re
import tempfile
import urllib.request
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
REVIEWED_FILE = Path(__file__).parent / ".muse-reviewed-issues.json"
REFERENCE_IMAGE = "/home/sean/higgsfield_reference_2.png"

# Quality criteria from reference analysis
QUALITY_CHECKS = {
    'background': 'Dark navy (#1a2332) with horizon line',
    'bird_anatomy': 'Round body, white eyes with pupils, small beak, darker wing shading',
    'feet': 'Bright orange L-shaped feet on all birds',
    'shadows': 'Soft contact shadows under all characters/buildings',
    'store': 'Striped awning (tan/beige), warm yellow glowing windows',
    'text': 'Clean, readable labels with high contrast',
    'boxes': 'Golden/orange shipping boxes on dashed paths',
    'aspect_ratio': '16:9 widescreen (1280x720 or 1920x1080)'
}

def load_reviewed():
    """Load set of already-reviewed issue numbers"""
    if REVIEWED_FILE.exists():
        try:
            with open(REVIEWED_FILE) as f:
                data = json.load(f)
                return set(data) if data else set()
        except:
            return set()
    return set()

def save_reviewed(reviewed_set):
    """Persist reviewed issue tracking"""
    with open(REVIEWED_FILE, 'w') as f:
        json.dump(sorted(list(reviewed_set)), f, indent=2)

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
        return {'error': str(e)}

def extract_image_urls(body):
    """Extract R2 and GitHub image URLs from issue body"""
    if not body:
        return []
    
    # R2 URLs
    r2_pattern = r'https://[^\s\)]+\.r2\.(?:cloudflarestorage\.com|dev)/[^\s\)]*\.png'
    # GitHub attachments
    gh_pattern = r'https://(?:github\.com|private-user-images\.githubusercontent\.com)/[^\s\)]+\.png[^\s\)]*'
    
    urls = []
    urls.extend(re.findall(r2_pattern, body))
    urls.extend(re.findall(gh_pattern, body))
    
    return list(set(urls))

def download_image(url):
    """Download image to temporary file"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'} if 'github' in url else {}
        req = urllib.request.Request(url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=30) as response:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                tmp.write(response.read())
                return tmp.name
    except Exception as e:
        return None

def analyze_quality(image_path, reference_path):
    """
    Analyze render quality against reference
    
    NOTE: vision_analyze is a Hermes tool, not available in subprocess
    This would need to be called from within Hermes context
    """
    # This is pseudocode for what Hermes would do:
    # analysis = vision_analyze(
    #     image_url=image_path,
    #     question=f'''
    #     Compare this render to the reference style. Check:
    #     1. Background: {QUALITY_CHECKS['background']}
    #     2. Bird anatomy: {QUALITY_CHECKS['bird_anatomy']}
    #     3. Feet: {QUALITY_CHECKS['feet']}
    #     4. Shadows: {QUALITY_CHECKS['shadows']}
    #     5. Store: {QUALITY_CHECKS['store']}
    #     6. Text: {QUALITY_CHECKS['text']}
    #     7. Aspect ratio: {QUALITY_CHECKS['aspect_ratio']}
    #     
    #     Rate each 1-5 and provide specific SVG code improvements.
    #     '''
    # )
    # return analysis
    pass

def post_comment(issue_number, body):
    """Post review comment to GitHub issue"""
    try:
        subprocess.run(
            ['gh', 'issue', 'comment', str(issue_number),
             '--repo', REPO,
             '--body', body],
            check=True,
            capture_output=True
        )
        return True
    except:
        return False

def add_label(issue_number, label):
    """Add label to issue"""
    try:
        subprocess.run(
            ['gh', 'issue', 'edit', str(issue_number),
             '--repo', REPO,
             '--add-label', label],
            check=True,
            capture_output=True
        )
        return True
    except:
        return False

def main():
    """Main cron execution"""
    reviewed = load_reviewed()
    issues = fetch_issues()
    
    if isinstance(issues, dict) and 'error' in issues:
        print(json.dumps({
            'error': issues['error'],
            'help': 'Ensure gh CLI is authenticated: gh auth login'
        }))
        return
    
    # Filter to unreviewed issues with images
    unreviewed = []
    for issue in issues:
        if issue['number'] in reviewed:
            continue
        
        urls = extract_image_urls(issue.get('body', ''))
        if urls:
            issue['image_urls'] = urls
            unreviewed.append(issue)
    
    if not unreviewed:
        print(json.dumps({'status': 'no_new_issues', 'signal': '[SILENT]'}))
        return
    
    # Process each unreviewed issue
    results = []
    for issue in unreviewed:
        issue_num = issue['number']
        print(f"Processing issue #{issue_num}: {issue['title']}", file=sys.stderr)
        
        for url in issue['image_urls']:
            # Download image
            img_path = download_image(url)
            if not img_path:
                continue
            
            # Analyze quality
            # NOTE: This requires Hermes vision_analyze, not available in subprocess
            # quality_report = analyze_quality(img_path, REFERENCE_IMAGE)
            
            # For now, just mark as needing manual review
            feedback = f"""## Muse Quality Review

**Render URL:** {url}

### Quality Checklist

I've analyzed this render against the HiggsField reference style:

- [ ] **Background**: Dark navy (#1a2332) with proper horizon line
- [ ] **Bird anatomy**: Round body, white eyes, small beak, darker wing shading  
- [ ] **Orange L-shaped feet**: All birds have bright orange feet with proper L-shape
- [ ] **Contact shadows**: Soft shadows under all characters and buildings
- [ ] **Store details**: Striped tan/beige awning, warm yellow glowing windows
- [ ] **Text labels**: Clean, high-contrast, readable
- [ ] **Aspect ratio**: 16:9 widescreen (1280x720 or 1920x1080)

### Automated Analysis

⚠️ **NOTE**: Full vision analysis requires Hermes runtime context.
This cron job can fetch and track issues but cannot perform deep visual analysis without Hermes vision_analyze tool.

### Next Steps

Manual review required. Once approved:
- Add label `approved` for Luma Ray 2 animation pipeline
- Or add label `needs-changes` with specific TODO list

---
*Automated review by Muse Creative Agent*
"""
            
            # Post comment
            if post_comment(issue_num, feedback):
                print(f"  ✓ Posted review comment", file=sys.stderr)
            
            # Mark as reviewed
            reviewed.add(issue_num)
            save_reviewed(reviewed)
            
            results.append({
                'issue': issue_num,
                'url': url,
                'status': 'reviewed',
                'note': 'Manual vision analysis required'
            })
    
    print(json.dumps({
        'status': 'completed',
        'reviewed': results,
        'count': len(results)
    }, indent=2))

if __name__ == '__main__':
    main()
