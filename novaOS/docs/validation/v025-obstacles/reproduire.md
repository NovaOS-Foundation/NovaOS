# Rejeu privé · Private replay

[FR](README.md) · [EN](README.en.md) · [Versions, empreintes des outils et prérequis / pinned tools and prerequisites](../v025-trajets/reproduire.md)

Même outillage vérifié par SHA-256 que le lot précédent. Session zsh neuve sur Darwin ARM64 avec Rosetta. Utiliser des magasins locaux sans remplacement ni téléchargement. TOP contient OS-build et OS-worktrees avec leurs reprises nécessaires, P contient les neuf fournisseurs. BASE, TECH et READER désignent des vues Git propres de NovaOS aux trois SHA testés ci-dessous avec objets auxiliaires du registre. REPORT est ce dossier à la pointe documentaire. ID est un nom de passage neuf. Tous les chemins sont physiques et absolus. R05, RAPPORTS et OEM sont les archives privées vérifiées de population, du courtier passif et des ZIP ACPI. LAB désigne le Python virt-firmware qualifié et LIM l’archive Limine épinglée. Les preuves nécessitant une entrée manquante restent non exécutées. Ne pas substituer de capture. Ne publier aucun journal.

Same SHA-256 verified tools as the preceding lot. Fresh Darwin ARM64 zsh session with Rosetta. Use complete offline stores and absolute physical paths. TOP contains OS-build and retained OS-worktrees prerequisites. P holds the nine suppliers. BASE, TECH and READER are clean Git views at the three checked revisions with auxiliary registry objects. REPORT points here at the reporting tip. Choose a fresh ID. R05, RAPPORTS and OEM are verified private population, passive broker and ACPI ZIP records. LAB selects the qualified virt-firmware Python and LIM the pinned Limine archive. Missing inputs leave dependent checks unrun. Keep all logs private.

**Avant exécution / Before running.** Uniquement avec autorisation laboratoire valide et les magasins inactifs qualifiés. Vérifier leurs originaux en lecture seule et la disponibilité du verrou partagé. Les recettes doivent garder chaque accès à la copie sous verrou, comparer PK/KEK/db/dbx autour de chaque démarrage, limiter les différences admises et retirer la copie sous verrou, même en échec. Aucun accès à un magasin actif. Réserver 30 Gio hors pic prévu de 20 Gio. Arrêter en cas d’écart. / Only under valid lab approval. Verify inactive read-only originals and shared lock. Keep all copy access under lock, compare protected variables before and after each boot, enforce permitted changes and remove the copy under lock even on failure. Never use an active store. Maintain 30 GiB beyond the estimated 20 GiB peak. Stop on discrepancy.

Le bloc ordonne les commandes utiles au rejeu. Le témoin START doit échouer à la base. Le profil de lecture cuivre s’applique uniquement à la seconde campagne Q35. / Ordered replay. The START witness must fail at baseline. The copper observation profile applies only to the second Q35 campaign.

