#!/usr/bin/env bash
# Upload file to Cloudflare R2 and return public URL

FILE="$1"
if [ -z "$FILE" ]; then
    echo "Usage: ./upload-to-r2.sh <file>"
    exit 1
fi

FILENAME=$(basename "$FILE")
BUCKET="reroute-video"

# Check for wrangler
if ! command -v wrangler &> /dev/null; then
    echo "❌ wrangler not found. Install with: npm install -g wrangler"
    exit 1
fi

echo "📤 Uploading $FILENAME to R2..."

# Upload using wrangler
wrangler r2 object put "$BUCKET/$FILENAME" --file="$FILE" --content-type="$(file -b --mime-type "$FILE")"

# Get public URL (assumes R2 bucket has public access configured)
ACCOUNT_ID=$(wrangler whoami | grep "Account ID" | awk '{print $3}')
PUBLIC_URL="https://pub-${ACCOUNT_ID}.r2.dev/$BUCKET/$FILENAME"

echo ""
echo "✅ Uploaded!"
echo "🔗 Public URL:"
echo "$PUBLIC_URL"
echo ""
echo "📋 Copy to clipboard:"
echo "$PUBLIC_URL" | pbcopy 2>/dev/null || echo "$PUBLIC_URL" | xclip -selection clipboard 2>/dev/null || true

