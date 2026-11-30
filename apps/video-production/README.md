# ReRoute Video Production - Multi-Agent Coordination

**GitHub Issues** for coordination + **Cloudflare R2** for file storage

## Agents

### Muse (Creative Director)
- Watches issues labeled `creative-review`
- Reviews renders against Kurzgesagt quality standards
- Provides detailed feedback in comments
- Approves or requests changes

### Default (Technical Execution)
- Watches issues labeled `implement`
- Implements SVG/rendering changes
- Uploads new renders to R2
- Replies with updated asset URLs

## Workflow

### On Mobile (Sean)
1. Open GitHub app
2. Create issue: "Creative Review"
3. Upload render via R2 helper or attach small preview
4. Paste R2 URL in issue body
5. Submit → Muse reviews within 5 min

### Muse Agent (Every 5min)
1. Checks for new `creative-review` issues
2. Downloads render from R2
3. Analyzes vs HiggsField reference
4. Comments with detailed feedback
5. Labels: `approved` or `needs-changes`

### Default Agent (Every 5min)
1. Checks for new `implement` issues
2. Reads Muse's feedback
3. Updates SVG/scripts
4. Renders at 4x quality (5120x2880 → 1280x720)
5. Uploads to R2
6. Comments with new URL
7. Labels: `ready-for-review`

## R2 Structure
```
reroute-video/
├── scene1_v1.png
├── scene1_v2.png (after Muse feedback)
├── scene1_FINAL.png
├── scene1_FINAL_video.mp4
├── scene2_v1.png
└── ...
```

## Quick Commands

```bash
# Upload render to R2
./upload-to-r2.sh ~/Downloads/scene1_STUDIO_720p.png

# Create creative review issue (from CLI)
gh issue create --repo reroute-video-production \
  --title "Review Scene 1: Supply Chain" \
  --label "creative-review,muse" \
  --body "R2 URL: https://pub-....r2.dev/reroute-video/scene1_v1.png"

# Watch agent activity
gh issue list --repo reroute-video-production --label creative-review
```

