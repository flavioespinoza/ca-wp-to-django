#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  TARGET_UID="$(stat -c '%u' /repo)"
  TARGET_GID="$(stat -c '%g' /repo)"
  mkdir -p /tmp/.docs-build /site
  chown -R "${TARGET_UID}:${TARGET_GID}" /tmp/.docs-build /site
  if [ "${TARGET_UID}" -ne 0 ]; then
    export HOME=/tmp
    exec python3 -c '
import os, sys
uid, gid = int(sys.argv[1]), int(sys.argv[2])
os.setgid(gid)
os.setuid(uid)
os.execv("/bin/bash", ["bash", "/repo/scripts/docs/build-docs.sh"])
' "${TARGET_UID}" "${TARGET_GID}"
  fi
fi

rm -rf /tmp/.docs-build
mkdir -p /tmp/.docs-build /site

python3 /repo/scripts/docs/gen_py_stubs.py --root /repo --out /tmp/.docs-build
/opt/docs-node/node_modules/.bin/typedoc --options /repo/typedoc.docs.json
python3 /repo/scripts/docs/extract_scss_docs.py --root /repo --out /tmp/.docs-build

properdocs build -f /repo/mkdocs.docs.yml --strict -d /site

python3 /repo/scripts/docs/check_doc_counts.py \
  --root /repo \
  --site /site \
  --ts-dir /tmp/.docs-build/typescript \
  --scss-dir /tmp/.docs-build/scss \
  --lang all
