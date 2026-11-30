#!/usr/bin/env python3
"""
Hermes Issue Fetcher - Gets unreviewed issues with downloaded images
"""
import json
import sys
import os

sys.path.insert(0, '/home/sean/reroute-video-production')
from muse_review import MuseReviewer

def main():
    reviewer = MuseReviewer()
    unreviewed = reviewer.get_unreviewed()
    
    if not unreviewed:
        print(json.dumps({"status": "none", "issues": []}))
        sys.exit(0)
    
    results = []
    for issue in unreviewed:
        issue_info = {
            "number": issue['number'],
            "title": issue['title'],
            "url": issue['url'],
            "body": issue.get('body', ''),
            "image_urls": issue.get('image_urls', []),
            "downloaded": []
        }
        
        # Download each image
        for url in issue.get('image_urls', []):
            try:
                local_path = reviewer.download_image(url)
                if local_path and os.path.exists(local_path):
                    issue_info['downloaded'].append({
                        'url': url,
                        'path': local_path
                    })
            except Exception as e:
                pass
        
        results.append(issue_info)
    
    print(json.dumps({"status": "found", "issues": results}, indent=2))

if __name__ == "__main__":
    main()
