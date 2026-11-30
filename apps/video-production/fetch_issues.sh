#!/bin/bash
# Fetch open creative-review issues from GitHub

cd /home/sean/reroute-video-production

gh issue list \
  --repo akarplatinum/reroute-video-production \
  --label "creative-review" \
  --state open \
  --json number,title,body,url,labels \
  --limit 50
