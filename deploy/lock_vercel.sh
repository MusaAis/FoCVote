#!/usr/bin/env bash
# Writes a vercel.json that sends a secret header. Usage: bash deploy/lock_vercel.sh
set -euo pipefail
F=deploy/vercel/vercel.json
HOST=$(grep -oE "[0-9-]+\.sslip\.io" "$F" | head -1)
cat > "$F" <<JSON
{
  "routes": [{
    "src": "/(.*)",
    "dest": "https://$HOST/\$1",
    "transforms": [{
      "type": "request.headers", "op": "set", "target": { "key": "x-origin-secret" },
      "args": "\$ORIGIN_SECRET", "env": ["ORIGIN_SECRET"]
    }]
  }]
}
JSON
S=$(openssl rand -hex 32)
echo "1. In Vercel, add the environment variable ORIGIN_SECRET = $S"
echo "2. Redeploy the Vercel project with the new $F"
echo "3. Only then run here:  echo ORIGIN_SECRET=$S >> .env && sudo systemctl restart focvote"
