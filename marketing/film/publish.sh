#!/bin/sh
# publish.sh <folder> <branch>: puts a run's output on a throwaway branch of its own (no history), so it can be
# fetched with git. Delete the branch once the film is cut.
set -eu
cd "$1"
rm -rf .git
git init -q
git add -A
git -c user.name=film -c user.email=film@localhost commit -qm "film output $GITHUB_RUN_ID"
git push -qf "https://x-access-token:$GITHUB_TOKEN@github.com/$GITHUB_REPOSITORY" "HEAD:refs/heads/$2"
