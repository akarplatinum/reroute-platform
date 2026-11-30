#!/bin/bash
set -e

# Check for open creative-review issues
gh issue list \
  --repo akarplatinum/reroute-video-production \
  --label creative-review \
  --state open \
  --json number,title,body,url,labels \
  --jq '.'
