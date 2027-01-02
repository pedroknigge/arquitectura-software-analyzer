#!/usr/bin/env bash
# Real E2E for doctor.sh (vendored skill-place.sh). Temp HOME, real filesystem.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DOCTOR="$ROOT/doctor.sh"
NAME="arquitectura-software-analyzer"
PASS=0
FAIL=0

fail() {
  echo "FAIL: $*" >&2
  FAIL=$((FAIL + 1))
}

pass() {
  echo "PASS: $*"
  PASS=$((PASS + 1))
}

assert() {
  local msg=$1
  shift
  if "$@"; then
    pass "$msg"
  else
    fail "$msg"
  fi
}

assert_eq() {
  local msg=$1 got=$2 want=$3
  if [[ "$got" == "$want" ]]; then
    pass "$msg"
  else
    fail "$msg (got '$got' want '$want')"
  fi
}

make_home() {
  local home
  home="$(mktemp -d "${TMPDIR:-/tmp}/asa-home.XXXXXX")"
  mkdir -p \
    "$home/.claude" \
    "$home/.codex" \
    "$home/.grok" \
    "$home/.gemini/config" \
    "$home/.gemini/antigravity-cli" \
    "$home/.cursor" \
    "$home/.config/opencode" \
    "$home/.fx" \
    "$home/.qwen" \
    "$home/.orca"
  printf '%s\n' "$home"
}

seed_skill_copy() {
  local dest=$1
  mkdir -p "$dest"
  cat > "$dest/SKILL.md" <<EOF
---
name: ${NAME}
description: seeded copy
---
# seeded
EOF
  echo "seed" > "$dest/MARKER"
}

seed_foreign() {
  local dest=$1
  mkdir -p "$dest"
  cat > "$dest/SKILL.md" <<'EOF'
---
name: not-this-skill
description: foreign folder with the same directory name
---
# foreign
EOF
  echo "foreign" > "$dest/FOREIGN"
}

seed_unrelated() {
  local dest=$1
  mkdir -p "$dest"
  cat > "$dest/SKILL.md" <<'EOF'
---
name: unrelated-skill
description: unrelated
---
# unrelated
EOF
}

legacy_global_paths() {
  local home=$1
  printf '%s\n' \
    "$home/.fx/skills/$NAME" \
    "$home/.grok/skills/$NAME" \
    "$home/.claude/skills/$NAME" \
    "$home/.codex/skills/$NAME" \
    "$home/.cursor/skills/$NAME"
}

seed_legacy_global() {
  local home=$1 p
  mkdir -p "$home/.agents/skills"
  seed_skill_copy "$home/.agents/skills/$NAME"
  while IFS= read -r p; do
    seed_skill_copy "$p"
  done < <(legacy_global_paths "$home")
}

seed_legacy_global_with_foreign() {
  local home=$1
  seed_legacy_global "$home"
  seed_foreign "$home/.gemini/config/skills/$NAME"
  seed_unrelated "$home/.agents/skills/unrelated-skill"
}

count_real_copies() {
  local base=$1
  local n=0 p
  while IFS= read -r p; do
    if [[ -d "$p" && ! -L "$p" && -f "$p/SKILL.md" ]]; then
      if grep -q "^name: ${NAME}$" "$p/SKILL.md"; then
        n=$((n + 1))
      fi
    fi
  done < <(find "$base" \( -path '*/.skill-trash/*' -o -path '*/.skill-trash' \) -prune -o \( -type d -o -type l \) -name "$NAME" -print 2>/dev/null)
  printf '%s\n' "$n"
}

snapshot_tree() {
  local base=$1
  find "$base" -printf '%P\t%y\t%l\n' 2>/dev/null | sort
}

assert_one_canonical() {
  local base=$1
  local canon="$base/.agents/skills/$NAME"
  assert "canonical is a real directory" test -d "$canon"
  assert "canonical is not a symlink" test ! -L "$canon"
  assert "canonical has SKILL.md" test -f "$canon/SKILL.md"
}