```zsh
set -eu
umask 077
: "${TOP:?}" "${P:?}" "${BASE:?}" "${TECH:?}" "${R05:?}" "${OEM:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}" "${ID:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]]
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
test "$(git -C "$BASE" rev-parse HEAD)" = 7d8691b9ce3226976346a85913119e22bc3e1ff9
test "$(git -C "$TECH" rev-parse HEAD)" = 4d6bffc16dc4b697c01e8a1fbe3cec79ddfdac02
test "$(git -C "$READER" rev-parse HEAD)" = 283316536e65125a78cdf60413ab4d1d736eaeca
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
B="$TOP/OS-build/NovaOS/$ID"
S="$B/system"
D=novaOS/tests/vtd_natif
Q="$B/OS-build/vtd-remise-materielle"
E="$B/evidence"
df -k "$TOP/OS-build"
# Estimation de ce passage / Estimate for this run. Maintain 30 GiB free throughout.
test "$(df -k "$TOP/OS-build" | awk 'END{print $4}')" -ge 52428800
mkdir "$B"
mkdir "$E" "$B/before" "$B/tmp" "$B/gates"
export TMPDIR="$B/tmp" NOVAOS_TMPDIR="$B/tmp"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
py=$(command -v python3)
assemble() {
  (cd "$1" && "$py" -B components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" \
    --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
    --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
    --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
    --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore")
}
run() { (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
assemble "$BASE"
run "$py" -B "$D/qualifier_froid.py"
mv "$S" "$B/products" "$B/cargo" "$B/OS-build" "$B/before/"
df -k "$B"
O="$TECH"
cd "$O"
F=novaOS/tests/ethernet_pci
V=novaOS/docs/validation/v025-trajets
R="$E"
usage(){ df -k "$B"; test "$(df -k "$B" | awk 'END{print $4}')" -ge 31457280; }
cat > "$B/start.rs" <<'RS'
use ethernet_pci::{phy::donnee_lue,selection::Profil};
#[test] fn alx_start_encore_arme(){
 assert_eq!(donnee_lue(Profil::AlxB0,4,0x07a40007),Ok(None));
}
RS
for a in aarch64 x86_64;do
 p="$B/before/products/host/$a"
 (cd "$B/before/system" && "$py" -B components/novacoreutils.py run -- "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" -L "$p" --extern ethernet_pci="$p/libethernet_pci.rlib" "$B/start.rs" -o "$B/gates/avant-$a")
 rc=0
 "$B/gates/avant-$a" > "$E/avant-$a" 2>&1 || rc=$?
 test "$rc" = 101
 grep -F 'Ok(Some(7))' "$E/avant-$a"
done
assemble "$TECH"
cp "$S/components/.novacoreutils.json" "$E/tech.json"
run "$py" -B "$D/qualifier_froid.py"
run "$py" -B "$F/construire_isolation.py"
usage
for a in aarch64 x86_64;do
 run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" novaOS/boot/diagnostic-5u/lib.rs -o "$B/unites-$a"
 "$B/unites-$a" > "$R/diag-$a"
 run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" novaOS/kernel/src/hardware/physical_dma/suivi_irq.rs -o "$B/gates/irq-$a"
 "$B/gates/irq-$a" > "$R/irq-$a"
 run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" -L "$B/products/host/$a" --extern ethernet_pci="$B/products/host/$a/libethernet_pci.rlib" "$B/start.rs" -o "$B/start-$a"
 "$B/start-$a" > "$R/correction-$a"
 cp "$B/products/host/$a/validation.txt" "$R/tests-$a"
done
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") > "$R/abi-tech" 2>&1
run "$py" -B "$F/population_partage.py" "$R05" > "$E/population"
cmp "$E/population" "$S/$F/population_partage.txt"
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$B/products/host" > "$E/dmar"
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$B/products/host" > "$E/trajets.json"
cmp "$E/trajets.json" "$V/trajets.json"
"$py" -B components/test_novakernel_successor.py "$P/NovaKernel" "$B/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$B/gates"
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$B/gates" \
  --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" \
  --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" \
  --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore"
usage
usage
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
mkdir -p "$Q" "$E/guest-banc" "$E/guest-arm" "$B/iso-done"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
run sh "$D/chargeur.sh" "$LIM" "$Q/limine"
run "$LAB" -B "$D/isolation_q35.py" campagne
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$E/guest-banc/"
"$LAB" -B "$S/$D/tester_isolation.py" "$E/guest-banc/serie.log"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
mv "$Q" "$B/auxiliaires" "$B/iso-done/"
usage
run "$LAB" -B "$D/isolation_arm.py" campagne "$LIM"
cp "$B/OS-build/iso-arm/"{controle.json,serie.log,qemu.log} "$E/guest-arm/"
"$LAB" -B "$S/$D/tester_isolation.py" "$E/guest-arm/serie.log" EL0
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
usage
mkdir "$B/tech"
mv "$S" "$B/tech/"
assemble "$READER"
cp "$S/components/.novacoreutils.json" "$E/lecteur.json"
usage
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=cuivre
mkdir -p "$Q"
run "$LAB" -B "$D/tester_implantation_cuivre.py" "$B/before" "$B"
for t in test_retrait_q35 test_foundation tester_verrou_foundation
do
  run "$LAB" -B "$D/$t.py"
done
run sh "$D/chargeur.sh" "$LIM" "$Q/limine"
sub=x86_64-unknown-none/release
mkdir -p "$Q/cargo/$sub"
cp "$B/products/q35" "$Q/cargo/$sub/novaos"
for driver in "$B/cargo/$sub"/build/novaos-*/out/82574-natif.elf
do
  dest="$Q/cargo/$sub/${driver#"$B/cargo/$sub/"}"
  mkdir -p "$(dirname "$dest")"
  cp "$driver" "$dest"
done
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
run "$LAB" -B "$D/retrait_q35.py" acquits
test ! -e "$Q/inactif/admission.fd"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
"$LAB" -B "$S/$D/relire_acquits.py" "$Q" > "$E/relecture-qi"
"$LAB" -B "$S/$D/relire_retrait.py" "$Q" > "$E/relecture-retrait"
"$LAB" -B "$S/$D/test_retrait_q35.py" --preuves "$Q"
mkdir "$E/observations"
cp "$Q"/{provenance,retrait,resultats}.json "$E/observations/"
for m in multi-msi multi-msix multi-faute multi-piloteperdu irqinattendue
do
  mkdir "$E/observations/$m"
  cp "$Q/$m"/{controle.json,entrees.json,ethernet.pcap,qemu.log,serie.log} "$E/observations/$m/"
done

usage
run "$py" -B "$F/decodeurs_observes.py" "$RAPPORTS" "$B/products/host" > "$E/decodeurs.json"
cmp "$E/decodeurs.json" novaOS/docs/validation/v025-isolation/decodeurs.json
"$py" -B "$REPORT/test_diagnostic.py"
"$py" -B "$REPORT/diagnostic.py" archives "$S" "$RAPPORTS" "$OEM" > "$E/constats.json"
cmp "$E/constats.json" "$REPORT/constats.json"
"$LAB" -B "$REPORT/verifier.py" "$B" "$E" > "$E/mesures.json"
usage
```

