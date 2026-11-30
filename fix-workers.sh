#!/bin/bash
# Fix all worker database IDs

D1_ID="3ac24ca5-2eee-476d-8957-12e61206e96e"
ACCOUNT_ID="f610439492e5ada2a18e2ea988b5478e"

echo "Fixing worker configurations..."

# Fix all wrangler.toml files
for toml in workers/*/wrangler.toml; do
    if [ -f "$toml" ]; then
        echo "Fixing $toml..."
        sed -i "s/database_id = \"placeholder\"/database_id = \"$D1_ID\"/g" "$toml"
        sed -i "s/database_name = \"cerebro-discovery\"/database_name = \"cerebro-os\"/g" "$toml"
        
        # Ensure account_id is set
        if ! grep -q "account_id" "$toml"; then
            sed -i "5i account_id = \"$ACCOUNT_ID\"" "$toml"
        fi
    fi
done

echo "✓ All workers fixed"
