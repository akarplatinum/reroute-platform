#!/usr/bin/env python3
"""
Hermes Muse Review Runner
Designed to be called from Hermes cron context where vision_analyze is available
"""
import json
import sys
import tempfile
from pathlib import Path

# Import the existing reviewer module
sys.path.insert(0, '/home/sean/reroute-video-production')
from muse_review import MuseReviewer

def main():
    """Fetch unreviewed issues and output for Hermes processing"""
    reviewer = MuseReviewer()
    unreviewed = reviewer.get_unreviewed()
    
    if not unreviewed:
        print("[SILENT]")
        sys.exit(0)
    
    # Output structured data for Hermes to process
    output = {
        "status": "unreviewed_found",
        "count": len(unreviewed),
        "issues": []
    }
    
    for issue in unreviewed:
        issue_data = {
            "number": issue['number'],
            "title": issue['title'],
            "url": issue['url'],
            "body": issue.get('body', ''),
            "image_urls": issue.get('image_urls', [])
        }
        output["issues"].append(issue_data)
        
        # Download images for Hermes vision_analyze
        for url in issue.get('image_urls', []):
            img_path = reviewer.download_image(url)
            if img_path:
                issue_data.setdefault('downloaded_images', []).append({
                    'url': url,
                    'local_path': img_path
                })
    
    print(json.dumps(output, indent=2))

if __name__ == "__main__":
    main()
