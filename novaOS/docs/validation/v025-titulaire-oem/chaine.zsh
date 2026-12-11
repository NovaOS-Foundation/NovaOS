set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-chaine"
mkdir "$b/chaine-finale"
[[ $(git rev-parse HEAD:components) = $(git rev-parse 6c0ad44b7c6ac0fcff7b9998f15c605532efe723:components) ]]
git diff --quiet 6c0ad44b7c6ac0fcff7b9998f15c605532efe723 -- components
(cd "$O" && TMPDIR="$b/chaine-finale" "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/chaine-finale") >"$a/chaine" 2>&1
espace >> "$a/espace-chaine"
