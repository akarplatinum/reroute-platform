#!/usr/bin/env python3
"""
Muse Review Processor - Hermes Side
Reads manifest from prefetch script and processes reviews using vision_analyze tool

This should be called from Hermes as a helper to get structured data.
The actual vision_analyze calls happen in the Hermes cron context.
"""
import json
import sys
from pathlib import Path

MANIFEST_PATH = Path("/tmp/creative_review_manifest.json")
MEMORY_FILE = Path.home() / ".hermes/profiles/default/memories/github_issues_reviewed.json"

def load_manifest():
    """Load the manifest created by prefetch script"""
    if not MANIFEST_PATH.exists():
        return {
            'error': 'no_manifest',
            'message': 'Manifest not found. Run muse_prefetch_and_download.py first',
            'expected_path': str(MANIFEST_PATH)
        }
    
    try:
        return json.loads(MANIFEST_PATH.read_text())
    except Exception as e:
        return {
            'error': 'invalid_manifest',
            'message': str(e)
        }

def load_reviewed_issues():
    """Load already reviewed issue numbers"""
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
    """Mark issue as reviewed"""
    reviewed = load_reviewed_issues()
    reviewed.add(issue_number)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(json.dumps(sorted(list(reviewed)), indent=2))

def main():
    """Output structured data for Hermes to process"""
    manifest = load_manifest()
    
    if 'error' in manifest:
        print(json.dumps(manifest), file=sys.stderr)
        return 1
    
    if manifest.get('status') == 'silent':
        print(json.dumps(manifest))
        return 0
    
    # Add reviewed status to each issue
    reviewed = load_reviewed_issues()
    for issue in manifest.get('issues', []):
        issue['already_reviewed'] = issue['issue_number'] in reviewed
    
    # Output full manifest for Hermes
    print(json.dumps(manifest, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
