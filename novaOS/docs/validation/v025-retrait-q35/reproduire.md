# Reproduction et relecture · Build and replay

[FR](README.md) · [EN](README.en.md) · [Résultats / Results](resultats.json)

Les liens Foundation nécessitent un accès privé. Utiliser les neuf magasins locaux verrouillés et les objets historiques auxiliaires de l’intégrateur. Partir de la racine NovaOS à la pointe documentaire de revue pour disposer du lecteur final et des trois synthèses. Les reçus identifient les révisions. Exécuter chaque contrôle à l’emplacement initial de son assemblage.

Foundation links require private access. Use the nine locked local stores and the integrator’s auxiliary history. Start at the NovaOS root on the review documentation tip to get the final reader and all three summaries. Receipts identify revisions. Run checks in the original assembly location.

## Préparation · Setup

Voir les [conditions du banc Foundation](../v025-ethernet-q35/reproduire.md). Fournir le Python de laboratoire et l’archive locale Limine par chemins absolus. Aucun téléchargement. Garder au moins 30 Gio libres, prévoir 12 Gio supplémentaires et satisfaire le seuil de 32 Gio du lanceur. La charge et le verrou sont vérifiés par le banc.

Use the [Foundation prerequisites](../v025-ethernet-q35/reproduire.md) and absolute paths to the lab Python and local Limine archive. Stay offline. Allow 12 GiB of working space above the 30 GiB reserve and meet the runner’s 32 GiB check. The harness checks load and locking.

```sh
set -eu
umask 077
: "${LAB:?}" "${LIM:?}"
export PATH="/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
TOP="$(cd ../../.. && pwd -P)"
mkdir -p "$TOP/OS-build/NovaOS"
B="$(mktemp -d "$TOP/OS-build/NovaOS/retrait-q35.XXXXXXXX")"
S="$B/system"
R="$B/OS-build/vtd-remise-materielle"
D=novaOS/tests/vtd_natif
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
"$LAB" -B "$D/test_retrait_q35.py" -v
"$LAB" -B "$D/test_foundation.py" -v
"$LAB" -B "$D/tester_verrou_foundation.py" -v
```

## Relecture hors VM · Offline replay

Donner par `PREUVE` le répertoire privé qui contient les trois sous-répertoires ci-dessous. Le lecteur historique de chaque première série a échoué après les démarrages et le retrait de la copie. Ne pas remplacer ses journaux. Le lecteur courant rejoue les pièces originales et compare chaque synthèse à sa série propre.

Set `PREUVE` to the private directory containing the three subdirectories below. Each of the two early readers failed after boot observations and copy removal. Preserve those logs. The current reader replays the originals and compares each summary with the corresponding series.

```sh
: "${PREUVE:?}"
L=novaOS/docs/validation/v025-retrait-q35
(cd "$L" && shasum -a 256 -c SHA256SUMS)
for id in 29c05d91 81505647 bornes
do
  p="$PREUVE/observations-$id"
  attendu="$id.json"
  if test "$id" = bornes; then attendu=resultats.json; fi
  "$LAB" -B "$D/relire_retrait.py" "$p" > "$B/relecture-$id.json"
  cmp "$B/relecture-$id.json" "$L/$attendu"
  "$LAB" -B "$D/test_retrait_q35.py" --preuves "$p"
done
```

## Exécution autorisée en laboratoire · Authorised lab run

Référence mesurée le 9 décembre 2026 avec rustc et Cargo 1.99.1, cible x86_64-unknown-none, Limine 10.8.5, QEMU 11.1.4, Python ARM64 3.12.16 et virt-firmware 24.11. Le journal de construction garde l’échec de dépouillement rust-objcopy du script hôte, traité en avertissement (SIGABRT, libLLVM.dylib introuvable). L’étape de préparation utilise llvm-objcopy. Aucun outil mis à jour. La commande finale de collecte était `nominaux`. Pour une campagne complète neuve, choisir `campagne` à sa place dans un espace neuf. Les deux premières séries ont utilisé cette dernière commande à leurs propres révisions.

The 9 December 2026 baseline used the versions above. The build log retains the host build script stripping failure reported as a warning (rust-objcopy SIGABRT, missing libLLVM.dylib). Image preparation uses llvm-objcopy. Tools were left unchanged. The last collection used `nominaux`. For a new full run, select `campagne` instead in a fresh directory. Both early series used that command at their own revisions.

