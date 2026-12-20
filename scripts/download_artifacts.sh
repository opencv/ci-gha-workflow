#!/bin/bash

set -e

REPO="opencv/ci-gha-workflow"
DEST_DIR="/home/www/site/webapps/docs/test"
TMP_DIR="/tmp/artifacts"
TOKEN="_insert_your_key"

PUBLISHER="$(dirname "${BASH_SOURCE[0]}")/docs-ads/publish.py"
mkdir -p "$TMP_DIR" "$DEST_DIR"
work=$(mktemp -d "$TMP_DIR/nightly.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT

echo "[*] Fetching artifacts list..."
curl -fsS -H "Authorization: token $TOKEN" \
    "https://api.github.com/repos/$REPO/actions/artifacts" > "$work/artifacts.json"

features=()
if [[ "${OPENCV_DOCS_ANALYTICS:-0}" == 1 ]]; then
    features+=(--analytics)
fi
if [[ "${OPENCV_DOCS_ADS:-0}" == 1 ]]; then
    features+=(--ads)
fi

# Called in a conditional, so errors must be handled explicitly even with set -e.
publish_branch() {
    local branch="$1" name="opencv-docs-$1" artifact_id
    artifact_id=$(python3 -c '
import json, sys
matches = (a for a in json.load(sys.stdin)["artifacts"]
           if a["name"] == sys.argv[1] and not a.get("expired"))
latest = max(matches, key=lambda a: a["created_at"], default=None)
if latest is None:
    sys.exit("No valid artifact found for " + sys.argv[1])
print(latest["id"])
' "$name" < "$work/artifacts.json") || return 1

    echo "[*] Downloading $name (ID: $artifact_id)"
    curl -fsSL -H "Authorization: token $TOKEN" -o "$work/$name.zip" \
        "https://api.github.com/repos/$REPO/actions/artifacts/$artifact_id/zip" || return 1

    python3 "$PUBLISHER" "${features[@]}" "$work/$name.zip" "$DEST_DIR/$branch"
}

failed=()
for branch in 4.x 5.x; do
    if ! publish_branch "$branch"; then
        failed+=("$branch")
    fi
done

if (( ${#failed[@]} )); then
    echo "[!] Failed to publish: ${failed[*]}" >&2
    exit 1
fi
echo "[✔] Done."
