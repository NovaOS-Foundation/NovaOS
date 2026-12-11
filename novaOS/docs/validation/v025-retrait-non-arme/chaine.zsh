set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-chaine"
mkdir "$b/chaine-finale"
[[ $(git rev-parse HEAD:components) = $(git rev-parse 4c040d120710fff9a0dc04d2aa9a077cc9e3e7cd:components) ]]
git diff --quiet 4c040d120710fff9a0dc04d2aa9a077cc9e3e7cd -- components
(cd "$O" && TMPDIR="$b/chaine-finale" "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/chaine-finale") >"$a/chaine" 2>&1
espace >> "$a/espace-chaine"
