# SPDX-License-Identifier: MIT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
profil=$1;action=$2
[[ "$profil" = net4 || "$profil" = net3 ]]
[[ "$action" = campagne || "$action" = campagne4g ]]
controle
run "$py" -B "$F/construire_isolation.py" "--$profil" >"$a/build" 2>&1

controle
mkdir -p "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
for k in q35 arm;do
 controle
 mkdir "$a/$k";rc=0
 if [[ "$k" = q35 ]];then
 run "$LAB" -B "$V/isolation_q35.py" "$action" >"$a/q35/run" 2>&1 || rc=$?
 controle;test ! -e "$Q/inactif/admission.fd"
 cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
 else
 run "$LAB" -B "$V/isolation_arm.py" "$action" "$LIM" >"$a/arm/run" 2>&1 || rc=$?
 controle;test ! -e "$b/OS-build/iso-arm/admission.fd"
 cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
 fi
 test "$rc" = 0 || { tail -5 "$a/$k/run";exit "$rc"; }
done
for k in q35 arm;do
 isa=Ring3;test "$k" != arm || isa=EL0
 "$LAB" -B "$S/$I/relire.py" "$a/$k/serie.log" "$isa" "$profil" >"$a/$k/bilan"
 "$LAB" -B "$S/$V/tester_$profil.py" "$a/$k/serie.log" "$isa" >"$a/$k/contre"
 "$LAB" -B "$S/$V/tester_isolation.py" "$a/$k/serie.log" "$isa" >"$a/$k/negatifs"
done
controle
