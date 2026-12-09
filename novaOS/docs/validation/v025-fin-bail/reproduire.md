# Révisions et rejeu · Revisions and replay

[FR](README.md) · [EN](README.en.md) · [Banc Q35 / prerequisites](../v025-ethernet-q35/reproduire.md) · [Protocole / protocol](../v025-retrait-q35/reproduire.md)

| Nom / name | NovaOS | Mesure / measurement |
| --- | --- | --- |
| BASE | ee595bf8e8bb9383eaffbe0aaa1c41d30d6d99e4 | témoin / baseline |
| READER | 2bfc4d53cb33750a9719e4f211c5c2d464c96a91 | anciens verrous / old locks |
| TECH | 2215f268a097c8c4f09f11559e0f2b996f817b0a | assemblage, constructions, tests / assembly, builds, tests |
| VM | e3195314470e12c09272c5e6c9d70e8c097c291f | lecteur et cinq invités / reader and five boots |
| HOST | dc9d2d8617fc7f9780335711cdf44aea7cf8cd1b | prêts réels du port logiciel sur modèle / software port loans on model |

| Fournisseur / owner | Parent | Enfant / child | SHA-256 du verrou / lock |
| --- | --- | --- | --- |
| NovaKernel | e4c8cb630538721f04a826566b61831f91e026ed | 3a0cffd1e073dbeed7f86dd9f245c3fa5ce51503 | c5b2c75cf4c14cbab11b2e8d6cf1e5be4e2717696819e2c38d271f42e010f0a9 |
| NovaDrivers | e362d17a641f6885f64853c5bf73e39f9bcebe25 | 9f176eb7f2eeb5cd2a23f44b211a7cbfd9980934 | 174893ddd5d3a3da840cde689c390239ab335adb98a2f138eb54fd3b0d8f192f |

Le format explicite `nova-source-replacements-v2` remonte au verrou antérieur canonique épinglé, y compris le premier successeur Kernel. Chaque étape impose un enfant direct unique et vérifie les deux arbres entiers. Seuls des remplacements nominatifs à rôle et mode constants sont admis. Deux par fournisseur ici. Les sept autres verrous restent identiques. Les bases historiques et notices sont revérifiées. Le reçu engage la chaîne et, côté Drivers, l’objet Git du banc intégrateur. Sommes locales sans signature. Le générateur [successor_lock.py](../../../../components/successor_lock.py) prépare une proposition, seul l’assemblage vérifie toute la chaîne. Conserver les objets intermédiaires.

The explicit format reconstructs the pinned canonical predecessor including the first Kernel successor. Each step requires exactly one parent and checks both full trees. Only named replacements preserving role and mode are accepted, two per supplier here. Seven other locks match. Historical bases and notices are rechecked. The unsigned receipt binds the chain and the integrator fixture Git object for Drivers. The generator only proposes a lock. Keep all intermediate objects for assembly.

READER restitue les deux reçus fournisseurs antérieurs. Sur TECH, six tests du premier successeur, deux suites de chaîne, neuf tests communs dont refus avant Make parallèle, neuf contrôles ABI, 257 lignes, 48 sélecteurs et cinq contrôles des fiches réussis. Une réexportation Python utilisée par les anciens tests a été rétablie avant le commit lecteur. Les échecs Git de lecture des objets retirés des fixtures sont attendus. Les verrous sont constants de TECH à la revue. VM ne change que le lecteur Q35 et son test. HOST ne change que le banc hôte. La documentation et le comparateur n’entrent dans aucune construction. Ne pas attribuer les démarrages à HOST.

READER reproduces both old supplier receipts. TECH passed six original successor tests, two chain suites, nine common tests including parallel Make refusal before delegation, nine ABI checks and five sheet checks, with 257 rows and 48 selectors. A Python re-export used by historical tests was restored before committing READER. Missing fixture object diagnostics are intentional. Locks are constant from TECH through review. VM changes only the Q35 reader and its test. HOST changes only the host fixture. No build consumes the documentation or comparison script. Attribute boots to VM.

## Préparation · Setup

