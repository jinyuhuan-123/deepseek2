#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
reject() { printf '%s\n' "$1" >&2; exit 1; }
task='^feature/[0-9]{3,}-[a-z0-9]+(-[a-z0-9]+)*$'
case ${1:-} in
  branch)
    [[ ${2:-} =~ $task ]] || reject '只允许在已授权的 feature 分支提交，例如 feature/002-auth。'
    ;;
  push)
    while read -r src oid dst old; do
      # The only direct dev push is the empty bootstrap commit to a new remote.
      if [[ $dst == refs/heads/dev && $src == "$dst" && $old =~ ^0+$ &&
            $oid == edcbadf6cf9adea6b2b8cc4c29de99ee29d3ae01 ]]; then
        continue
      fi
      if [[ $dst == refs/heads/* ]]; then
        [[ $src == "$dst" && ${dst#refs/heads/} =~ $task ]] ||
          reject '仅允许推送同名 feature 分支；禁止推送 main，dev 只能通过 PR 集成。'
        [[ $old =~ ^0+$ ]] || git merge-base --is-ancestor "$old" "$oid" ||
          reject '拒绝非快进推送，请先核对远程分支。'
      fi
    done
    ;;
  paths)
    shopt -s nocasematch
    while IFS= read -r -d '' path; do
      case "/$path" in
        */node_modules/*|*/dist/*|*/build/*|*/.venv/*|*/.superpowers/*|*/mysql-data/*|*/.claude/settings.local.json)
          reject "不能提交本地配置或生成目录：$path" ;;
      esac
      case ${path##*/} in
        .env.example) ;;
        .env|.env.*|*.pem|*.key|*.p12|*.pfx|credentials.json|id_rsa|id_ed25519)
          reject "不能提交凭据文件：$path" ;;
      esac
    done
    ;;
  message)
    title=''
    IFS= read -r title || [[ -n $title ]] || reject '提交信息不能为空。'
    title=${title%$'\r'}
    format='^(feat|fix|docs|style|refactor|perf|test|chore|build|ci|revert)\([a-z0-9-]+\): [^[:space:]].*$'
    [[ $title =~ $format ]] || reject '提交标题格式：feat(scope): 中文描述'
    # Match a UTF-8 CJK unified ideograph (U+4E00 to U+9FFF) in byte mode.
    chinese=$'(\xe4[\xb8-\xbf]|[\xe5-\xe9][\x80-\xbf])[\x80-\xbf]'
    [[ $title =~ $chinese ]] || reject '提交标题必须有中文描述。'
    ;;
  *) printf 'usage: check-policy.sh branch NAME | paths | message | push\n' >&2; exit 2 ;;
esac
