#!/bin/sh
# The staff page on a machine at home, for the owner's private Tailscale network only: no open port, no public address
# and no DNS record. docs/STAFF-HOME.md has the steps, in order. deploy/monkey-staff.sh is the same page on a rented
# server, behind the public Caddy; its --add-user and --reset-link make the logins here too.
#
#   sudo sh monkey-staff-home.sh --install   starts the status job, the controls and the page's own web server on
#                                            127.0.0.1:8131, and takes the web server away again if a visit with no
#                                            session gets in. Needs caddy, and Tailscale signed in
#   sudo sh monkey-staff-home.sh --check     says what runs, whether a visit with no session is turned away, and who
#                                            can reach the page through Tailscale; changes nothing
#   sudo sh monkey-staff-home.sh --remove    stops it and takes the web server's files away. The logins and the
#                                            page's history stay
#
# It never runs a tailscale command that changes anything: `tailscale serve` is the owner's step, and --check says
# whether it is set, and says PROBLEM when the page was opened to the internet (`tailscale funnel`).
#
# Reads REPO_DIR and STAFF_DIR from /etc/monkey-deploy.env (or MONKEY_DEPLOY_ENV). Writes STAFF_URL, the address the
# set-password links start with, to /etc/monkey-staff-mail.env, and leaves every other line there as it is.
#
# Plain POSIX sh, LF line endings, plain ASCII.
set -eu

LOG_NAME=monkey-staff-home
. "$(dirname -- "$0")/lib.sh"

case "${1:-}" in
    --install | --check | --remove) MODE=${1#--} ;;
    *) echo "usage: sudo sh $0 --install | --check | --remove" >&2; exit 2 ;;
esac

ENV_FILE=${MONKEY_DEPLOY_ENV:-/etc/monkey-deploy.env}
REPO_DIR=${REPO_DIR:-$(setting REPO_DIR /srv/monkey/repo)}
STAFF_DIR=${STAFF_DIR:-$(setting STAFF_DIR /srv/monkey/staff)}
MAIL_ENV=${MONKEY_STAFF_MAIL_ENV:-/etc/monkey-staff-mail.env}
SITE=${STAFF_WEB_FILE:-/etc/monkey-staff-web.caddyfile}   # (another only for the tests)
PORT=8131        # the page
CONTROLS=8130    # what it hands the logins and the controls to (monkey-panel.service)
WEB=monkey-staff-web.service
PANEL=monkey-panel.service
UNITS='monkey-staff.service monkey-staff.timer'

[ "$(id -u)" = 0 ] || die "run as root: sudo sh $0 --$MODE"

