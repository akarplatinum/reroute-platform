#!/usr/bin/env python3
"""
Fetch and prepare creative review issues for Hermes to analyze
"""
import json
import subprocess
import sys

REPO = "akarplatinum/reroute-video-production"

try:
    # Fetch open creative-review issues
    result = subprocess.run(
        [
            "gh", "issue", "list",
            "--repo", REPO,
            "--label", "creative-review",
            "--state", "open",
            "--json", "number,title,body,url,labels",
            "--limit", "50"
        ],
        capture_output=True,
        text=True,
        check=True
    )
    
    issues = json.loads(result.stdout) if result.stdout.strip() else []
    
    if not issues:
        print(json.dumps({"status": "no_issues", "signal": "[SILENT]"}))
        sys.exit(0)
    
    # Output issues for processing
    print(json.dumps({
        "status": "found_issues",
        "count": len(issues),
        "issues": issues
    }, indent=2))
    
except subprocess.CalledProcessError as e:
    print(json.dumps({
        "status": "error",
        "message": f"gh CLI failed: {e.stderr}"
    }), file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(json.dumps({
        "status": "error",
        "message": str(e)
    }), file=sys.stderr)
    sys.exit(1)
