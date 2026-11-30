#!/usr/bin/env python3
"""Quick test to see if gh works and what issues exist"""
import subprocess
import json

result = subprocess.run(
    ["gh", "issue", "list", 
     "--repo", "akarplatinum/reroute-video-production",
     "--label", "creative-review",
     "--state", "open",
     "--json", "number,title,body,url",
     "--limit", "10"],
    capture_output=True,
    text=True
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)

if result.returncode == 0 and result.stdout.strip():
    issues = json.loads(result.stdout)
    print(f"\nFound {len(issues)} issues")
    for issue in issues:
        print(f"  #{issue['number']}: {issue['title']}")
