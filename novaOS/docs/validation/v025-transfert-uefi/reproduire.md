# Qualification locale et rejeu · Local qualification and replay

[FR](README.md) · [EN](README.en.md) · [Mesures](mesures.json) · [Régressions](remise.rs)

## Révisions et défaut / revisions and defect

- NovaOS `b98a2e3f97fc2ec564d57fdadb725c4acf58b51e` → `0fc01322d6ac62b7383fa4c23615327c322cdf3a` (arbre `8cb5685b728c73accadd943491e0c8c5d26a3fef`). Seul verrou modifié, NovaDrivers. Révision exécutée sur les deux ISA. La pointe de rapport ajoute les pièces de revue. Vérifier l’identité de toutes les entrées et le nouveau reçu avant réemploi.
- NovaDrivers `627789da558e092657d367536920fa60aaa39afc` → `cc88f55862b0c1f98bc82041ff73ed849abf39b3` (arbre `50b6de84507c1d7937b0f8f283e692d3ad6f27fc`). Deux remplacements nominatifs sous novaOS/user/ethernet-pci, acteur.rs et port.rs. NovaKernel `611a839e372d97808c9aa6c6f798a5481b02779b` inchangé.
- Première introduction retrouvée sur cette lignée NovaDrivers, `38799c105f02494b4f5020d7c0ce185ceec5ed3d`. La méthode privée Fil::appel ne vérifiait que la réussite et la longueur. La réception ordinaire vérifiait déjà son en-tête plus loin. L’arrêt nominal pouvait donc être suivi du solde après une réponse de taille correcte mais de génération différente. [Contre-exemple](ancien.py) exécuté sur les deux ISA hôtes avec le corps exact vérifié aux deux anciennes pointes et transport local fictif. Ancien contrôle accepté pour 7 → 8. Aucun retour altéré observé en invité.
- Nouveau contrôle commun au fil privé de 128 octets. Vérifier opération, réserves d’en-tête et génération, écho intégral pour solde, anneaux, moteurs et prêts, effacement du corps TX, champs variables précis station et PHY. Pour la réception, les contrôles du corps restent dans les décodeurs du parcours. Le gestionnaire privilégié reste l’autorité d’origine. Un écho corrélé ne prouve ni fraîcheur intra-génération de deux messages identiques, ni authenticité cryptographique, ni action matérielle.
- L’arrêt normal consomme le cycle, choisit les champs du profil lié (trois TGP, quatre ALX), vérifie le retour et ne propose qu’ensuite les compteurs RX si les conditions locales le permettent. Quatre est la borne du générateur de ce format privé. Revoir avant extension, refuser tout dépassement. Aucun rejeu local sur réponse incertaine. Une IRQ en attente interdit le solde. Un prêt restant reste compté. Le courtier compare ses propres soldes et peut encore refuser. En absence de MSI ALX, conserver le chemin distinct d’arrêt incomplet, le masque INTx et le refus explicite de restitution. Un retour final perdu ne permet pas de déduire ou d’annuler une décision déjà prise par le courtier. Aucun nouveau droit.

The measured revision above pins two driver replacements. The old private return check accepted length alone after successful transport. An isolated host witness reproduces acceptance of a changed generation using the historical method. No such corruption was observed in guests. The new check validates invariant fields by operation before using results. Receive payload checks remain with their consumers. Normal stop consumes the bound cycle and only offers outstanding balances after a correlated response. Pending IRQ or uncertainty prevents a nominal balance. The separate ALX missing-MSI path stays quarantined. Matching replies cannot distinguish identical messages within a generation, prove hardware completion or undo a broker decision. The unchanged privileged broker remains authoritative.

## Résultats / results

| Contrôle / check | Résultat et portée / scope |
|---|---|
| Darwin ARM64 natif et x86_64 Rosetta, par ISA | 40 tests hôtes réussis, deux ignorés génériques repris séparément avec DMAR et trajets privés. 8 régressions P25-1 et 5 nouvelles réussies. Les 128 positions du retour d’arrêt sont modifiées une par une sur chaque profil. Erreur, taille, mauvais titulaire, époque, soldes non nuls, IRQ et formes de sortie couverts sur hôte. |
| Q35 x86_64 Ring 3 et ArmVirt GICv2 EL0, par invité | Exécution neuve, 384 Mio, sans NIC. 4 cycles TGP, 5 ALX, 18 processus. 4 arrêts complets du modèle, 1 incomplet ALX. Les quatre autres cycles se terminent avant arrêt normal (mort ou génération périmée). 2 restitutions, 7 rétentions. Les 3 demandes terminales refusées après arrêt concernent 2 résidus et 1 absence de MSI. |
| Régression série / serial regression | 30 altérations refusées par lecteur et par ISA. 1 771 lignes BAIL identiques octet pour octet par invité au passage b2f30dcf (sélection du seul préfixe, ordre et fins de ligne conservés). Aucune revendication d’identité des journaux entiers ou des exécutables. |
| Magasins inactifs / inactive stores | Copie unique de chaque profil sous verrou partagé, retrait et libération vérifiés. PK, KEK, db, dbx inchangés, absences incluses. Q35 contrôle aussi SecureBootEnable et CustomMode. Initialisations Q35 admises certdb et VendorKeysNv. Originaux préservés. |
| Assemblage, ABI / assembly and ABI | Neuf fournisseurs verrouillés. 2 tests de filiation successeur et 9 communs réussis, dont refus attendus d’objets et Make parallèle. 9 contrôles ABI et 5 des fiches réussis. 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN. |

