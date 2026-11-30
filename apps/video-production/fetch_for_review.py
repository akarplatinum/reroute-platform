#!/usr/bin/env python3
"""
Simple wrapper to fetch issues - delegates to muse_review.py logic
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, '/home/sean/reroute-video-production')

from muse_review import MuseReviewer

def main():
    reviewer = MuseReviewer()
    unreviewed = reviewer.get_unreviewed()
    
    if not unreviewed:
        print("[SILENT]")
        sys.exit(0)
    
    # Output issue data for Hermes to process
    import json
    for issue in unreviewed:
        print(f"\n{'='*80}")
        print(f"Issue #{issue['number']}: {issue['title']}")
        print(f"URL: {issue['url']}")
        print(f"{'='*80}\n")
        print(f"Body:\n{issue.get('body', 'No body')}\n")
        print(f"Image URLs found: {len(issue.get('image_urls', []))}")
        for i, url in enumerate(issue.get('image_urls', []), 1):
            print(f"  {i}. {url}")
        print()

if __name__ == "__main__":
    main()