# "answer PATH": the code a visit with no session gets from the page's web server; 000 is no answer.
answer() { curl -s -m 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT$1" 2>/dev/null || true; }
# The page's private address, https://NAME.TAILNET.ts.net, from Tailscale itself; nothing when it isn't signed in.
address() {
    tailscale status --json 2>/dev/null | python3 -c '
import json, re, sys
try:
    name = (json.load(sys.stdin).get("Self") or {}).get("DNSName") or ""
except ValueError:
    name = ""
name = name.rstrip(".").lower()
print("https://" + name if re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", name) else "", end="")'
}
# What Tailscale does with the page: "private", "off", "unknown", or "public PORT" (Funnel: the whole internet, on that
# port). It looks at what runs in the background and in a terminal, at web addresses and plain TCP ones, and at both
# the page's port and the controls' own, which has no login in front of it.
shared() {
    tailscale serve status --json 2>/dev/null | python3 -c '
import json, sys
try:
    said = json.load(sys.stdin) or {}
    parts = [said, *(said.get("Foreground") or {}).values()]
    ours, public = set(), set()
    for part in parts:
        for host, web in (part.get("Web") or {}).items():
            for to in (web.get("Handlers") or {}).values():
                at = (to.get("Proxy") or "").split("://")[-1].split("/")[0]
                if at.endswith(sys.argv[1]) or at.endswith(sys.argv[2]):
                    ours.add((host.rsplit(":", 1)[-1], at.endswith(sys.argv[1])))
        for port, to in (part.get("TCP") or {}).items():
            at = to.get("TCPForward") or ""
            if at.endswith(sys.argv[1]) or at.endswith(sys.argv[2]):
                ours.add((port, at.endswith(sys.argv[1])))
        public |= {host.rsplit(":", 1)[-1] for host, on in (part.get("AllowFunnel") or {}).items() if on}
    open_to_all = sorted(port for port, _ in ours if port in public)
    bare = sorted(port for port, page in ours if not page)
    print("public " + open_to_all[0] if open_to_all else "bare " + bare[0] if bare else "private" if ours else "off",
          end="")
except (ValueError, AttributeError, TypeError):
    print("unknown", end="")' ":$PORT" ":$CONTROLS"
}
# "sharing_problem WORD PORT": the PROBLEM a shared() of "public" or "bare" is, and the command that ends it.
sharing_problem() {
    case $1 in
        public) echo "Tailscale shows the page to the whole internet. Stop that: sudo tailscale funnel --https=$2 off, then sudo tailscale serve status" ;;
        *) echo "Tailscale points at the controls' own port ($CONTROLS), which has no login in front of it. Stop that: sudo tailscale serve --https=$2 off, then sudo tailscale serve status" ;;
    esac
}
# Whether Caddy is 2.11.4 or newer: an older one could let a browser say who it is (docs/LIVE.md, CVE-2026-30851).
caddy_is_new() {
    caddy version 2>/dev/null | python3 -c '
import re, sys
m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", sys.stdin.read())
raise SystemExit(0 if m and tuple(map(int, m.groups())) >= (2, 11, 4) else 1)'
}
# "start_service UNIT": copies the unit when it changed and (re)starts it, so it runs the checkout's files. Fails when
# it doesn't start.
start_service() {
    if [ -n "$(changed_units "$1")" ]; then
        install -m 644 -o root -g root "$REPO_DIR/deploy/$1" "/etc/systemd/system/$1" || return 1
        log "installed /etc/systemd/system/$1"
        systemctl daemon-reload || return 1
    fi
    systemctl enable "$1" || return 1
    systemctl restart "$1" || return 1
    log "running: $1"
}
stop_web() {
    systemctl disable --now "$WEB" 2>/dev/null || true
    rm -f "$SITE"
}
# "keep_address URL": STAFF_URL=URL in the login's settings, the other lines untouched.
keep_address() {
    [ "$(setting_in "$MAIL_ENV" STAFF_URL)" != "$1" ] || return 0
    umask 077
    KEEP=$(mktemp "$MAIL_ENV.XXXXXX")
    [ ! -r "$MAIL_ENV" ] || grep -v '^[[:space:]]*STAFF_URL[[:space:]]*=' "$MAIL_ENV" >"$KEEP" || true
    printf 'STAFF_URL=%s\n' "$1" >>"$KEEP"
    chown root:monkey "$KEEP"
    chmod 640 "$KEEP"
    mv "$KEEP" "$MAIL_ENV"
    log "set-password links start with $1 now ($MAIL_ENV)"
}

if [ "$MODE" = remove ]; then
    stop_web
    systemctl disable --now monkey-staff.timer "$PANEL" 2>/dev/null || true
    for unit in "$WEB" "$PANEL" monkey-staff.timer; do
        ! systemctl is-active --quiet "$unit" 2>/dev/null || die "$unit still runs. See: systemctl status $unit"
    done
    log "the staff page is off. The logins and the history are still in $STAFF_DIR"
    case $(shared) in
        off) ;;
        unknown) log "can't tell whether Tailscale still points at it: sudo tailscale serve status" ;;
        *) log "Tailscale still points at it: sudo tailscale serve --https=443 off" ;;
    esac
    exit 0
fi

for tool in curl python3 caddy tailscale; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool is missing (docs/STAFF-HOME.md, step 1)"
done
URL=$(address)

