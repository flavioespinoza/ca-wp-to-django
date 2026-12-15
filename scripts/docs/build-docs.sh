#!/usr/bin/env bash
set -euo pipefail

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