Les processus sont réellement isolés en invité. Registres, PHY, trames, interruptions et drainage sont modélisés en RAM. Le test de réponse altérée est synthétique sur hôte. Aucun transfert UEFI exécuté. Aucune campagne physique, UTM, menus Live ou 82574L dédié. Les chemins de démarrage, d’allocation et de traduction sont inchangés. Les points 4/16/32/64/128 Gio n’ont pas été rejoués. Aucun résultat binaire ancien étendu. Avertissement de construction déjà présent dans le témoin P25-1, rust-objcopy ne charge pas libLLVM.dylib lors d’un retrait d’informations de débogage. Les constructions se terminent et les binaires identifiés démarrent. Aucun engagement sur la suppression des informations de débogage. Aucune modification de chaîne.

Each Darwin ISA passed 40 general tests, two separately replayed private cases, eight P25 checks and five new regressions including all stop reply byte positions. Both newly executed 384 MiB guests ran isolated processes with RAM devices and peer. Each returned two leases and retained seven. Serial checks rejected 30 altered traces each. No physical handoff, hardware fault injection, UTM, Live menu, dedicated 82574L or larger memory runs. Boot, allocation and translation paths are unchanged. The existing rust-objcopy debug stripping warning remains. No stripped-image or inherited binary claim.

## Relire les preuves originales / check retained records

Depuis ce dossier, Z désigne la racine des archives, OLD le passage privé b2f30dcf et E ce passage. Vérifier d’abord les manifestes privés correspondants. Les noms historiques sont ceux des dossiers de collecte. Ne publier aucun journal. Les empreintes de journaux et binaires identifient un passage précis. Un nouveau passage doit comparer séparément les verdicts et expliquer tout écart.

From this directory use verified private archive root Z, previous b2f30dcf evidence OLD and this evidence E. Keep logs private. Fresh replay may change paths or process identities. Investigate differences before reuse.

```zsh
set -eu
set -o pipefail
shasum -a 256 -c SHA256SUMS
python3 -B archives.py "$Z" | cmp - archives.json
python3 -B verifier.py "$OLD" "$E" | cmp - mesures.json
```

## Rejouer le laboratoire / replay the laboratory

Commandes exécutées par étapes, regroupées ci-dessous. Ouvrir une session zsh propre à la racine de NovaOS **à la révision mesurée** avec ses références auxiliaires et les neuf magasins voisins complets. REPORT pointe vers ce dossier à la révision de rapport. Chemins physiques absolus. TOP contient OS-build et les reprises OS-worktrees. ID est neuf. LAB désigne le Python virt-firmware qualifié, LIM l’archive Limine, OEM les inventaires ACPI, RAPPORTS les rapports du courtier passif. Vérifier les outils par les empreintes de mesures.json, Rust et Cargo 1.99.1. Voir aussi les [prérequis antérieurs](../v025-passif-cible/resultats/reproduire.md). Ne jamais substituer une entrée manquante.

Réserver 30 Gio au-delà du pic prévu de 20 Gio. Uniquement avec autorisation laboratoire valide et les magasins inactifs vérifiés en lecture seule. Contrôler chaque accès à la copie sous verrou, les bases avant/après, les exceptions admises, le retrait sous verrou même en échec et les originaux. Suspendre sur écart. Vérifier preuves et dépendances avant retrait ciblé des seuls temporaires libérés.

Use a clean measured checkout with auxiliary objects and complete sibling stores. REPORT points here at the reporting revision. Supply physical absolute paths, fresh ID and pinned tools and private inputs as above. Only under valid lab approval. Keep 30 GiB free beyond estimated usage. Require inactive originals, locked copies, per-boot comparisons and locked retirement even on failure. Stop on discrepancies. Preserve evidence before targeted cleanup.

```zsh
set -eu
set -o pipefail
umask 077
: "${TOP:?}" "${ID:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]]
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
test "$(git rev-parse HEAD)" = 0fc01322d6ac62b7383fa4c23615327c322cdf3a
test -z "$(git status --porcelain)"
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
t=$TOP
b=$t/OS-build/NovaOS/$ID
a=$b/evidence
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
v=novaOS/docs/validation/v025-transfert-uefi
g=novaOS/boot/passif-cible
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800

assemble >"$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
run "$py" -B "$F/construire_isolation.py" >"$a/tech-build" 2>&1
(
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --crate-type rlib --crate-name sonde "$g/sonde.rs" -o "$lib/libsonde.rlib"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "sonde=$lib/libsonde.rlib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$n/relecture.rs" -o "$lib/p25"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/p25" --test-threads=1
done
) >"$a/host" 2>&1
(
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$v/remise.rs" -o "$lib/remise"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/remise" --test-threads=1
done
) >"$a/extra" 2>&1
(
"$py" -B "$REPORT/ancien.py" "$P/NovaDrivers" "$b/ancien.rs"
for arch in aarch64 x86_64;do
 "$RUSTC" --edition=2024 --target "$arch-apple-darwin" "$b/ancien.rs" -o "$b/ancien-$arch"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$b/ancien-$arch"
done
) >"$a/ancien"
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

À la pointe de rapport, reconstruire uniquement l’assemblage hors ligne dans un emplacement neuf. Vérifier son reçu, la somme et l’identité des modes et octets par rapport à la révision mesurée hors ajouts de revue et paire reçu/somme. Rebuild only the assembly at the reporting tip, validate the receipt and compare all common entries outside the two receipt files.
