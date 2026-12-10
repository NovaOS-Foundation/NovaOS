# SPDX-License-Identifier: MIT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
export PYTHONPATH=$S/novaOS/tests/ethernet_v1
case "$1" in
stockage)
 for mode in nvme ahci;do
   controle
   rc=0
   run "$LAB" -B novaOS/tests/efi_cooperation/suite.py "$mode" campagne >"$a/run-$mode" 2>&1 || rc=$?
   controle
   test ! -e "$b/OS-build/suite_$mode-campagne/inactif/admission.fd"
   test "$rc" = 0
   "$py" -B "$H/conserver.py" "$b/OS-build" "$a" "suite_$mode-campagne"
 done
 "$LAB" -B "$I/temoins.py" stockage "$a" >"$a/stockage.json"
 ;;
carte)
 export CARGO_TARGET_DIR=$Q/cargo NOVA_PROFIL_RETRAIT_Q35=bail5
 controle
 rc=0
 run "$LAB" -B "$V/bail_q35.py" campagne >"$a/run-82574" 2>&1 || rc=$?
 controle
 test ! -e "$Q/inactif/admission.fd"
 test "$rc" = 0
 "$LAB" -B "$I/temoins.py" conserver "$a" "$b"
 "$LAB" -B "$V/test_relire_bail.py" "$a/preuves" >"$a/negatifs"
 "$LAB" -B "$I/temoins.py" carte "$a" >"$a/carte.json"
 ;;
*) exit 2;;
esac
controle
