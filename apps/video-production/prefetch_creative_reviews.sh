#!/bin/bash
# Prefetch GitHub creative-review issues for Hermes cron
# Run this BEFORE hermes cron run creative-review

set -e

REPO="akarplatinum/reroute-video-production"
MANIFEST="/tmp/creative_review_manifest.json"
IMG_DIR="/tmp/creative_review_images"
TRACKER="$HOME/.hermes/profiles/default/cron/creative_review_tracker.json"

echo "[$(date +%Y-%m-%dT%H:%M:%S)] Starting creative review prefetch"

# Ensure gh CLI is authenticated
if ! gh auth status &>/dev/null; then
    echo "ERROR: gh CLI not authenticated"
    exit 1
fi

# Fetch issues
echo "Fetching issues from $REPO..."
issues=$(gh issue list \
    --repo "$REPO" \
    --label "creative-review" \
    --state "open" \
    --json "number,title,body,url" \
    --limit 50)

issue_count=$(echo "$issues" | jq 'length')
echo "Found $issue_count open issues"

if [ "$issue_count" -eq 0 ]; then
    echo "{\"issues\": [], \"fetched_at\": \"$(date -Iseconds)\", \"message\": \"No open creative-review issues\"}" > "$MANIFEST"
    echo "[SILENT] No issues to fetch"
    exit 0
fi

# Load reviewed tracker
if [ -f "$TRACKER" ]; then
    reviewed=$(jq -r '.reviewed[]?' "$TRACKER" 2>/dev/null || echo "")
else
    reviewed=""
    mkdir -p "$(dirname "$TRACKER")"
    echo '{"reviewed": [], "last_updated": null}' > "$TRACKER"
fi

# Filter unreviewed issues
unreviewed=$(echo "$issues" | jq --argjson reviewed "$(echo "$reviewed" | jq -R . | jq -s .)" '
    [.[] | select(.number as $n | $reviewed | index($n | tostring) | not)]
')

unreviewed_count=$(echo "$unreviewed" | jq 'length')
echo "Unreviewed issues: $unreviewed_count"

if [ "$unreviewed_count" -eq 0 ]; then
    echo "{\"issues\": [], \"fetched_at\": \"$(date -Iseconds)\", \"message\": \"All issues already reviewed\"}" > "$MANIFEST"
    echo "[SILENT] All issues reviewed"
    exit 0
fi

# Download images
mkdir -p "$IMG_DIR"
echo "$unreviewed" | jq -c '.[]' | while read -r issue; do
    number=$(echo "$issue" | jq -r '.number')
    body=$(echo "$issue" | jq -r '.body // ""')
    
    # Extract image URL (R2, GitHub uploads, or markdown)
    img_url=$(echo "$body" | grep -oP 'https://pub-[a-f0-9]+\.r2\.dev/[^\s)]+\.png' | head -1)
    if [ -z "$img_url" ]; then
        img_url=$(echo "$body" | grep -oP 'https://github\.com/[^\s)]+/assets/[^\s)]+\.png' | head -1)
    fi
    if [ -z "$img_url" ]; then
        img_url=$(echo "$body" | grep -oP '!\[.*?\]\(\K[^)]+\.png' | head -1)
    fi
    
    if [ -n "$img_url" ]; then
        echo "  Issue #$number: Downloading image..."
        curl -sL -o "$IMG_DIR/issue_${number}.png" "$img_url" && echo "    ✓ Downloaded" || echo "    ✗ Failed"
    else
        echo "  Issue #$number: No image URL found"
    fi
done

# Write manifest
echo "$unreviewed" | jq --arg fetched "$(date -Iseconds)" --arg img_dir "$IMG_DIR" '{
    issues: .,
    fetched_at: $fetched,
    image_dir: $img_dir,
    reference_image: ($ENV.HOME + "/higgsfield_reference_2.png")
}' > "$MANIFEST"

echo "✓ Manifest written to $MANIFEST"
echo "✓ Prefetch complete - ready for Hermes cron"