Exemples synthétiques sans accès matériel / synthetic offline examples. Le premier chevauche la seconde moitié du BAR historique. Le second place la fin de table dans la page passive, avec PBA hors de cette page. / The first overlaps the second half of the historical BAR. The second crosses into the passive page with a separate PBA.

```sh
python3 -B "$REPORT/diagnostic.py" lgmr 0x84410001
python3 -B "$REPORT/diagnostic.py" msix 0xf08 0x2000
```

Comparer le détail à [mesures.json](mesures.json). Les empreintes de supports peuvent varier à la reconstruction. Une implantation inconnue reste bloquante. Pour les preuves conservées sans images, relire les séries avec tester_isolation.py (ajouter EL0 pour Arm), les traces Q35 avec les deux lecteurs et test_retrait_q35.py --preuves sur observations, sous le profil cuivre. Le comparateur ELF nécessite les produits avant retrait. Le diagnostic fonctionne aussi sur nombres explicites sans aucun accès matériel. Une géométrie acceptée laisse toujours admission à faux.

À la pointe du rapport, refaire l’assemblage hors ligne, vérifier son reçu et comparer les compositions complètes (chemins, modes, tailles, SHA-256). Contrôler les différences de reçus liées à la révision, aux objets historiques et aux voisins recalculés. Exiger les deux seuls fichiers du lecteur entre TECH et READER, puis ce seul dossier supplémentaire. Refaire le registre à index privé et la lecture hors ligne. Contrôler le manifeste. Conserver les preuves minimales hors du temporaire et vérifier leur reprise, les magasins, les processus, les chaînes d’images et dépendances avant retrait ciblé. Mesurer l’espace final.

Compare details with the measurements. Media digests may change on rebuild. Unknown layouts remain blocking. For retained evidence use tester_isolation.py on the serial logs (append EL0 for Arm) and both Q35 readers plus test_retrait_q35.py --preuves on observations under the copper profile. ELF comparison needs the products before removal. Offline numeric decoding always leaves admission false.

Reassemble the reporting tip offline and verify its receipt. Compare paths, modes, sizes and digests, including justified receipt changes for revision, historical objects and recomputed neighbours. Require only two reader files from TECH to READER and only this added directory thereafter. Repeat private-index registry and offline readings. Check the manifest. Verify minimal durable evidence, recovery, stores, processes, image chains and dependencies before targeted cleanup and final free-space measurement.
