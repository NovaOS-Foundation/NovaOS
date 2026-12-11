#!/bin/zsh
# SPDX-License-Identifier: MIT
set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
cmp "$a/recu.json" "$a/net4/tech.json"
D=$b-net4/system
cmp "$a/recu.json" "$D/components/.novacoreutils.json"
for f in isolation_q35 lire_pages lire_notifications tester_isolation;do
 cmp "$V/$f.py" "$D/$V/$f.py"
done
for k in q35 arm; do
 isa=Ring3;test "$k" != arm || isa=EL0
 out=$a/net4/$k
 "$LAB" -B "$D/$V/lire_pages.py" "$out/serie.log" "$isa" net4 >"$out/pages-valides"
 "$LAB" -B "$V/tester_net4.py" "$out/serie.log" "$isa" >"$out/contre-valides"
 "$LAB" -B "$D/$V/tester_isolation.py" "$out/serie.log" "$isa" >"$out/negatifs-valides"
 "$LAB" -B "$D/$V/lire_notifications.py" "$out/serie.log" "$isa" net4 >"$out/notifications"
done
