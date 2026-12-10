# Qualification du 10 décembre · Qualification and replay

[FR](README.md) · [EN](README.en.md) · [Mesures filtrées / filtered measurements](mesures.json) · [Tests](relecture.rs)

## Révisions / revisions

- NovaOS témoin / baseline `4e57431d890a75e91b6e2ca2d736c05ecbdc739e`. NovaDrivers `47431f0f910694e1ab6a755df5bb16928d593032`. Assemblage et construction des deux ISA. Baseline compiled only.
- NovaOS mesuré / executed `b2f30dcf5c37de29fca37745488861fda865c1ee`. Verrou successeur NovaDrivers → `627789da558e092657d367536920fa60aaa39afc`, enfant direct. Exactement acteur.rs, port.rs et registres.rs remplacés. NovaKernel `611a839e372d97808c9aa6c6f798a5481b02779b` unchanged. Huit autres verrous identiques. La pointe de rapport ajoute uniquement les pièces de revue de ce dossier. Contrôler le nouveau reçu et l'identité des entrées avant réemploi. No guest execution attributed to the reporting tip.
- Les empreintes des acteurs, noyaux, reçus et journaux identifient le passage. Chemins et identités de processus peuvent varier. Hashes identify this run. Compare semantics separately on replay.

## Contrôles distincts / separate results

| Périmètre / scope | Résultat observé / observed |
|---|---|
| Darwin ARM64 natif et x86_64 Rosetta, par ISA / each | 40 tests hôtes réussis, deux réservés exécutés séparément sur DMAR et trajets privés. 8 nouveaux réussis. Relecture de texte, géométrie conditionnelle, lots, erreurs et quarantaine locale. Host uncertainty injection only. |
| Trajets / paths | Sortie identique au [relevé historique](../../v025-trajets/trajets.json) sur ses propres entrées. 40 TGP et 30 ALX refusés. No new topology measurement. |
| Assemblage / assembly | 2 tests de chaîne successeur et 9 communs réussis, y compris les refus d’objets et Make parallèle. Expected missing-object diagnostics in negative cases. |
| ABI et fiches / registry | 9 + 5 réussis, 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN. |
| Invités / guests | Q35 x86_64 Ring 3 et ArmVirt GICv2 AArch64 EL0, 384 Mio chacun. Par invité, 9 cycles, 18 processus, 9 retours complets de l’opération 5. TGP 4 cycles, ALX 5. Each profile returns one nominal lease after 257 deliveries. Seven retained per guest across driver failure, stale generation, residual loan and missing MSI on ALX with INTx masked. |
| Lecteur série / serial reader | 30 altérations refusées par architecture. Synthetic negatives, no extra boots. |
| Magasins inactifs / inactive stores | Une copie par campagne sous verrou. États PK, KEK, db, dbx inchangés, absences incluses. Q35 vérifie aussi SecureBootEnable et CustomMode et admet les seules initialisations prévues certdb et VendorKeysNv. Retrait et libération vérifiés. No physical firmware inference. |

Le noyau et ses processus s’exécutent en invité. Les registres, le PHY, les échanges et le drainage de ces scénarios sont modélisés en RAM. La rotation ne démontre ni émission sur câble ni arrêt d’un moteur DMA réel. La perte du retour de soumission est exercée sur hôte. Les doubles bornes et handles non affichés de la relecture photographique sont des fixtures. Aucune signature du démarrage. Aucun essai Live, UTM, menu, 82574L dédié ou nouvelle campagne physique. Aucun changement de traduction ou d’allocation justifiant les points 4/16/32/64/128 Gio. Aucune qualification binaire ancienne étendue. Avertissements de compilation sans échec, dont import inutilisé.

Real isolated guest execution uses RAM devices, synthetic PHY, delivery and drain. No link, DMA stop or hardware admission follows. The missing submission reply test runs on host. Repeated bounds and non-displayed handles are fixtures. No Live, UTM, boot menu, dedicated 82574L or new physical run. Allocation and translation unchanged, larger memory points omitted. No inherited binary claim. Builds completed with warnings including an unused import.

## Relecture des pièces conservées / retained evidence

