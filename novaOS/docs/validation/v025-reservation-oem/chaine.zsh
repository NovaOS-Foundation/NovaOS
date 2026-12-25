set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-chaine"
mkdir "$b/chaine-finale"
[[ $(git rev-parse HEAD:components) = $(git rev-parse a9cbdce8908c38ea248e7874cb162c9166383725:components) ]]
git diff --quiet a9cbdce8908c38ea248e7874cb162c9166383725 -- components
(cd "$O" && TMPDIR="$b/chaine-finale" "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/chaine-finale") >"$a/chaine" 2>&1
espace >> "$a/espace-chaine"
