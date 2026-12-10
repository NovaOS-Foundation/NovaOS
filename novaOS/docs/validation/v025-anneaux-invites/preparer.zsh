# SPDX-License-Identifier: MIT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
assemble "$rev" "$S" >"$a/assemble" 2>&1
cp "$S/components/.novacoreutils.json" "$a/tech.json"
(cd "$S";"$py" -B components/novacoreutils.py check) >"$a/check" 2>&1
