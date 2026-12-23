#!/usr/bin/env bash
# Publish a verified firmware bundle as a permanent GitHub release.
# usage: publish_release.sh <bundle-dir> <tag> <commit>
set -euo pipefail
bundle=$1 tag=$2 commit=$3

(cd "$bundle" && sha256sum --check --strict SHA256SUMS)
if gh release view "$tag" >/dev/null 2>&1; then
  echo "release $tag already exists; leaving it unchanged"
  exit 0
fi

notes=$(mktemp)
trap 'rm -f "$notes"' EXIT
cat >"$notes" <<EOF
Firmware built from \`$commit\`.

1. Download both UF2 files and \`SHA256SUMS\`, then run \`sha256sum -c --ignore-missing SHA256SUMS\`.
2. Flash \`raw_hid_adapter-glove80_lh-zmk.uf2\` to the **left** half.
3. Flash \`glove80_rh-zmk.uf2\` to the **right** half.

To roll back, flash both files from an older release. Hardware testing is not part of the build.
EOF
# Create the tag and all files in one step, so a partial upload never becomes a release.
gh release create "$tag" "$bundle"/* --target "$commit" --title "Firmware ${tag#fw-} (${commit:0:7})" --notes-file "$notes"
