#!/usr/bin/env bash
set -euo pipefail

branch=refs/heads/codex/downloads
assets=$(cd "$1" && pwd -P)
repository=$(git rev-parse --absolute-git-dir)

previous=
existing=$(git ls-remote --refs origin "$branch")
if [[ -n "$existing" ]]; then
    git fetch --no-tags --depth=1 origin "$branch"
    previous=$(git rev-parse FETCH_HEAD)
fi

# Use an empty index so the published branch contains only generated downloads.
scratch=$(mktemp -d)
trap 'rm -f -- "$scratch/index" "$scratch/index.lock"; rmdir -- "$scratch"' EXIT
export GIT_INDEX_FILE="$scratch/index"
files=(SHA256SUMS)
while read -r _ filename; do
    files+=("$filename")
done < "$assets/SHA256SUMS"

git -C "$assets" --git-dir="$repository" --work-tree="$assets" \
    -c core.autocrlf=false add -f -- "${files[@]}"
tree=$(git write-tree)
commit_args=("$tree" -m "Publish routing downloads from $(git rev-parse --short HEAD)")
if [[ -n "$previous" ]]; then
    if [[ "$tree" == "$(git rev-parse "$previous^{tree}")" ]]; then
        printf 'Published downloads already match the generated files.\n'
        exit 0
    fi
    commit_args+=(-p "$previous")
fi

commit=$(git -c user.name=github-actions -c user.email=41898282+github-actions[bot]@users.noreply.github.com \
    commit-tree "${commit_args[@]}")
git push origin "$commit:$branch"
