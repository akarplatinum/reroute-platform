# Creative Review Cron - Prefetch Required

**Date:** Tuesday, November 17, 2026  
**Status:** ⚠️ BLOCKED - No prefetched data available

## Issue

The creative review cron job requires a pre-fetch script to run FIRST (with gh CLI access in user context) to download issue data and images. The cron environment cannot:

- Execute `gh` CLI commands (requires auth + subprocess)
- Make authenticated GitHub API calls (no token in cron context)  
- Download images from URLs directly

## Required Setup

**Step 1:** Run the prefetch script manually OR add it to crontab:

```bash
# Manual run (do this first to test):
python3 ~/reroute-video-production/prefetch_creative_reviews.py

# OR add to crontab (5 min before Hermes cron):
*/30 * * * * /usr/bin/python3 /home/sean/reroute-video-production/prefetch_creative_reviews.py
*/30 * * * * hermes cron run creative-review
```

**Step 2:** Verify the prefetch creates these files:

- `/tmp/creative_review_manifest.json` - Issue metadata + image paths
- `/tmp/creative_review_images/issue_N.png` - Downloaded renders

**Step 3:** Then the Hermes cron can run and will:

1. Read `/tmp/creative_review_manifest.json`
2. Load each downloaded image
3. Compare against `/home/sean/higgsfield_reference_2.png`
4. Write detailed feedback comments to GitHub issues
5. Add labels: `approved` or `needs-changes`
6. Track reviewed issues in memory

## Current State

Checked locations (all empty/not found):
- ❌ `/tmp/creative_review_manifest.json` - not found
- ❌ `/tmp/creative_review_issues.json` - not found  
- ❌ `/tmp/creative_review_images/` - directory doesn't exist
- ✅ Reference image exists: `/home/sean/higgsfield_reference_2.png`
- ✅ Memory file ready: `~/.hermes/profiles/default/memories/creative_review_state.json`
- ✅ Review criteria loaded from AGENTS.md

## Alternative: Manual Trigger

If you want to run the full review right now:

```bash
cd ~/reroute-video-production

# Option 1: Run prefetch, then let Hermes cron handle the rest
python3 prefetch_creative_reviews.py
hermes cron run creative-review

# Option 2: Run complete standalone script (not recommended - less visibility)
python3 cron_review_now.py | jq .
```

## Next Steps

1. **Authenticate gh CLI:** `gh auth login` (if not already done)
2. **Run prefetch script once manually** to verify it works
3. **Add prefetch to crontab** if you want fully autonomous reviews
4. **Re-run this cron job** after prefetch completes

---

**For debugging:** Check `/tmp/creative_review_prefetch.log` for prefetch history.
