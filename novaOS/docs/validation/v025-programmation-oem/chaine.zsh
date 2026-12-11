set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-chaine"
mkdir "$b/chaine-finale"
[[ $(git rev-parse HEAD:components) = $(git rev-parse a47a420a4d7cd8193698f2c46e7ee809c5c16466:components) ]]
git diff --quiet a47a420a4d7cd8193698f2c46e7ee809c5c16466 -- components
(cd "$O" && TMPDIR="$b/chaine-finale" "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/chaine-finale") >"$a/chaine" 2>&1
espace >> "$a/espace-chaine"