Depuis ce dossier, E désigne la copie privée déjà vérifiée. Le lecteur rapproche les empreintes des originaux, constructions, reçus, bilans et séries. Il complète la comparaison visuelle et les lecteurs du banc. Le premier essai du lecteur de rapport attendait quatre champs partout. Q35 en consigne six. La régression contrôle les deux ensembles exacts et refuse les mutations. The initial report reader assumed four fields on both machines. Check all six Q35 fields and all four Arm fields, including equality across each boot.

```sh
shasum -a 256 -c SHA256SUMS
python3 -B test_verifier.py
python3 -B verifier.py "$E" | cmp - mesures.json
```

## Nouveau passage privé / fresh private run

Recette zsh ci-dessous, syntaxe vérifiée. Les commandes de campagne ont été exécutées par étapes. Le lecteur d’archive ci-dessus cible les pièces originales. Pour rejouer, conserver de nouvelles preuves à part. Partir d’une vue propre de la révision mesurée avec objets auxiliaires, neuf magasins frères, outils identifiés dans mesures.json (Rust/Cargo 1.99.1, hors ligne). Pour le témoin, exécuter uniquement assemblage et construction sur sa propre vue dans un autre espace neuf. Voir les [prérequis du banc](../../v025-obstacles/reproduire.md). Chemins physiques absolus. TOP contient OS-build et les reprises du banc. ID inédit. LAB est le Python virt-firmware, LIM l’archive Limine, OEM et RAPPORTS les entrées privées ACPI et courtier. En cas d’absence laisser le contrôle non exécuté.

Run only under valid laboratory approval. Use the measured checkout and physical absolute paths. Supply TOP, fresh ID, LAB, LIM, OEM and RAPPORTS as above. Use separate fresh paths for baseline assembly and compilation. Never substitute missing private records. Keep all logs private. Check tool hashes, inactive read-only originals and shared lock before starting. Check protected states on each boot and remove the single copy per campaign under lock even on failure. Stop on discrepancy. Maintain 30 GiB free beyond working usage (20 GiB allowance). Verify and retain minimal evidence before removing only unneeded replay intermediates after dependency checks. No physical media.

Avant tout passage, vérifier outils, originaux inactifs en lecture seule et verrou partagé. Chaque accès aux copies, contrôles et retrait compris, relève du protocole verrouillé. Arrêter sur écart, contrôler les originaux et la libération même en échec. Maintenir 30 Gio libres au-delà des travaux (prévoir 20 Gio). Après vérification des preuves et dépendances, retirer uniquement les intermédiaires reproductibles sans lecteur. Aucun support physique.

```zsh
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]]
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
test "$(git rev-parse HEAD)" = b2f30dcf5c37de29fca37745488861fda865c1ee
test -z "$(git status --porcelain)"
t=$TOP
b=$t/OS-build/NovaOS/$ID
a=$b/evidence
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
g=novaOS/boot/passif-cible
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800

assemble > "$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
run "$py" -B "$F/construire_isolation.py" > "$a/tech-build" 2>&1
(
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --crate-type rlib --crate-name sonde "$g/sonde.rs" -o "$lib/libsonde.rlib"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "sonde=$lib/libsonde.rlib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$n/relecture.rs" -o "$lib/p25"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/p25" --test-threads=1
done
) > "$a/host" 2>&1
O=$PWD
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$b/OS-build/host" >"$a/dmar" 2>&1 || exit 11
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$b/OS-build/host" >"$a/trajets.json" 2>"$a/trajets.err" || exit 12
cmp "$a/trajets.json" "${m%/*}/v025-trajets/trajets.json" || exit 13
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || exit 14
mkdir "$b/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/gates" >"$a/chaine" 2>&1 || exit 15
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$b/gates" --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore" >"$a/communs" 2>&1 || exit 16

D=novaOS/tests/vtd_natif
Q="$b/OS-build/vtd-remise-materielle"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
mkdir "$Q" "$a/q35" "$a/arm"
run sh "$D/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1 || exit 20
run "$LAB" -B "$D/isolation_q35.py" campagne >"$a/q35/run" 2>&1 || exit 21
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/q35/serie.log" >"$a/q35/negatifs" 2>&1 || exit 22
run "$LAB" -B "$D/isolation_arm.py" campagne "$LIM" >"$a/arm/run" 2>&1 || exit 23
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/arm/serie.log" EL0 >"$a/arm/negatifs" 2>&1 || exit 24
df -k .;du -sk "$b"
cat "$a"/{q35,arm}/negatifs
```
