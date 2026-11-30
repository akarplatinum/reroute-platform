#!/usr/bin/env python3
"""
Hermes Cron Creative Review
Fetch issues via gh CLI, return data for Hermes to analyze
"""
import json
import subprocess
import sys
import re
import os
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
MEMORY_PATH = Path.home() / ".hermes/profiles/default/memories/github_creative_reviews.json"

def load_reviewed():
    """Load reviewed issue numbers"""
    if MEMORY_PATH.exists():
        try:
            with open(MEMORY_PATH) as f:
                data = json.load(f)
                return set(data.get("reviewed_issues", []))
        except:
            return set()
    return set()

def get_github_token():
    """Try to get GitHub token from various sources"""
    # Check environment
    if token := os.environ.get('GITHUB_TOKEN'):
        return token
    
    # Try .hermes/.env
    hermes_env = Path.home() / ".hermes" / ".env"
    if hermes_env.exists():
        try:
            with open(hermes_env) as f:
                for line in f:
                    if line.startswith('GITHUB_TOKEN='):
                        return line.split('=', 1)[1].strip().strip('"\'')
        except:
            pass
    
    return None

def fetch_issues():
    """Fetch open creative-review issues"""
    # Try gh CLI first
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
    except subprocess.CalledProcessError as e:
        # gh failed, try curl with token
        token = get_github_token()
        if not token:
            return {'error': f'gh CLI failed and no GITHUB_TOKEN available: {e.stderr}'}
        
        # Fallback to REST API
        try:
            import urllib.request
            url = f'https://api.github.com/repos/{REPO}/issues?labels=creative-review&state=open&per_page=50'
            req = urllib.request.Request(
                url,
                headers={'Authorization': f'token {token}', 'User-Agent': 'Hermes-Cron'}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                issues = json.loads(response.read().decode())
                # Filter out PRs (GitHub API returns PRs in /issues)
                return [i for i in issues if 'pull_request' not in i]
        except Exception as e2:
            return {'error': f'Both gh and API failed: {e.stderr}, {str(e2)}'}
    except Exception as e:
        return {'error': str(e)}

def extract_image_urls(body):
    """Extract all image URLs from issue body"""
    if not body:
        return []
    
    patterns = [
        r'https://[^\s\)]+\.r2\.(?:cloudflarestorage\.com|dev)/[^\s\)]*\.png[^\s\)]*',
        r'https://(?:github\.com|private-user-images\.githubusercontent\.com|user-images\.githubusercontent\.com)/[^\s\)]+\.(?:png|jpg|jpeg)[^\s\)]*',
    ]
    
    urls = []
    for pattern in patterns:
        urls.extend(re.findall(pattern, body, re.IGNORECASE))
    
    # Clean up URLs (remove trailing punctuation)
    urls = [url.rstrip(')>,.;') for url in urls]
    
    return list(set(urls))

def main():
    """Fetch and filter issues for Hermes"""
    reviewed = load_reviewed()
    issues = fetch_issues()
    
    if isinstance(issues, dict) and 'error' in issues:
        return {
            'error': issues['error'],
            'status': 'blocked'
        }
    
    if not issues:
        return {
            'status': 'silent',
            'message': 'No open creative-review issues found'
        }
    
    # Filter to unreviewed with images
    unreviewed = []
    for issue in issues:
        if issue['number'] in reviewed:
            continue
        
        urls = extract_image_urls(issue.get('body', ''))
        if urls:
            unreviewed.append({
                'number': issue['number'],
                'title': issue['title'],
                'body': issue['body'],
                'url': issue['url'],
                'image_urls': urls,
                'labels': [l['name'] for l in issue.get('labels', [])]
            })
    
    if not unreviewed:
        return {
            'status': 'silent',
            'message': f'All {len(issues)} issues already reviewed',
            'reviewed_count': len(reviewed)
        }
    
    return {
        'status': 'success',
        'unreviewed': unreviewed,
        'total_open': len(issues),
        'already_reviewed': len(reviewed)
    }

if __name__ == '__main__':
    result = main()
    print(json.dumps(result, indent=2))
