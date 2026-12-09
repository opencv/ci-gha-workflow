#!/usr/bin/env bash
set -euo pipefail

checkout() {
  local repo=$1 revision=$2 base=$3 fork_revision=$4
  local -a depth=(--depth=1)
  if [[ -n "$fork_revision" || ( "$COMPONENT" == sphinx && "$IS_OPENCV_PR" == true ) ]]; then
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
    if [[ "$COMPONENT" == sphinx && "$IS_OPENCV_PR" == true ]]; then
      if [[ "$repo" == opencv ]]; then
        git diff --check "$base" --
      fi
      if [[ -n "$(git rev-list -1 "$base..HEAD")" ]]; then
        git bundle create test.bundle HEAD "^$base"
        python3 "$HOME/scripts/patch_size.py"
      fi
    fi
  )
}

checkout opencv "$OPENCV_REV" "$OPENCV_BASE" ""
if [[ "$COMPONENT" != js ]]; then
  checkout opencv_contrib "$CONTRIB_BASE" "$CONTRIB_BASE" "$CONTRIB_FORK"
fi
if [[ "$COMPONENT" == sphinx && "$IS_OPENCV_PR" == true ]]; then
  checkout opencv_extra "$EXTRA_BASE" "$EXTRA_BASE" "$EXTRA_FORK"
fi
