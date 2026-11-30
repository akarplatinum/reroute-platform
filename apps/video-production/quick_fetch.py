#!/usr/bin/env python3
"""Quick issue check for Hermes cron"""
import subprocess
import json
import sys

try:
    result = subprocess.run(
        ['gh', 'issue', 'list',
         '--repo', 'akarplatinum/reroute-video-production',
         '--label', 'creative-review',
         '--state', 'open',
         '--json', 'number,title,body,url',
         '--limit', '50'],
        capture_output=True,
        text=True,
        check=True,
        timeout=30
    )
    
    if result.stdout:
        issues = json.loads(result.stdout)
        # Load reviewed tracker
        try:
            with open('/home/sean/reroute-video-production/.muse-reviewed-issues.json') as f:
                reviewed = set(json.load(f))
        except:
            reviewed = set()
        
        # Filter unreviewed
        unreviewed = [i for i in issues if i['number'] not in reviewed]
        
        if unreviewed:
            print(json.dumps({"issues": unreviewed}, indent=2))
        else:
            print(json.dumps({"issues": []}))
    else:
        print(json.dumps({"issues": []}))
        
except Exception as e:
    print(json.dumps({"error": str(e)}), file=sys.stderr)
    sys.exit(1)
