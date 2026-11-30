#!/usr/bin/env python3
"""
Muse Agent - Creative Review Automation
Runs as cron job to review video render submissions
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO = "akarplatinum/reroute-video-production"
REVIEWED_FILE = Path(__file__).parent / ".muse-reviewed-issues.json"
REFERENCE_IMAGE = "/home/sean/higgsfield_reference_2.png"

class MuseReviewer:
    def __init__(self):
        self.reviewed = self.load_reviewed()
        
    def load_reviewed(self):
        """Load set of reviewed issue numbers"""
        if REVIEWED_FILE.exists():
            try:
                with open(REVIEWED_FILE) as f:
                    data = json.load(f)
                    return set(data) if data else set()
            except:
                return set()
        return set()
    
    def save_reviewed(self):
        """Save reviewed issue numbers"""
        with open(REVIEWED_FILE, 'w') as f:
            json.dump(sorted(list(self.reviewed)), f, indent=2)
            f.write('\n')
    
    def gh(self, *args):
        """Execute gh CLI command"""
        result = subprocess.run(
            ["gh"] + list(args),
            capture_output=True,
            text=True,
            check=False
        )
        if result.returncode != 0:
            raise Exception(f"gh failed: {result.stderr}")
        return result.stdout.strip()
    
    def fetch_issues(self):
        """Fetch open creative-review issues"""
        output = self.gh(
            "issue", "list",
            "--repo", REPO,
            "--label", "creative-review",
            "--state", "open",
            "--json", "number,title,body,url",
            "--limit", "50"
        )
        return json.loads(output) if output else []
    
    def extract_urls(self, body):
        """Extract R2 URLs and image attachments from issue body"""
        if not body:
            return []
        
        import re
        # R2 URLs
        r2_pattern = r'https://[^\s\)]+\.r2\.(?:cloudflarestorage\.com|dev)/[^\s\)]*\.png'
        # GitHub attachments
        gh_pattern = r'https://(?:github\.com|private-user-images\.githubusercontent\.com)/[^\s\)]+\.png[^\s\)]*'
        
        urls = []
        urls.extend(re.findall(r2_pattern, body))
        urls.extend(re.findall(gh_pattern, body))
        
        return list(set(urls))
    
    def download_image(self, url):
        """Download image to temp file"""
        try:
            # Handle GitHub private image URLs
            if 'githubusercontent.com' in url or 'github.com' in url:
                req = urllib.request.Request(url, headers={
                    'User-Agent': 'Mozilla/5.0'
                })
            else:
                req = urllib.request.Request(url)
            
            with urllib.request.urlopen(req, timeout=30) as response:
                with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                    tmp.write(response.read())
                    return tmp.name
        except Exception as e:
            return None
    
    def comment(self, issue_number, body):
        """Post comment to issue"""
        self.gh("issue", "comment", str(issue_number), "--repo", REPO, "--body", body)
    
    def add_label(self, issue_number, label):
        """Add label to issue"""
        self.gh("issue", "edit", str(issue_number), "--repo", REPO, "--add-label", label)
    
    def mark_reviewed(self, issue_number):
        """Mark issue as reviewed"""
        self.reviewed.add(issue_number)
        self.save_reviewed()
    
    def get_unreviewed(self):
        """Get unreviewed issues with image URLs"""
        issues = self.fetch_issues()
        unreviewed = []
        
        for issue in issues:
            if issue['number'] in self.reviewed:
                continue
            
            urls = self.extract_urls(issue.get('body', ''))
            if urls:  # Only include if has images
                issue['image_urls'] = urls
                unreviewed.append(issue)
        
        return unreviewed

def main():
    """Entry point for cron execution"""
    reviewer = MuseReviewer()
    unreviewed = reviewer.get_unreviewed()
    
    if not unreviewed:
        # No new issues - silent exit for cron
        print(json.dumps({"status": "no_new_issues", "signal": "[SILENT]"}))
        return
    
    # Return data for Hermes to process
    print(json.dumps({
        "status": "found_unreviewed",
        "count": len(unreviewed),
        "issues": unreviewed
    }, indent=2))

if __name__ == "__main__":
    main()
