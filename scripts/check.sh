#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case ${1:-} in
  08) exec bash tests/policy.sh ;;
  09|09-local) ;;
  *) printf 'Usage: bash scripts/check.sh {08|09-local|09}\n' >&2; exit 2 ;;
esac
bash tests/policy.sh
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
cd backend
if [[ -x .venv/Scripts/python.exe ]]; then
  py=.venv/Scripts/python.exe
elif [[ -x .venv/bin/python ]]; then
  py=.venv/bin/python
else
  printf 'Missing backend/.venv. Create the project virtual environment first.\n' >&2
  exit 1
fi
"$py" -m ruff check app tests migrations
"$py" -m pytest -q -m 'not mysql'
if [[ $1 == 09 ]]; then
  : "${TEST_DATABASE_URL:?Full verification requires a dedicated empty local student_chat_test database}"
  "$py" -m pytest -q -m mysql
else
  printf '09-local only: MySQL migration round trip NOT run.\n'
fi
