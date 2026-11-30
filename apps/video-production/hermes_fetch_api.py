#!/usr/bin/env python3
"""Fetch creative-review issues using GitHub API directly"""
import json
import urllib.request
import urllib.error
import sys
import os

def get_github_token():
    """Extract GitHub token from gh config"""
    try:
        with open(os.path.expanduser('~/.config/gh/hosts.yml'), 'r') as f:
            for line in f:
                if 'oauth_token:' in line:
                    # Extract token from line like "    oauth_token: gho_..."
                    token = line.split('oauth_token:')[1].strip()
                    return token
    except Exception as e:
        print(f"Error reading gh config: {e}", file=sys.stderr)
    return None

def fetch_issues(owner, repo, label, state='open'):
    """Fetch issues from GitHub API"""
    token = get_github_token()
    if not token:
        return {"error": "No GitHub token found"}
    
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"
    params = f"?labels={label}&state={state}&per_page=100"
    
    headers = {
        'Authorization': f'token {token}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28'
    }
    
    try:
        req = urllib.request.Request(url + params, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            # Filter out pull requests (GitHub API returns them in /issues)
            issues = [item for item in data if 'pull_request' not in item]
            return issues
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else 'No error body'
        return {"error": f"HTTP {e.code}: {error_body}"}
    except Exception as e:
        return {"error": str(e)}

if __name__ == '__main__':
    issues = fetch_issues('akarplatinum', 'reroute-video-production', 'creative-review')
    print(json.dumps(issues, indent=2))