Utiliser des magasins locaux indépendants propres aux révisions indiquées, avec les objets auxiliaires du registre. Définir les cinq noms comme chemins absolus, REPORT comme dossier de ce fichier et REPOS comme parent des neuf fournisseurs. TOP est le parent physique de OS-build et OS-worktrees. Utiliser un répertoire neuf et le même chemin pour les deux constructions. Mesurer l’espace à chaque phase et conserver 30 Gio libres, en prévoyant au moins 12 Gio supplémentaires. Python 3.15.2, rustc et Cargo 1.99.1, LLVM 23.1.7. Les empreintes dépendent des outils et chemins.

Use clean independent local stores at the listed revisions including registry auxiliary objects. Set the five names to absolute paths, REPORT to this directory, REPOS to the parent of the nine suppliers and TOP to the physical parent of OS-build and OS-worktrees. Use a fresh directory and constant build paths. Check space at each stage. Keep 30 GiB free and allow at least 12 GiB extra. Hashes depend on tools and paths.

```sh
set -eu
umask 077
: "${TOP:?}" "${REPOS:?}" "${BASE:?}" "${READER:?}" "${TECH:?}" "${VM:?}" "${HOST:?}" "${REPORT:?}"
B="$TOP/OS-build/NovaOS/bail-20261209"
mkdir "$B"
mkdir "$B/tmp" "$B/before"
df -k "$B"
export TMPDIR="$B/tmp" NOVAOS_TMPDIR="$B/tmp" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
unset CARGO_TARGET_DIR
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
py=$(command -v python3)
S="$B/system"
D=novaOS/tests/vtd_natif
assemble() {
  "$py" -B "$1/components/novacoreutils.py" assemble "$REPOS/NovaCoreUtils" "$S" \
    --novafs-repo "$REPOS/NovaFS" --novasdk-repo "$REPOS/NovaSDK" \
    --novakernel-repo "$REPOS/NovaKernel" --novadrivers-repo "$REPOS/NovaDrivers" \
    --novashell-repo "$REPOS/NovaShell" --novanet-repo "$REPOS/NovaNet" \
    --novaauth-repo "$REPOS/NovaAuth" --novakeystore-repo "$REPOS/NovaKeyStore"
}
run() { (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(git -C "$BASE" rev-parse HEAD)" = ee595bf8e8bb9383eaffbe0aaa1c41d30d6d99e4
test "$(git -C "$READER" rev-parse HEAD)" = 2bfc4d53cb33750a9719e4f211c5c2d464c96a91
test "$(git -C "$TECH" rev-parse HEAD)" = 2215f268a097c8c4f09f11559e0f2b996f817b0a
test "$(git -C "$VM" rev-parse HEAD)" = e3195314470e12c09272c5e6c9d70e8c097c291f
test "$(git -C "$HOST" rev-parse HEAD)" = dc9d2d8617fc7f9780335711cdf44aea7cf8cd1b
"$py" -B "$READER/components/successor_lock.py" kernel "$REPOS/NovaKernel" \
  e4c8cb630538721f04a826566b61831f91e026ed 3a0cffd1e073dbeed7f86dd9f245c3fa5ce51503 \
  novaOS/kernel/src/hardware/physical_dma.rs novaOS/kernel/src/hardware/physical_dma/port_oem.rs > "$B/kernel.json"
"$py" -B "$READER/components/successor_lock.py" drivers "$REPOS/NovaDrivers" \
  e362d17a641f6885f64853c5bf73e39f9bcebe25 9f176eb7f2eeb5cd2a23f44b211a7cbfd9980934 \
  novaOS/tests/ethernet_pci/validation.rs novaOS/user/ethernet-pci/prise.rs > "$B/drivers.json"
cmp "$B/kernel.json" "$TECH/components/novakernel.lock.json"
cmp "$B/drivers.json" "$TECH/components/novadrivers.lock.json"
assemble "$BASE"
run "$py" -B "$D/qualifier_froid.py"
mv "$S" "$B/products" "$B/cargo" "$B/OS-build" "$B/before/"
assemble "$READER"
mv "$S" "$B/legacy"
assemble "$TECH"
run "$py" -B "$D/qualifier_froid.py"
"$py" -B "$REPORT/comparer.py" "$B/before" "$B" > "$B/elf.json"
"$py" -B "$TECH/components/test_novakernel_successor.py" "$REPOS/NovaKernel" "$B"
"$py" -B "$TECH/components/test_successor_chain.py" "$REPOS/NovaKernel" "$REPOS/NovaDrivers" "$B"
"$py" -B "$TECH/components/test_novacoreutils.py" "$REPOS/NovaCoreUtils" "$B" \
  --novafs "$REPOS/NovaFS" --novasdk "$REPOS/NovaSDK" --novakernel "$REPOS/NovaKernel" \
  --novadrivers "$REPOS/NovaDrivers" --novashell "$REPOS/NovaShell" --novanet "$REPOS/NovaNet" \
  --novaauth "$REPOS/NovaAuth" --novakeystore "$REPOS/NovaKeyStore"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$TECH")
mv "$S" "$B/system-tech"
```

