#!/bin/zsh
set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D=novaOS/docs/validation/v025-reservation-oem
J=novaOS/docs/validation/v025-irq82574
export ID="$LOT" PREUVES="$ARCHIVE/q35"
export NOVA_PROFIL_RETRAIT_Q35=irq82574
test ! -e "$PREUVES"
controle
(cd "$J"; shasum -a 256 -c LANCEMENT)
shasum -a 256 "$D/q35.py" "$D/q35.zsh" "$J/campagne.py" >"$ARCHIVE/fige-q35"
"$py" -B "$D/q35.py" campagne
shasum -a 256 -c "$ARCHIVE/fige-q35"
(cd "$J"; shasum -a 256 -c LANCEMENT)
controle
export PYTHONPATH=$t/OS-build/NovaOS/$ID-complet/system/novaOS/tests/ethernet_v1
"$LAB" -B "$D/q35.py" relire "$PREUVES" | cmp - "$PREUVES/resultats.json"
"$LAB" -B "$V/lire_avis_82574.py" "$PREUVES" | cmp - "$PREUVES/avis.json"
for groupe in complet tardif matrice;do
    cmp "$ARCHIVE/recu.json" "$PREUVES/$groupe/preuves/tech.json"
    test ! -e "$t/OS-build/NovaOS/$ID-$groupe/OS-build/vtd-remise-materielle/inactif/admission.fd"
done
controle