```sh
for cible in aarch64-apple-darwin x86_64-apple-darwin
do
  rustc --edition=2024 --test --target "$cible" \
    novaOS/kernel/src/hardware/physical_dma/suivi_irq.rs -o "$B/suivi-$cible"
  "$B/suivi-$cible"
done
python3 -B components/novacoreutils.py run -- sh "$D/chargeur.sh" "$LIM" "$R/limine"
python3 -B components/novacoreutils.py run -- sh -ec \
  'cd novaOS; cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35'
python3 -B components/novacoreutils.py run -- "$LAB" -B "$D/retrait_q35.py" nominaux
"$LAB" -B "$D/relire_retrait.py" "$R" > "$B/nouveau.json"
cmp "$B/nouveau.json" "$R/resultats.json"
"$LAB" -B "$D/test_retrait_q35.py" --preuves "$R"
df -k "$B"
```

Le [lanceur](../../../tests/vtd_natif/retrait_q35.py) reprend les deux auxiliaires contrôlés de la recette précédente et applique un [raccord](../../../tests/vtd_natif/observer_retrait.patch) à une copie privée du lecteur multi. Les empreintes avant et après sont obligatoires. L’[observateur](../../../tests/vtd_natif/observer_retrait.py) exige l’ELF pilote exact, présent une fois dans le noyau. Si son implantation change, arrêter et revoir les points. Les adresses et la mémoire du profil sont des bornes du banc. Le [lecteur](../../../tests/vtd_natif/relire_retrait.py) vérifie les préfixes des journaux aux arrêts et conserve les contrôles historiques. Les [contre-épreuves](../../../tests/vtd_natif/test_retrait_q35.py) modifient seulement des copies en mémoire. Pour une nouvelle exécution, comparer les invariants. Les corrélations, compteurs, chemins et empreintes peuvent varier.

The [runner](../../../tests/vtd_natif/retrait_q35.py) reuses the two checked helpers and [adapts](../../../tests/vtd_natif/observer_retrait.patch) a private copy of the multi-domain observer. Both hashes are mandatory. The [observer](../../../tests/vtd_natif/observer_retrait.py) requires exactly one copy of the pinned driver ELF inside the kernel. Stop and review the observation points if its layout changes. Addresses and RAM are harness limits. The [reader](../../../tests/vtd_natif/relire_retrait.py) checks log prefixes at stops and keeps the existing checks. [Negative cases](../../../tests/vtd_natif/test_retrait_q35.py) change in-memory copies only. Compare invariants across runs. Correlation values, counters, paths and hashes can vary.

## Conservation · Retention

Une seule copie inactive 5M par campagne. Création, accès, contrôles et retrait sous verrou partagé. Le parent transmet depuis le journal le SHA précédent de la copie. Vérifier `retrait.json`, les originaux, la chaîne avant/après, PK, KEK, db, dbx et la politique à chaque démarrage. Seules initialisations spéciales admises `certdb=04000000` et `VendorKeysNv=01`. Arrêter sur écart, même en cas d’échec de retrait, conserver et signaler la preuve. Ne jamais substituer un magasin actif.

One inactive 5M copy per campaign. Hold the shared lock for creation, access, checks and removal. The parent passes the previous copy hash recorded in the journal. Check `retrait.json`, originals, continuity, PK, KEK, db, dbx and policy around every boot. Only the two special initialisations above are allowed. Stop, preserve evidence and report any discrepancy, including removal failure. Never substitute an active store.

Garder en privé reçus, outils, commandes, provenance, retrait, diagnostics, résultats et par profil `entrees.json`, `controle.json`, `serie.log`, `qemu.log`, `ethernet.pcap`. Vérifier leur relecture, les processus, liens et dépendances des images avant de retirer uniquement les temporaires reproductibles. Ne pas archiver les images ordinaires. Les sommes locales ne sont pas signées.

Keep receipts, tool identities, commands, provenance, removal records, diagnostics, results and the five files per profile listed above in private storage. Verify replay, readers, links and disk dependencies before removing only reproducible working files. Omit ordinary images from the archive. Local hashes are unsigned.