if [ "$MODE" = check ]; then
    caddy_is_new || log "PROBLEM: this Caddy is older than 2.11.4, which the login needs: sudo pacman -Syu"
    timer_state monkey-staff.timer $UNITS
    for unit in "$PANEL" "$WEB"; do
        if systemctl is-active --quiet "$unit" 2>/dev/null; then state=running; else state='not running'; fi
        changed=$(changed_units "$unit")
        log "$unit: $state; unit to copy:${changed:- none}"
    done
    cmp -s "$REPO_DIR/deploy/Caddyfile.staff-home" "$SITE" || log "the page's web settings changed or aren't there: run sudo sh $0 --install"
    page=$(answer /) data=$(answer /staff.json)
    case "$page $data" in
        '302 401') log 'a visit with no session goes to the login page (302) and the status file is refused (401)' ;;
        '000 000') log 'the page does not answer on this machine' ;;
        *) log "PROBLEM: a visit with no session got $page and $data, not 302 and 401. Turn it off: sudo sh $0 --remove" ;;
    esac
    log "logins: $(runuser -u monkey -- env STAFF_DIR="$STAFF_DIR" python3 -B "$REPO_DIR/tools/staff_auth.py" ready 2>&1 | tail -n 1)"
    how=$(shared)
    case $how in
        private) log "Tailscale: private, at ${URL:-its Tailscale name}" ;;
        public\ * | bare\ *) log "PROBLEM: $(sharing_problem $how)" ;;
        off) log "Tailscale: not sharing it yet (sudo tailscale serve --bg $PORT)" ;;
        *) log "Tailscale: can't tell (sudo tailscale serve status)" ;;
    esac
    log 'check finished: nothing was changed'
    exit 0
fi

# ---------------------------------------------------------------- install
for f in $UNITS $PANEL $WEB Caddyfile.staff-home staff/index.html ../tools/staff_panel.py ../tools/staff_auth.py; do
    [ -r "$REPO_DIR/deploy/$f" ] || die "$REPO_DIR/deploy/$f is missing: is the release with it deployed?"
done
[ -n "$URL" ] || die 'Tailscale is not signed in, or MagicDNS is off: run sudo tailscale up (docs/STAFF-HOME.md, step 2)'
how=$(shared)
case $how in public\ * | bare\ *) die "$(sharing_problem $how)" ;; esac
caddy_is_new || die 'this Caddy is older than 2.11.4, which the login needs: sudo pacman -Syu, then this again'
# Caddy's package can come with a site of its own on port 80. The page doesn't use that one.
if systemctl is-active --quiet caddy.service 2>/dev/null; then
    log "note: this machine also runs caddy.service, which the staff page doesn't use. If nothing else does: sudo systemctl disable --now caddy"
fi

caddy validate --config "$REPO_DIR/deploy/Caddyfile.staff-home" --adapter caddyfile >/dev/null 2>&1 ||
    die "caddy refuses deploy/Caddyfile.staff-home: nothing was changed. Try: caddy validate --config $REPO_DIR/deploy/Caddyfile.staff-home --adapter caddyfile"
install -d -m 755 -o monkey -g monkey "$STAFF_DIR"
install -d -m 700 -o monkey -g monkey "$STAFF_DIR/auth"     # there before the web server starts, so it is kept from it
keep_address "$URL"
install_timer monkey-staff.timer $UNITS
start_service "$PANEL" || die "the controls did not start. See: journalctl -u $PANEL -n 30"
install -m 644 -o root -g root "$REPO_DIR/deploy/Caddyfile.staff-home" "$SITE"
start_service "$WEB" || {
    stop_web
    die "the page's web server did not start, and is off again. See: journalctl -u $WEB -n 30"
}

# Both need a moment to start; the page must turn a visit with no session away, and still show its login.
tries=0
while :; do
    got="$(answer /) $(answer /staff.json) $(answer /login)"
    case $got in *000* | *502*) ;; *) break ;; esac
    tries=$((tries + 1))
    [ "$tries" -lt 10 ] || break
    sleep 2
done
case $got in
    '302 401 200') log 'a visit with no session goes to the login page (302) and the status file is refused (401)' ;;
    *)
        stop_web
        die "a visit with no session got $got (page, status file, login), not 302 401 200: the page's web server is off again. See: journalctl -u $WEB -u $PANEL -n 30"
        ;;
esac
if [ "$(shared)" = private ]; then
    log "the staff page: $URL"
else
    log "next: sudo tailscale serve --bg $PORT, and the page is at $URL (docs/STAFF-HOME.md, step 5)"
fi
