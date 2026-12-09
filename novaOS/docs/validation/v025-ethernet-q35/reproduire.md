# Reproduire et relire · Build and replay

[FR](README.md) · [EN](README.en.md) · [Fiches des PC](machines.md) · [PC sheets](machines.en.md)

## Entrées · Inputs

Depuis le dépôt intégrateur Foundation à la pointe de revue, avec les neuf magasins Git frères disponibles localement. La campagne finale a utilisé les objets de `68ab2631c3437c3228d15f214c6423e516a1426c`. Pour un rejeu, rester à la pointe documentaire qui fournit aussi le manifeste. Le code de campagne est identique. Le [banc historique](../v025-courtier-ethernet/reproduire.md) reste attaché à sa révision. Aucun fournisseur pris à son HEAD par défaut.

Start in the Foundation integrator at the review tip with nine local sibling Git stores. For the measured campaign use the revision above and the summary reader from review. For replay use the documentation tip which also supplies the manifest. Campaign code is identical. The historical harness stays at its own revision. Locks select the providers.

Darwin ARM64, Python de laboratoire 3.12.16 avec virt-firmware 24.11 (`LAB`, chemin absolu), QEMU 11.1.4, LLVM Homebrew 23.1.7, outils Apple, Rust stable 1.99.1 et cible x86_64-unknown-none installés. Fournir l’archive locale Limine 10.8.5 (`LIM`, chemin absolu, SHA contrôlé par chargeur.sh). Aucune installation automatique. Réserver plus de 32 Gio libres, en plus du pic prévu. Les SHA locaux ne sont pas signés.

Use the installed tools above. Supply absolute LAB and LIM paths. The loader recipe checks the archive hash. No automatic installs. Allow over 32 GiB free in addition to the estimated peak. Local hashes are unsigned.

## Assemblage neuf · Fresh assembly

```sh
set -eu
umask 077
: "${LAB:?}" "${LIM:?}"
export PATH="/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
TOP="$(cd ../../.. && pwd -P)"
mkdir -p "$TOP/OS-build/NovaOS"
B="$(mktemp -d "$TOP/OS-build/NovaOS/ethernet-q35.XXXXXXXX")"
S="$B/system"
R="$B/OS-build/vtd-remise-materielle"
D=novaOS/tests/vtd_natif
L=novaOS/docs/validation/v025-ethernet-q35
mkdir -p "$B/tmp" "$R"
export TMPDIR="$B/tmp" CARGO_TARGET_DIR="$R/cargo"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):$PATH"
df -k "$B"
git rev-parse HEAD
python3 -B components/novacoreutils.py assemble ../NovaCoreUtils "$S" \
  --novafs-repo ../NovaFS --novasdk-repo ../NovaSDK --novakernel-repo ../NovaKernel \
  --novadrivers-repo ../NovaDrivers --novashell-repo ../NovaShell --novanet-repo ../NovaNet \
  --novaauth-repo ../NovaAuth --novakeystore-repo ../NovaKeyStore
cd "$S"
python3 -B components/novacoreutils.py check
"$LAB" -B "$D/test_foundation.py"
"$LAB" -B "$D/tester_verrou_foundation.py" -v
(cd "$L" && shasum -a 256 -c SHA256SUMS)
```

## Relecture des pièces privées · Private replay

Sans VM, depuis cette vue complète, avec `PREUVE` pointant sur le dossier des douze observations conservées. Les lecteurs IP utilisent aussi les fichiers NovaNet importés. La synthèse filtrée seule ne permet pas de reconstituer les captures.

No VM. Set PREUVE to the preserved twelve-run directory. IP readers also need the assembled NovaNet files. Filtered results alone cannot reconstruct packet captures.

```sh
: "${PREUVE:?}"
"$LAB" -B "$D/relire_foundation.py" "$PREUVE" >"$B/relecture.json"
cmp "$B/relecture.json" "$PREUVE/resultats.json"
"$LAB" -B "$D/synthese_foundation.py" "$PREUVE" >"$B/synthese.json"
cmp "$B/synthese.json" "$L/observations.json"
```