assert_claude_adapter() {
  local base=$1
  local adapter="$base/.claude/skills/$NAME"
  local canon="$base/.agents/skills/$NAME"
  assert "claude adapter exists" test -L "$adapter"
  local resolved
  resolved="$(realpath "$adapter")"
  local want
  want="$(realpath "$canon")"
  assert_eq "claude adapter resolves to canonical" "$resolved" "$want"
}

assert_no_name_elsewhere_global() {
  local home=$1
  local roots=(
    "$home/.codex/skills"
    "$home/.grok/skills"
    "$home/.cursor/skills"
    "$home/.fx/skills"
    "$home/.opencode/skills"
    "$home/.config/opencode/skills"
    "$home/.qwen/skills"
    "$home/.orca/skills"
    "$home/.gemini/skills"
    "$home/.gemini/config/skills"
    "$home/.gemini/antigravity-cli/skills"
    "$home/.gemini/antigravity/skills"
    "$home/.copilot/skills"
    "$home/.config/devin/skills"
    "$home/.codeium/windsurf/skills"
  )
  local r
  for r in "${roots[@]}"; do
    if [[ -e "$r/$NAME" || -L "$r/$NAME" ]]; then
      fail "unexpected $NAME under $r"
      return
    fi
  done
  pass "no $NAME in non-canonical non-claude roots"
  if [[ -e "$home/.fx/skills/$NAME" || -L "$home/.fx/skills/$NAME" ]]; then
    fail "nothing under .fx/skills"
  else
    pass "nothing under .fx/skills"
  fi
}

run_doctor() {
  local home=$1
  shift
  HOME="$home" bash "$DOCTOR" "$@"
}

# --- 1. Clean install -------------------------------------------------------
test_clean_install() {
  echo "== 1. clean install =="
  local home
  home="$(make_home)"
  HOME="$home" bash "$DOCTOR" install --global
  assert_one_canonical "$home"
  assert_claude_adapter "$home"
  assert_no_name_elsewhere_global "$home"
  local copies
  copies="$(count_real_copies "$home")"
  assert_eq "exactly one real folder" "$copies" "1"
  rm -rf "$home"
}

# --- 2. Upgrade from legacy -------------------------------------------------
test_upgrade_legacy() {
  echo "== 2. upgrade from legacy =="
  local home
  home="$(make_home)"
  seed_legacy_global_with_foreign "$home"
  HOME="$home" bash "$DOCTOR" install --global
  assert_one_canonical "$home"
  assert_claude_adapter "$home"
  local p
  while IFS= read -r p; do
    if [[ "$p" == "$home/.claude/skills/$NAME" ]]; then
      continue
    fi
    if [[ -e "$p" || -L "$p" ]]; then
      fail "legacy path still present: $p"
    fi
  done < <(legacy_global_paths "$home")
  pass "legacy copies moved off original paths"
  assert "foreign folder untouched" test -f "$home/.gemini/config/skills/$NAME/FOREIGN"
  assert "unrelated skill untouched" test -f "$home/.agents/skills/unrelated-skill/SKILL.md"
  local copies
  copies="$(count_real_copies "$home")"
  # foreign folder has a different name, so it is not counted
  assert_eq "one real owned copy after upgrade" "$copies" "1"
  local trash
  trash="$(find "$home/.agents/.skill-trash" -mindepth 1 -maxdepth 1 -type d | head -n 1 || true)"
  if [[ -n "$trash" ]]; then
    pass "trash stamp exists"
  else
    fail "trash stamp missing"
  fi
  rm -rf "$home"
}

