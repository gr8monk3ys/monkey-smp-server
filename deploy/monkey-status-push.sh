#!/bin/sh
# Publishes the website's status file without an open port: monkey-status.sh runs it after each write.
#
#   sh monkey-status-push.sh FILE
#
# Nothing has to serve /status.json from the game machine: the file is pushed, as the only commit of the main
# branch, to a small public repo of its own, and the website reads it from GitHub's raw files (site/config.json's
# STATUS_URL). The branch is replaced on every push, so it never grows. It works the same at home, where the
# server has no public web address, and on a VPS. The repo is a separate one because the deploy key that pushes
# lives on the game machine: it must not be able to push to monkey-smp-server, whose release tags go live.
#
# Settings from /etc/monkey-deploy.env (or MONKEY_DEPLOY_ENV), read, never sourced:
#   STATUS_PUSH_REPO   the repo to push to, e.g. git@github.com:OWNER/monkey-smp-status.git. Empty: does nothing.
#   STATUS_PUSH_KEY    an SSH key readable by the monkey user, added to that repo as a deploy key with write access
#                      (default: git's own SSH setup). Letters, digits and . _ / - only in its path.
# GitHub's host key is kept in .known_hosts beside FILE, so the monkey user needs no home folder of its own.
#
# A push that fails or takes longer than a minute fails the run, so monkey-status.service fails and monkey-alert
# tells staff, at most once in 6 hours. The status file itself is already written by then.
#
# Plain POSIX sh, LF line endings, plain ASCII.
set -eu

LOG_NAME=monkey-status-push
. "$(dirname -- "$0")/lib.sh"

ENV_FILE=${MONKEY_DEPLOY_ENV:-/etc/monkey-deploy.env}
FILE=${1:-}
[ -n "$FILE" ] && [ -r "$FILE" ] || die "usage: sh $0 FILE, a status file that can be read"

REMOTE=$(setting STATUS_PUSH_REPO '')
[ -n "$REMOTE" ] || exit 0
KEY=$(setting STATUS_PUSH_KEY '')
command -v git >/dev/null 2>&1 || die 'git is missing'

HOSTS=$(cd "$(dirname -- "$FILE")" && pwd)/.known_hosts
case $HOSTS in *[!A-Za-z0-9._/-]*) die "the status folder's path has characters this script won't pass to ssh" ;; esac
SSH="ssh -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=10 -o ServerAliveCountMax=3"
SSH="$SSH -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=$HOSTS"
if [ -n "$KEY" ]; then
    case $KEY in *[!A-Za-z0-9._/-]*) die 'STATUS_PUSH_KEY: use a path of letters, digits and . _ / - only' ;; esac
    [ -r "$KEY" ] || die "STATUS_PUSH_KEY $KEY can't be read by $(id -un)"
    SSH="$SSH -i $KEY -o IdentitiesOnly=yes"
fi
GIT_SSH_COMMAND=$SSH
export GIT_SSH_COMMAND

# A throwaway repository with one commit holding only status.json, pushed over the branch.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
GIT_DIR=$work
export GIT_DIR
git init -q --bare "$work"
blob=$(git hash-object -w -- "$FILE")
tree=$(printf '100644 blob %s\tstatus.json\n' "$blob" | git mktree)
commit=$(GIT_AUTHOR_NAME='Monkey SMP' GIT_AUTHOR_EMAIL='status@monkeysmp.invalid' \
    GIT_COMMITTER_NAME='Monkey SMP' GIT_COMMITTER_EMAIL='status@monkeysmp.invalid' \
    git commit-tree "$tree" -m 'The server status for the website')
limit=''
! command -v timeout >/dev/null 2>&1 || limit='timeout 60'
$limit git push -q --force "$REMOTE" "$commit:refs/heads/main" 2>&1 || die "couldn't push the status to $REMOTE"
