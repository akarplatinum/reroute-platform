#!/usr/bin/env python3
"""
Fetch GitHub issues for creative review via gh CLI.
Output is JSON to stdout for Hermes to process.
"""
import subprocess
import json
import sys

try:
    result = subprocess.run(
        ['gh', 'api', '/repos/akarplatinum/reroute-video-production/issues',
         '-f', 'state=open', '-f', 'labels=creative-review', '-f', 'per_page=100'],
        capture_output=True,
        text=True,
        check=True
    )
    
    issues = json.loads(result.stdout)
    # Filter out PRs
    issues = [i for i in issues if 'pull_request' not in i]
    
    # Output simplified structure
    output = []
    for issue in issues:
        output.append({
            'number': issue['number'],
            'title': issue['title'],
            'body': issue['body'],
            'url': issue['html_url'],
            'created_at': issue['created_at'],
            'user': issue['user']['login']
        })
    
    print(json.dumps(output, indent=2))
    sys.exit(0)
    
except subprocess.CalledProcessError as e:
    print(f"ERROR: {e.stderr}", file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(f"ERROR: {str(e)}", file=sys.stderr)
    sys.exit(1)
