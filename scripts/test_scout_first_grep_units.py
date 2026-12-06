#!/usr/bin/env python3
"""Pinned outputs of segments, unwrap and classify of scout_first_grep.py, taken before the functions were split.
Some pins record known quirks on purpose (for example `timeout -s KILL 5 grep x` is not seen as a grep).
Run from the repo root: python3 scripts/test_scout_first_grep_units.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout_first_grep as hook  # noqa: E402

SEGMENTS = [
    ("cat <<'EOF'\nbody\nEOF\ngrep a", [(['cat', '<<EOF'], False), (['grep', 'a'], False)]),
    ('x=$(grep a b)', [(['x='], False), (['grep', 'a', 'b'], False)]),
    ("sh -c 'xs q' | grep z", [(['sh', '-c', 'xs q'], False), (['grep', 'z'], True)]),
    ('timeout -s KILL 5 grep x', [(['timeout', '-s', 'KILL', '5', 'grep', 'x'], False)]),
    ('a ||& b', [(['a'], False), (['b'], False)]),
    ('xargs -I {} grep x {}', [(['xargs', '-I', '{}', 'grep', 'x', '{}'], False)]),
    ('echo "a \\" b" c', [(['echo', 'a " b', 'c'], False)]),
    ('echo a\\ b', [(['echo', 'a b'], False)]),
    ('git grep x', [(['git', 'grep', 'x'], False)]),
    ('a && grep x; b & grep y', [(['a'], False), (['grep', 'x'], False), (['b'], False), (['grep', 'y'], False)]),
    ('cmd 2>&1 | grep x', [(['cmd', '2>&1'], False), (['grep', 'x'], True)]),
    ('FOO=1 nice -n 5 rg x', [(['FOO=1', 'nice', '-n', '5', 'rg', 'x'], False)]),
    ('ls -la', [(['ls', '-la'], False)]),
    ("echo 'a; grep x'", [(['echo', 'a; grep x'], False)]),
    ('echo $(grep x f)', [(['echo'], False), (['grep', 'x', 'f'], False)]),
    ('echo `unclosed', [(['echo'], False), (['unclosed'], False)]),
    ('cmd <&3', [(['cmd', '<&3'], False)]),
    ('cat <<EOF\ngrep -r x .\nEOF', [(['cat', '<<EOF'], False)]),
    ('timeout 5 grep -rn x .', [(['timeout', '5', 'grep', '-rn', 'x', '.'], False)]),
    ('find . -name x | xargs rg y', [(['find', '.', '-name', 'x'], False), (['xargs', 'rg', 'y'], True)]),
    ('zsh -c "grep x"', [(['zsh', '-c', 'grep x'], False)]),
    ('git', [(['git'], False)]),
    ('xerj search foo --prefix ax', [(['xerj', 'search', 'foo', '--prefix', 'ax'], False)]),
    ('xerj search', [(['xerj', 'search'], False)]),
    ('command grep x', [(['command', 'grep', 'x'], False)]),
    ('! grep x', [(['!', 'grep', 'x'], False)]),
    ("echo 'unterminated", [(['echo', 'unterminated'], False)]),
    ('echo $', [(['echo', '$'], False)]),
    ('timeout 5s', [(['timeout', '5s'], False)]),
    ('echo $((1+2', [(['echo'], False), (['1+2'], False)]),
    ('timeout', [(['timeout'], False)]),
    ('env -u', [(['env', '-u'], False)]),
    ('FOO=1', [(['FOO=1'], False)]),
    ("bash -c 'a; grep b'", [(['bash', '-c', 'a; grep b'], False)]),
    ('git -C d -c a=b status', [(['git', '-C', 'd', '-c', 'a=b', 'status'], False)]),
    ('fgrep x', [(['fgrep', 'x'], False)]),
    ('graphify -v query x', [(['graphify', '-v', 'query', 'x'], False)]),
]

CLASSIFY = [
    ("cat <<'EOF'\nbody\nEOF\ngrep a", (False, True)),
    ('x=$(grep a b)', (False, True)),
    ("sh -c 'xs q' | grep z", (True, False)),
    ('timeout -s KILL 5 grep x', (False, False)),
    ('a ||& b', (False, False)),
    ('xargs -I {} grep x {}', (False, True)),
    ('echo "a \\" b" c', (False, False)),
    ('echo a\\ b', (False, False)),
    ('git grep x', (False, True)),
    ('a && grep x; b & grep y', (False, True)),
    ('cmd 2>&1 | grep x', (False, False)),
    ('FOO=1 nice -n 5 rg x', (False, True)),
    ('ls -la', (False, False)),
    ("echo 'a; grep x'", (False, False)),
    ('echo $(grep x f)', (False, True)),
    ('echo `unclosed', (False, False)),
    ('cmd <&3', (False, False)),
    ('cat <<EOF\ngrep -r x .\nEOF', (False, False)),
    ('timeout 5 grep -rn x .', (False, True)),
    ('find . -name x | xargs rg y', (False, True)),
    ('zsh -c "grep x"', (False, True)),
    ('git', (False, False)),
    ('xerj search foo --prefix ax', (True, False)),
    ('xerj search', (True, False)),
    ('command grep x', (False, True)),
    ('! grep x', (False, False)),
    ("echo 'unterminated", (False, False)),
    ('echo $', (False, False)),
    ('timeout 5s', (False, False)),
    ('echo $((1+2', (False, False)),
    ('timeout', (False, False)),
    ('env -u', (False, False)),
    ('FOO=1', (False, False)),
    ("bash -c 'a; grep b'", (False, True)),
    ('git -C d -c a=b status', (False, False)),
    ('fgrep x', (False, True)),
    ('graphify -v query x', (False, False)),
]

UNWRAP = [
    (['timeout', '-s', 'KILL', '5', 'grep', 'x'], ['5', 'grep', 'x']),
    (['xargs', '-'], []),
    (['FOO=1', 'nice', '-n', '5', 'rg', 'x'], ['rg', 'x']),
    (['ls', '-la'], ['ls', '-la']),
    (['echo', "'a;", 'grep', "x'"], ['echo', "'a;", 'grep', "x'"]),
    (['echo', '$(grep', 'x', 'f)'], ['echo', '$(grep', 'x', 'f)']),
    (['echo', '`unclosed'], ['echo', '`unclosed']),
    (['cmd', '<&3'], ['cmd', '<&3']),
    (['cat', '<<EOF', 'grep', '-r', 'x', '.', 'EOF'], ['cat', '<<EOF', 'grep', '-r', 'x', '.', 'EOF']),
    (['timeout', '5', 'grep', '-rn', 'x', '.'], ['grep', '-rn', 'x', '.']),
    (['find', '.', '-name', 'x', '|', 'xargs', 'rg', 'y'], ['find', '.', '-name', 'x', '|', 'xargs', 'rg', 'y']),
    (['zsh', '-c', '"grep', 'x"'], ['zsh', '-c', '"grep', 'x"']),
    (['git'], ['git']),
    (['xerj', 'search', 'foo', '--prefix', 'ax'], ['xerj', 'search', 'foo', '--prefix', 'ax']),
    (['xerj', 'search'], ['xerj', 'search']),
    (['command', 'grep', 'x'], ['grep', 'x']),
    (['!', 'grep', 'x'], ['!', 'grep', 'x']),
    (['echo', "'unterminated"], ['echo', "'unterminated"]),
    (['echo', '$'], ['echo', '$']),
    (['timeout', '5s'], []),
    (['echo', '$((1+2'], ['echo', '$((1+2']),
    (['timeout'], []),
    (['env', '-u'], ['-u']),
    (['FOO=1'], []),
    (['bash', '-c', "'a;", 'grep', "b'"], ['bash', '-c', "'a;", 'grep', "b'"]),
    (['git', '-C', 'd', '-c', 'a=b', 'status'], ['git', '-C', 'd', '-c', 'a=b', 'status']),
    (['fgrep', 'x'], ['fgrep', 'x']),
    (['graphify', '-v', 'query', 'x'], ['graphify', '-v', 'query', 'x']),
]


class Units(unittest.TestCase):
    def test_segments(self):
        for cmd, want in SEGMENTS:
            with self.subTest(cmd=cmd):
                self.assertEqual(hook.segments(hook.strip_heredocs(cmd)), want)

    def test_classify(self):
        for cmd, want in CLASSIFY:
            with self.subTest(cmd=cmd):
                self.assertEqual(hook.classify(cmd), want)

    def test_unwrap(self):
        for words, want in UNWRAP:
            with self.subTest(words=words):
                self.assertEqual(hook.unwrap(list(words)), want)


if __name__ == "__main__":
    unittest.main()