## Q35 isolé uniquement · Isolated Q35 only

Fournir LAB (Python 3.12.16 et virt-firmware 24.11), LIM (archive locale Limine 10.8.5) et QEMU 11.1.4. Appliquer le protocole permanent, original inactif en lecture seule, copie unique sous verrou pour toute consultation, contrôle des quatre bases avant et après chaque démarrage, retrait contrôlé même en échec. Aucun accès physique. L’ancien lecteur refuse le pilote courant. Ne jamais substituer une empreinte pour continuer.

Provide LAB (lab Python), LIM (local Limine archive) and QEMU as above. Apply the standing protocol, inactive read-only original, one copy, all accesses locked, four protected databases checked before and after each boot, controlled disposal even on failure. No physical access. The old reader rejects the current driver. Never substitute a digest to continue.

```sh
: "${LAB:?}" "${LIM:?}"
assemble "$VM"
(
  export NOVA_PROFIL_RETRAIT_Q35=retrait-oem
  R="$B/OS-build/vtd-remise-materielle"
  mkdir -p "$R"
  export CARGO_TARGET_DIR="$R/cargo"
  sub=x86_64-unknown-none/release
  run "$LAB" -B "$D/test_implantation_retrait.py" "$B/before/cargo/$sub/novaos" "$B/cargo/$sub/novaos"
  for test in test_retrait_q35 test_foundation tester_verrou_foundation
  do
    run "$LAB" -B "$D/$test.py" -v
  done
  run sh "$D/chargeur.sh" "$LIM" "$R/limine"
  mkdir -p "$R/cargo/$sub"
  cp "$B/products/q35" "$R/cargo/$sub/novaos"
  for driver in "$B/cargo/$sub"/build/novaos-*/out/82574-natif.elf
  do
    dest="$R/cargo/$sub/${driver#"$B/cargo/$sub/"}"
    mkdir -p "$(dirname "$dest")"
    cp "$driver" "$dest"
  done
  run "$LAB" -B "$D/retrait_q35.py" campagne
  "$LAB" -B "$S/$D/relire_retrait.py" "$R" > "$B/relecture.json"
  cmp "$B/relecture.json" "$R/resultats.json"
  "$LAB" -B "$S/$D/test_retrait_q35.py" --preuves "$R"
)
mv "$S" "$B/system-vm"
assemble "$HOST"
run "$py" -B -c 'import sys,pathlib;sys.path.insert(0,"novaOS/tests/ethernet_pci");import hotes;hotes.compiler(pathlib.Path.cwd().parent/"host-final",None)'
for a in aarch64 x86_64
do
  "$B/host-final/$a/validation" fin_bail --nocapture --test-threads=1
  run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" \
    novaOS/kernel/src/hardware/physical_dma/suivi_irq.rs -o "$B/host-final/$a/irq"
  "$B/host-final/$a/irq"
done
df -k "$B"
```

Conserver reçus, outils, journaux utiles, empreintes et contre-exemples en privé. Rejouer le lecteur sur l’archive, vérifier le retrait du magasin et les originaux. Vérifier les dépendances avant suppression des seuls intermédiaires reproductibles. Ne pas archiver les images. Les compteurs et les empreintes des observations peuvent varier.

Keep receipts, tools metadata, relevant logs, hashes and counterexamples private. Replay the archived observations, verify store removal and originals. Check dependencies before removing only reproducible intermediates. Exclude images. Observed counts and hashes can vary.
