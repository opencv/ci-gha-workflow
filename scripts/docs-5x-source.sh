#!/usr/bin/env bash
set -euo pipefail

checkout() {
  local repo=$1 revision=$2 fork_revision=$3
  local -a depth=(--depth=1)
  if [[ -n "$fork_revision" ]]; then
    depth=()
  fi
  mkdir -p "$HOME/$repo"
  (
    cd "$HOME/$repo"
    git init -q
    git fetch "${depth[@]}" "https://github.com/opencv/$repo" "$revision"
    git checkout --detach FETCH_HEAD
    if [[ -n "$fork_revision" ]]; then
      git fetch --no-tags "https://github.com/$PR_OWNER/$repo" "$fork_revision"
      git -c user.name=opencv.ci -c user.email=opencv.ci merge --no-edit FETCH_HEAD
    fi
  )
}

checkout opencv "$OPENCV_REV" ""
if [[ "$COMPONENT" != js ]]; then
  checkout opencv_contrib "$CONTRIB_BASE" "$CONTRIB_FORK"
fi