# --- 3. Doctor before/after -------------------------------------------------
test_doctor_before_after() {
  echo "== 3. doctor before/after =="
  local home
  home="$(make_home)"
  seed_legacy_global "$home"
  local before after out rc
  before="$(snapshot_tree "$home")"
  set +e
  out="$(run_doctor "$home" doctor --global 2>&1)"
  rc=$?
  set -e
  assert_eq "doctor exit 1 on legacy layout" "$rc" "1"
  local p
  while IFS= read -r p; do
    if printf '%s\n' "$out" | grep -F -q "$p"; then
      pass "doctor lists $p"
    else
      fail "doctor lists $p"
      printf '%s\n' "$out" >&2
    fi
  done < <(legacy_global_paths "$home")
  after="$(snapshot_tree "$home")"
  assert_eq "doctor dry-run leaves disk unchanged" "$after" "$before"

  set +e
  out="$(run_doctor "$home" doctor --fix --global 2>&1)"
  rc=$?
  set -e
  assert_eq "doctor --fix exit 0" "$rc" "0"
  assert_one_canonical "$home"
  local trash_hit=0
  while IFS= read -r p; do
    if find "$home/.agents/.skill-trash" -name "$NAME" | grep -q .; then
      trash_hit=1
    fi
  done < <(legacy_global_paths "$home")
  if [[ "$trash_hit" -eq 1 ]]; then
    pass "trash holds moved paths"
  else
    fail "trash holds moved paths"
  fi
  copies="$(count_real_copies "$home")"
  assert_eq "one real copy after --fix" "$copies" "1"

  set +e
  run_doctor "$home" doctor --global >/dev/null
  rc=$?
  set -e
  assert_eq "doctor again exit 0" "$rc" "0"

  before="$(snapshot_tree "$home")"
  set +e
  out="$(run_doctor "$home" doctor --fix --global 2>&1)"
  rc=$?
  set -e
  assert_eq "second doctor --fix exit 0" "$rc" "0"
  after="$(snapshot_tree "$home")"
  assert_eq "second doctor --fix moves nothing" "$after" "$before"
  rm -rf "$home"
}

# --- 4. Broken link ---------------------------------------------------------
test_broken_link() {
  echo "== 4. broken link =="
  local home
  home="$(make_home)"
  mkdir -p "$home/.claude/skills"
  ln -s "../../.agents/skills/$NAME" "$home/.claude/skills/$NAME"
  local out rc
  set +e
  out="$(run_doctor "$home" doctor --global 2>&1)"
  rc=$?
  set -e
  assert_eq "doctor exit 1 on broken link" "$rc" "1"
  if printf '%s\n' "$out" | grep -q "broken-link"; then
    pass "doctor lists broken-link"
  else
    fail "doctor lists broken-link"
    printf '%s\n' "$out" >&2
  fi
  run_doctor "$home" doctor --fix --global >/dev/null || true
  if [[ -L "$home/.claude/skills/$NAME" || -e "$home/.claude/skills/$NAME" ]]; then
    fail "--fix moves broken link off original path"
  else
    pass "--fix moves broken link off original path"
  fi
  if find "$home/.agents/.skill-trash" -name "$NAME" | grep -q .; then
    pass "broken link landed in trash"
  else
    fail "broken link landed in trash"
  fi
  rm -rf "$home"
}

# --- 5. Install twice -------------------------------------------------------
test_install_twice() {
  echo "== 5. install twice =="
  local home
  home="$(make_home)"
  HOME="$home" bash "$DOCTOR" install --global
  local first second
  first="$(snapshot_tree "$home")"
  HOME="$home" bash "$DOCTOR" install --global
  second="$(snapshot_tree "$home")"
  assert_eq "install twice yields identical tree" "$second" "$first"
  rm -rf "$home"
}

# --- 6. Project scope -------------------------------------------------------
make_project() {
  local proj
  proj="$(mktemp -d "${TMPDIR:-/tmp}/asa-proj.XXXXXX")"
  mkdir -p \
    "$proj/.claude" \
    "$proj/.codex" \
    "$proj/.grok" \
    "$proj/.gemini" \
    "$proj/.cursor" \
    "$proj/.fx" \
    "$proj/.qwen" \
    "$proj/.opencode"
  printf '%s\n' "$proj"
}

legacy_project_paths() {
  local proj=$1
  printf '%s\n' \
    "$proj/.fx/skills/$NAME" \
    "$proj/.grok/skills/$NAME" \
    "$proj/.claude/skills/$NAME" \
    "$proj/.codex/skills/$NAME" \
    "$proj/.cursor/skills/$NAME"
}

seed_legacy_project() {
  local proj=$1 p
  mkdir -p "$proj/.agents/skills"
  seed_skill_copy "$proj/.agents/skills/$NAME"
  while IFS= read -r p; do
    seed_skill_copy "$p"
  done < <(legacy_project_paths "$proj")
}

