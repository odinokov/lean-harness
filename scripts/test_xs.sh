#!/bin/sh
# Tests for scripts/xs with a stub xerj on PATH. Run: sh scripts/test_xs.sh
XS=$(cd "$(dirname "$0")" && pwd)/xs
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir "$T/bin"
cat > "$T/bin/xerj" <<'EOF'
#!/bin/sh
echo "xerj $*" >> "$STUB_LOG"
case $1 in
  status) [ "$STUB_DOWN" = 1 ] && exit 2
          printf 'prefix: x\nroot:            %s\nverdict:         fresh\n' "$STUB_ROOT" ;;
  *) echo "hit for $2" ;;
esac
EOF
chmod +x "$T/bin/xerj"
PATH=$T/bin:$PATH
export STUB_LOG=$T/log
fail=0
check() { # name expected_rc expected_substring actual_rc output
  if [ "$2" = "$4" ] && printf '%s' "$5" | grep -qF -- "$3"; then echo "ok $1"
  else echo "FAIL $1: rc=$4 out=$5"; fail=1; fi
}

R=$T/repo
git init -q "$R" && cd "$R" || exit 1
git -c user.email=a@b -c user.name=n commit -q --allow-empty -m init
printf -- '- XERJ prefix: `zz`\n' > CLAUDE.local.md
export STUB_ROOT=$R

out=$("$XS" --prefix); check "prefix printed" 0 zz $? "$out"
out=$("$XS" "find me"); check "search with header" 0 "[xerj zz fresh]" $? "$out"
grep -q 'xerj search find me --prefix zz -k 5' "$STUB_LOG" && echo "ok default k" || { echo "FAIL default k"; fail=1; }
out=$("$XS" -d Sym); rc=$?; check "def header" 0 "hit for Sym" $rc "$out"
grep -q 'xerj def Sym --prefix zz' "$STUB_LOG" && echo "ok -d calls def" || { echo "FAIL -d calls def"; fail=1; }
out=$("$XS" -k 2 q >/dev/null; grep -c -- '-k 2' "$STUB_LOG"); check "-k passed" 0 1 $? "$out"

out=$(STUB_DOWN=1 "$XS" q); check "node down" 2 "XERJ node down" $? "$out"
out=$(STUB_ROOT=/elsewhere "$XS" q); check "root mismatch" 4 "indexes another root: grep allowed" $? "$out"

# The prefix comes from CLAUDE.md when CLAUDE.local.md has none.
rm CLAUDE.local.md
out=$("$XS" --prefix); check "no prefix" 4 "no XERJ prefix for $R: grep allowed" $? "$out"
printf 'XERJ prefix: `md`\n' > CLAUDE.md
out=$("$XS" --prefix); check "CLAUDE.md prefix" 0 md $? "$out"

mkdir .claude && printf 'XERJ prefix: `dot`\n' > .claude/CLAUDE.md
mv CLAUDE.md CLAUDE.md.off
out=$("$XS" --prefix); check ".claude/CLAUDE.md prefix" 0 dot $? "$out"
rm -r .claude && mv CLAUDE.md.off CLAUDE.md

out=$("$XS" -k 2>&1); check "-k without value" 64 usage $? "$out"
printf 'XERJ prefix: `<prefix>`\n' > CLAUDE.md
out=$("$XS" --prefix); check "placeholder prefix" 4 "no XERJ prefix" $? "$out"
printf 'XERJ prefix: `md`\n' > CLAUDE.md

# A linked worktree uses the main checkout.
git worktree add -q "$T/wt" -b wtb && cd "$T/wt" || exit 1
out=$("$XS" q); check "linked worktree" 0 "[xerj md fresh]" $? "$out"

exit $fail
