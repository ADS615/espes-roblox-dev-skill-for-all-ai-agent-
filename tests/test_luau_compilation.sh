#!/usr/bin/env bash
# test_luau_compilation.sh — static sanity checks for every Luau file in the repo.
#
# If a real Luau parser is available (`luau` or `lune` on PATH), each file is parsed.
# Otherwise we fall back to deterministic lexical checks that still catch the defects
# that matter in review:
#   - missing --!strict header
#   - placeholder markers (TODO/FIXME/XXX) that would ship unfinished work
#   - deprecated globals (wait/spawn/delay/game.Workspace)
#   - unbalanced block keywords (function/end, if/end, do/end, ...) and brackets
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

FAILURES=0
CHECKED=0
PARSER=""

for candidate in luau lune; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PARSER="$candidate"
    break
  fi
done

fail() {
  echo "  FAIL: $1"
  FAILURES=$((FAILURES + 1))
}

check_file() {
  local file="$1"
  CHECKED=$((CHECKED + 1))

  # 1. Strict header (allow files that opt into nonstrict intentionally? No — repo law is --!strict).
  if ! head -n 1 "$file" | grep -q -- '--!strict'; then
    fail "$file: first line must be '--!strict'"
  fi

  # 2. No placeholders
  if grep -nEi 'TODO|FIXME|XXX|HACK' "$file" >/dev/null; then
    fail "$file: contains placeholder marker ($(grep -nEi 'TODO|FIXME|XXX|HACK' "$file" | head -1 | cut -d: -f1))"
  fi

  # 3. Deprecated globals (word-boundary match, ignores identifiers like task.delay)
  if grep -nE '(^|[^a-zA-Z0-9_.])(wait|spawn|delay)\s*\(' "$file" >/dev/null; then
    fail "$file: deprecated global call (use task.wait/task.spawn/task.delay)"
  fi
  if grep -n 'game\.Workspace' "$file" >/dev/null; then
    fail "$file: use game:GetService(\"Workspace\")"
  fi

  # 4. Balanced long brackets / parens / braces (string-literal-aware approximation)
  python3 - "$file" << 'PY'
import sys, re
path = sys.argv[1]
src = open(path, encoding="utf-8").read()
# Strip long strings/comments and short strings before counting
src = re.sub(r"--\[\[.*?\]\]", "", src, flags=re.S)
src = re.sub(r"\[\[.*?\]\]", '""', src, flags=re.S)
src = re.sub(r'"([^"\\\n]|\\.)*"', '""', src)
src = re.sub(r"'([^'\\\n]|\\.)*'", "''", src)
src = re.sub(r"--\[(=*)\[.*?\]\1\]", "", src, flags=re.S)
src = re.sub(r"\[(=+)\[.*?\]\1\]", '""', src, flags=re.S)

stack = []
pairs = {")": "(", "]": "[", "}": "{"}
ok = True
for i, ch in enumerate(src):
    if ch in "([{":
        stack.append(ch)
    elif ch in pairs:
        if not stack or stack[-1] != pairs[ch]:
            ok = False
            break
        stack.pop()
if stack:
    ok = False
sys.exit(0 if ok else 1)
PY
  if [ $? -ne 0 ]; then
    fail "$file: unbalanced brackets/parentheses"
  fi

  # 5. Block-keyword balance (rough but effective: function/if/do/for/while vs end)
  python3 - "$file" << 'PY'
import sys, re
path = sys.argv[1]
src = open(path, encoding="utf-8").read()
# Order matters: long comments, long strings, short strings, then line comments
src = re.sub(r"--\[(=*)\[.*?\]\1\]", "", src, flags=re.S)
src = re.sub(r"\[(=*)\[.*?\]\1\]", '""', src, flags=re.S)
src = re.sub(r'"([^"\\\n]|\\.)*"', '""', src)
src = re.sub(r"'([^'\\\n]|\\.)*'", "''", src)
src = re.sub(r"--.*", "", src)  # line comments
opens = len(re.findall(r"\b(function|then|do|repeat)\b", src))
closes = len(re.findall(r"\bend\b", src))
repeats = len(re.findall(r"\brepeat\b", src))
untils = len(re.findall(r"\buntil\b", src))
# 'then' also appears in 'elseif ... then' — those don't add an end; subtract them.
elseifs = len(re.findall(r"\belseif\b", src))
# Heuristic: ends ≈ function + if/do-blocks; subtract repeats (paired with until, not end)
expected_ends = opens - repeats - elseifs
diff = abs(expected_ends - closes)
if diff > 2:
    print(f"note {path}: keyword balance function/then/do={opens} end={closes} until={untils} elseifs={elseifs}", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
PY
  if [ $? -eq 2 ]; then
    fail "$file: block keyword imbalance (function/then/do vs end)"
  fi

  # 6. Real parser when available
  if [ -n "$PARSER" ]; then
    if ! "$PARSER" --help >/dev/null 2>&1; then PARSER=""; fi
  fi
  if [ "$PARSER" = "luau" ]; then
    if ! luau "$file" >/dev/null 2>&1; then
      fail "$file: luau parser rejected the file"
    fi
  fi
}

echo "== Luau compilation checks =="
if [ -n "$PARSER" ]; then
  echo "parser: $PARSER"
else
  echo "parser: none found (lexical checks only — install 'luau' for full parsing)"
fi

while IFS= read -r -d '' file; do
  check_file "$file"
done < <(find . -path ./.git -prune -o -name '*.luau' -print0)

echo ""
echo "checked: $CHECKED file(s), failures: $FAILURES"
[ "$FAILURES" -eq 0 ]
