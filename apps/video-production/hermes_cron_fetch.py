#!/usr/bin/env python3
"""Fetch creative-review issues for Hermes cron job"""
import subprocess
import json
import sys

try:
    result = subprocess.run(
        ['gh', 'issue', 'list',
         '--repo', 'akarplatinum/reroute-video-production',
         '--label', 'creative-review',
         '--state', 'open',
         '--json', 'number,title,body,url,labels',
         '--limit', '50'],
        capture_output=True,
        text=True,
        check=True,
        timeout=30
    )
    
    if result.stdout:
        issues = json.loads(result.stdout)
        print(json.dumps(issues, indent=2))
    else:
        print("[]")
        
except subprocess.CalledProcessError as e:
    print(json.dumps({"error": f"gh CLI failed: {e.stderr}"}), file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(json.dumps({"error": str(e)}), file=sys.stderr)
    sys.exit(1)