assert_no_name_elsewhere_project() {
  local proj=$1
  local roots=(
    "$proj/.codex/skills"
    "$proj/.grok/skills"
    "$proj/.cursor/skills"
    "$proj/.fx/skills"
    "$proj/.opencode/skills"
    "$proj/.qwen/skills"
    "$proj/.gemini/skills"
    "$proj/.github/skills"
    "$proj/.windsurf/skills"
    "$proj/.devin/skills"
    "$proj/.agent/skills"
  )
  local r
  for r in "${roots[@]}"; do
    if [[ -e "$r/$NAME" || -L "$r/$NAME" ]]; then
      fail "unexpected $NAME under $r"
      return
    fi
  done
  pass "project: no $NAME in non-canonical non-claude roots"
}

test_project_scope() {
  echo "== 6. project scope =="
  local proj
  proj="$(make_project)"
  (cd "$proj" && bash "$DOCTOR" install --project)
  assert_one_canonical "$proj"
  assert_claude_adapter "$proj"
  assert_no_name_elsewhere_project "$proj"
  copies="$(count_real_copies "$proj")"
  assert_eq "project: exactly one real folder" "$copies" "1"

  rm -rf "$proj"
  proj="$(make_project)"
  seed_legacy_project "$proj"
  local before after out rc
  before="$(snapshot_tree "$proj")"
  set +e
  out="$(cd "$proj" && bash "$DOCTOR" doctor --project 2>&1)"
  rc=$?
  set -e
  assert_eq "project doctor exit 1" "$rc" "1"
  local p
  while IFS= read -r p; do
    if printf '%s\n' "$out" | grep -F -q "$p"; then
      pass "project doctor lists $p"
    else
      fail "project doctor lists $p"
    fi
  done < <(legacy_project_paths "$proj")
  after="$(snapshot_tree "$proj")"
  assert_eq "project doctor dry-run leaves disk unchanged" "$after" "$before"

  set +e
  (cd "$proj" && bash "$DOCTOR" doctor --fix --project >/dev/null)
  rc=$?
  set -e
  assert_eq "project doctor --fix exit 0" "$rc" "0"
  copies="$(count_real_copies "$proj")"
  assert_eq "project: one real copy after --fix" "$copies" "1"
  if find "$proj/.agents/.skill-trash" -name "$NAME" | grep -q .; then
    pass "project trash holds moved paths"
  else
    fail "project trash holds moved paths"
  fi
  set +e
  (cd "$proj" && bash "$DOCTOR" doctor --project >/dev/null)
  rc=$?
  set -e
  assert_eq "project doctor again exit 0" "$rc" "0"
  before="$(snapshot_tree "$proj")"
  (cd "$proj" && bash "$DOCTOR" doctor --fix --project >/dev/null)
  after="$(snapshot_tree "$proj")"
  assert_eq "project second --fix moves nothing" "$after" "$before"
  rm -rf "$proj"
}

test_usage() {
  echo "== usage =="
  local rc
  set +e
  bash "$DOCTOR" --not-a-flag >/dev/null 2>&1
  rc=$?
  set -e
  assert_eq "usage error exit 2" "$rc" "2"
}

test_header_hash() {
  echo "== vendored header =="
  local claimed actual
  claimed="$(awk -F= '/SKILL_PLACE_BODY_SHA256=/{print $2; exit}' "$DOCTOR")"
  actual="$(python3 - "$DOCTOR" <<'PY'
import hashlib, sys
from pathlib import Path
text = Path(sys.argv[1]).read_text()
marker = "# BEGIN_SKILL_PLACE_BODY\n"
idx = text.find(marker)
body = text[idx + len(marker):]
print(hashlib.sha256(body.encode()).hexdigest())
PY
)"
  assert_eq "skill-place body sha256 matches header" "$actual" "$claimed"
  if grep -q "SKILL_INSTALL_CONTRACT_VERSION=1" "$DOCTOR"; then
    pass "contract version header"
  else
    fail "contract version header"
  fi
}

test_clean_install
test_upgrade_legacy
test_doctor_before_after
test_broken_link
test_install_twice
test_project_scope
test_usage
test_header_hash

echo
echo "doctor E2E: $PASS passed, $FAIL failed"
if [[ "$FAIL" -ne 0 ]]; then
  exit 1
fi
