#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
policy=scripts/check-policy.sh
check() {
  local want=$1 rc=0
  shift
  bash "$policy" "$@" 2>/dev/null || rc=$?
  if [[ $rc != "$want" ]]; then
    printf 'FAIL: %s expected %s, got %s\n' "$*" "$want" "$rc" >&2
    exit 1
  fi
}
check 0 branch feature/002-auth
check 0 branch feature/001-project-init
for branch in main dev develop HEAD chore/001-project-init release/v1.0.0 fix/001-bug \
  docs/001-doc hotfix/001-bug refactor/001-change feature/bad feature/123-Upper feature/123-; do
  check 1 branch "$branch"
done
feature=refs/heads/feature/001-project-init
base=edcbadf6cf9adea6b2b8cc4c29de99ee29d3ae01
zero=0000000000000000000000000000000000000000
printf '%s\n' "$feature $base $feature $zero" | check 0 push
printf '%s\n' "refs/heads/dev $base refs/heads/dev $zero" | check 0 push
for update in "$feature $base refs/heads/main $zero" \
  "refs/heads/main $base $feature $zero" "(delete) $zero refs/heads/main $base" \
  "$feature $base refs/heads/dev $zero" "refs/heads/dev $base refs/heads/dev $base" \
  "refs/heads/dev $zero refs/heads/dev $zero" "$feature $base refs/heads/other $zero"; do
  printf '%s\n' "$feature $base $feature $zero" "$update" | check 1 push
done
printf '%s\0' 'docs/a file.md' '.env.example' 'backend/.env.example' | check 0 paths
for file in .env backend/.env.test backend/.ENV.local secrets/client.pem .claude/settings.local.json credentials.json 'a folder/server.key' dist/index.html; do
  printf '%s\0' 'ok.py' "$file" | check 1 paths
done
printf 'feat(auth): 完成注册与登录\n\n正文\n' | check 0 message
printf 'chore(repo): 建立项目基线\r\n' | check 0 message
for title in 'update' 'feat: 未指定范围' 'misc(ui): 修改界面' 'feat(ui): ' 'fix(api): update'; do
  printf '%s\n' "$title" | check 1 message
done
printf 'PASS: feature branches, push targets, staged paths and commit subjects\n'
