set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-chaine"
mkdir "$b/chaine-finale"
[[ $(git rev-parse HEAD:components) = $(git rev-parse e30e66d8ba2d062b6b4ff25c2443b12abf518db5:components) ]]
git diff --quiet e30e66d8ba2d062b6b4ff25c2443b12abf518db5 -- components
(cd "$O" && TMPDIR="$b/chaine-finale" "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/chaine-finale") >"$a/chaine" 2>&1
espace >> "$a/espace-chaine"
