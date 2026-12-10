# xerj-hook-start
(
  [ "$(cd "$(git rev-parse --git-dir)" && pwd -P)" = "$(cd "$(git rev-parse --git-common-dir)" && pwd -P)" ] || exit 0
  [ "$3" = 0 ] && exit 0
  mkdir -p ~/.cache
  setsid sh -c '
    flock -w 7200 9 || exit 0
    timeout 60 "<xerj>" status --prefix <prefix> | grep -Eq "verdict:[[:space:]]+fresh" && exit 0
    O=$(mktemp) || exit 0
    trap "rm -f $O" EXIT
    log() { while IFS= read -r l || [ -n "$l" ]; do printf "%s %s\n" "$(date -u +%FT%TZ)" "$l"; done <"$O" >>~/.cache/xerj-autoindex.log; : >"$O"; }
    trap "log; rm -f $O; exit 1" INT TERM HUP
    S=$(date +%s)
    timeout 1800 "<xerj>" autoindex --prefix <prefix> "$0" >"$O" 2>&1
    tail -n 1 "$O" | grep -q "^xerj-done.*reason=stale-resume-plan" && R=1; log; [ -n "$R" ] || exit 0
    T=$((1800 - $(date +%s) + S)); [ "$T" -gt 0 ] || exit 0
    timeout "$T" "<xerj>" autoindex --prefix <prefix> "$0" --fresh >"$O" 2>&1; log
  ' "$(git rev-parse --show-toplevel)" 9>~/.cache/xerj-autoindex-<prefix>.lock >/dev/null 2>>~/.cache/xerj-autoindex.log </dev/null &
)
# xerj-hook-end