Les quatre tests du verrou utilisent des octets fictifs. Le témoin valide s’arrête juste avant l’ouverture en écriture. Les refus vérifient le SHA et la politique PK sous verrou. Le test du parent simule deux journaux sans fichier de variables. Ces tests nécessitent les modules du système assemblé et un hôte libre pour le contrôle de charge. Le retrait réel vérifie la disparition de la copie sous verrou. La relecture hors VM vérifie ce journal et sa chaîne.

The four lock tests use fictional bytes. The positive control stops before writable access. Rejections exercise hash and PK policy checks under lock. The parent test simulates two journals without a variable file. Run in the assembly on an idle host for the load check. Live removal checks absence under lock. Offline replay verifies that record and chain.

## Campagne autorisée seulement · Authorised lab only

```sh
python3 -B components/novacoreutils.py run -- sh "$D/chargeur.sh" "$LIM" "$R/limine"
python3 -B components/novacoreutils.py run -- sh -ec \
  'cd novaOS; cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35'
python3 -B components/novacoreutils.py run -- "$LAB" -B "$D/foundation_q35.py" campagne
test -s "$R/retrait.json"
"$LAB" -B "$D/synthese_foundation.py" "$R" >"$B/nouvelle-synthese.json"
df -k "$B"
```

Le [raccord](../../../tests/vtd_natif/foundation_q35.patch) s’applique seulement à deux copies privées sous le répertoire neuf. Le lanceur vérifie leurs empreintes avant et après. Il résout le verrou commun dans OS-worktrees, contrôle aussi son propriétaire, sélectionne uniquement l’original inactif 5M et ajoute les mesures QMP. Les chemins privés du reçu changent avec le répertoire. Comparer les invariants et les verdicts, pas les temps ni les identifiants de démarrage entre exécutions.

The adapter applies only to two temporary copies. The runner checks both input and output hashes, resolves the shared OS-worktrees lock including owner, selects only the inactive 5M original and adds QMP observations. Receipt paths depend on the directory. Compare invariants and outcomes across runs. Times and boot identifiers may vary.

En cas d’erreur, arrêter et conserver le contre-exemple. Vérifier `retrait.json`, la continuité des bases avant/après chaque ouverture, les originaux, la libération du verrou et l’absence de copie. Si le retrait contrôlé échoue, isoler la campagne et soumettre l’écart. Conserver en privé le reçu, les outils et logs utiles, provenance, retrait, résultats et, par scénario, entrées, contrôle, série, trace QEMU et captures. Relire et vérifier les empreintes avant nettoyage ciblé des seuls temporaires sans lecteur, dépendance d’image ou lien entrant. Ne pas conserver les images reproductibles.

On error stop and preserve the counterexample. Check removal, trust continuity around every opening, originals, lock release and absence of the copy. If checked removal fails, isolate and report. Privately retain receipt, tool records, necessary logs, provenance, removal, results and each scenario’s inputs, control record, serial output, QEMU trace and captures. Replay and check hashes before removing only unused temporaries after reader, disk dependency and link checks. Do not retain reproducible images.

## Comparaison des constructions · Build comparison

Pour répéter le différentiel, assembler d’abord avec `--revision 22f0da147b16d42d6440089daaf8cfad025fda77` dans le même chemin neuf. Exécuter uniquement chargeur et construction du noyau ci-dessus. Conserver les empreintes, le reçu et les produits du témoin à part sous le répertoire privé. Libérer les chemins `system` et `cargo` en déplaçant uniquement ces deux sorties neuves hors usage dans ce même espace. Réassembler la révision mesurée au même chemin, réutiliser le même chargeur et reconstruire avec la commande Cargo identique et une cible vide. Comparer les entrées de `novaos.d`, les deux ELF puis les copies dépouillées avec `llvm-objcopy --strip-all`. Ne pas réutiliser un reçu déplacé pour lancer un outil.

For the differential, assemble the baseline revision above first in the same fresh path. Run only the loader and kernel builds. Preserve hashes, receipt and witness products privately. Move only those two idle output directories aside within the private area. Assemble the measured revision at the same path, keep the same loader and repeat the same Cargo command with an empty target. Compare dependency records and inputs, both ELF files and their stripped copies. Never launch tools against a relocated receipt.
