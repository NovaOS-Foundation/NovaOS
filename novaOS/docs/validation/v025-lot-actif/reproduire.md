# Recette NET4 / NET4 verification

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Relecture des pièces scellées / Sealed evidence

À la racine de l’intégrateur Foundation. Utiliser Python sans optimisation. PREUVES et TEMOIN sont les chemins absolus privés des répertoires `OS-archives/v025-actif-1211` et `OS-archives/v025-reception-finprog-1211`. LAB désigne l’interpréteur du banc dont l’empreinte est dans [outils.sha256](../v025-pcie-autonome/outils.sha256). Les sorties de référence se trouvent sous `reprise`, y compris pour Q35. La relecture ne demande ni image disque ni VM.

Run at the Foundation NovaOS root with unoptimized Python. PREUVES and TEMOIN point to the two private evidence directories above. LAB is the pinned lab interpreter. Use the completed outputs under `reprise` on both architectures. No VM or disk image required.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
: ${PREUVES:?} ${TEMOIN:?} ${LAB:?}
D=novaOS/docs/validation/v025-lot-actif
V=novaOS/tests/vtd_natif
(cd "$D"; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"
 echo '978370bc9bb60c5a6be67374a6fa0a9e980eab8f10e5bd2bbb9e4af02079d123  FIN.sha256' | shasum -a 256 -c -
 shasum -a 256 -c FIN.sha256
 shasum -a 256 -c MANIFESTE
 shasum -a 256 -c produits.sha256)
(cd "$TEMOIN"; shasum -a 256 -c net4-produits.sha256)
cmp "$TEMOIN/net4-produits.sha256" "$D/../v025-reception-retrait/net4-produits.sha256"
shasum -a 256 -c "$PREUVES/verrous-apres"
for n in q35 arm; do
  isa=Ring3
  [[ "$n" != arm ]] || isa=EL0
  s="$PREUVES/net4/$n/serie.log"
  p="$PREUVES/reprise/$n"
  "$LAB" -B "$D/bilan.py" "$s" "$isa" | cmp - "$p/bilan.json"
  "$LAB" -B "$V/lire_pages.py" "$s" "$isa" net4 | cmp - "$p/pages-valides"
  "$LAB" -B "$V/lire_notifications.py" "$s" "$isa" net4 | cmp - "$p/notifications"
  "$LAB" -B "$V/tester_net4.py" "$s" "$isa" | cmp - "$p/contre-valides"
  "$LAB" -B "$V/tester_isolation.py" "$s" "$isa" | cmp - "$p/negatifs-valides"
done
"$LAB" -B "$D/recus.py" "$PREUVES" "$PREUVES/reprise" | cmp - "$D/resultats.json"
PYTHONPATH="$D/../v025-reception-elf" "$LAB" -B "$PREUVES/comparer-2.py" "$PREUVES" "$TEMOIN" | cmp - "$D/segments.json"
```

Le manifeste privé couvre 73 fichiers. SHA-256 `82b6e11d1ac429cb803504c6ed5b19dae2db231bf1b7e5fdf1b0bb983ca20d1b`. FIN.sha256 couvre le manifeste et le reçu de nettoyage. Les cinq ELF du candidat restent nécessaires pour rapprocher les sorties jusqu'à décision de retrait après reproduction indépendante. Les empreintes des fichiers supprimés sous OS-build sont des reçus historiques. Les journaux, chemins locaux et adresses du banc restent privés.

The 73-file private manifest is sealed with its cleanup receipt. Keep the five exact ELF products pending independent replay and a retention decision. References to removed build files record historical input checks. Raw logs, local paths and guest addresses stay private.

## Construction et exécution d’origine / Original build and run

Les scripts figés sont dans PREUVES. Prévoir un répertoire NEUF distinct de toute archive, aucun processus QEMU, verrou partagé libre, magasins inactifs conformes et 30 Gio libres au minimum. La recette impose 50 Gio disponibles aux bornes. Le chemin de construction est le même que pour le témoin. En cas d’occupation, s’arrêter. Les variables LAB et LIM désignent Python et l’archive Limine contrôlés. Les neuf fournisseurs locaux et les caches Rust sont requis. Aucun téléchargement. Les deux lanceurs de VM contrôlent le verrou et les magasins à chaque démarrage.

The frozen launchers require an unused output path NEUF, the same free build location, no QEMU processes, a free shared lock and qualified inactive stores. Keep 30 GiB free, with a stricter 50 GiB launcher threshold. LAB and LIM identify the pinned Python and Limine archive. Nine local providers and warm offline Rust caches are required. The VM scripts enforce per-boot lock and firmware checks.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${NEUF:?} ${LAB:?} ${LIM:?} ${PREUVES:?}
[[ "$NEUF" = /* && ! -e "$NEUF" && ! -L "$NEUF" ]]
export LAB LIM LOT=finprog-v025-1211-net4 ARCHIVE="$NEUF/net4"
export GIT_ALLOW_PROTOCOL=file PYTHONDONTWRITEBYTECODE=1
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" ]]
[[ $(git -C ../NovaKernel rev-parse HEAD) = 0614080cacdba128928cdac3e0678b4a7b15fc59 ]]
shasum -a 256 -c "$PREUVES/verrous-apres"
mkdir "$NEUF"
print -r -- f981d6c75283b33f1fdae0686b705f4e4ecc2178 >"$NEUF/mesure"
zsh "$PREUVES/construire-2.zsh" "$(cat "$NEUF/mesure")"
mkdir "$NEUF/produits"
for cpu in x86_64-unknown-none aarch64-unknown-none-softfloat; do
  mkdir "$NEUF/produits/$cpu"
  cp "$b/iso-$cpu"/{acteur.elf,novaos} "$NEUF/produits/$cpu/"
done
p="$NEUF/produits/x86_64-unknown-none"
llvm-objcopy --strip-all "$p/novaos" "$p/novaos.stripped"
(cd "$NEUF"; shasum -a 256 produits/*/* >produits.sha256)
shasum -a 256 "$b"/iso-*/{novaos,acteur.elf} >"$NEUF/produits-avant"
cmp "$NEUF/produits.sha256" "$PREUVES/produits.sha256"
zsh "$PREUVES/invites-3.zsh" net4 campagne
shasum -a 256 -c "$NEUF/produits-avant"
mkdir "$NEUF/reprise"
LOT=actif-v025-1211 ARCHIVE="$NEUF" zsh "$PREUVES/relire-reprise.zsh"
D=novaOS/docs/validation/v025-lot-actif
for n in q35 arm; do
  isa=Ring3
  [[ "$n" != arm ]] || isa=EL0
  "$LAB" -B "$D/bilan.py" "$NEUF/net4/$n/serie.log" "$isa" >"$NEUF/reprise/$n/bilan.json"
done
"$LAB" -B "$D/recus.py" "$NEUF" "$NEUF/reprise"
```

Avant toute exécution, vérifier les scripts avec le manifeste. En cas de divergence binaire, conserver la première différence et arrêter cette reproduction exacte. Pour un autre démarrage, les mesures temporelles et adresses peuvent varier. Comparer les soldes et les décisions. Après relecture, vérifier les dépendances, lecteurs et images avant de retirer uniquement les temporaires de la nouvelle campagne. Ne jamais réexécuter le nettoyage de l’archive sur un autre lot.

Verify scripts against the manifest first. Preserve and stop on a binary mismatch. Compare balances and decisions across boots as timing and addresses may differ. Verify dependencies, open files and images before removing only the new temporary files. Never apply the archived cleanup to another run.

## Réception / Acceptance

Témoin NET4 de [la réception précédente](../v025-reception-retrait/README.md), NovaOS `9795759833984b54972a5c4169b0a060ad2d6d24` et NovaKernel `94768b06a992f1ad3d3f16d9659a90aa1d41c20b`. Même chemin `finprog-v025-1211-net4` après retrait du témoin. rustc et Cargo 1.99.1, profil release verrouillé hors ligne. Les acteurs sont identiques au témoin et incorporés une fois dans chaque noyau. Les points d’entrée et trois segments chargés changent. Les quatre jeux de permissions restent RW, RX, R, RW. Les différences comptent les octets à indice égal dans chaque segment, écarts de longueur compris. Elles n'identifient pas une cause unique.

Baseline and candidate used the same build location sequentially. Release builds used locked offline inputs. Actor images match the baseline and occur exactly once in their corresponding kernels. Entry points and three loaded segments differ. Segment permissions remain RW, RX, R, RW. Counts compare equal offsets within each segment and include size differences. No single cause or universal equivalence is inferred.

| Produit exécuté / Loaded product | Entrée avant → après / Entry | Écarts RW, RX, R, RW / Differences |
|---|---|---|
| Q35 · novaos.stripped | ffffffff800b82d0 → ffffffff800dd590 | 0 / 998883 / 4305358 / 849 |
| ArmVirt · novaos | ffffffff800ba870 → ffffffff800e0a24 | 0 / 856126 / 3935328 / 436 |

Deux avertissements SIGABRT de rust-objcopy liés au chargement de libLLVM pendant la construction. Les deux compilations se terminent. La passe explicite llvm-objcopy x86 est contrôlée par le reçu du chargeur. Aucune attribution des écarts à ces avertissements. Le préambule Arm signale comme le témoin des échecs de pilotes firmware, dont ArmTrngLib et TPM. Aucune qualification d’entropie ou TPM. L’avertissement pkg_resources du lecteur firmware reste enregistré.

Two rust-objcopy SIGABRT warnings during the build mention libLLVM loading. Both builds completed. The separate x86 llvm-objcopy pass matches the loader receipt. No causal link to the binary differences is claimed. Arm preboot diagnostics including ArmTrngLib and TPM also occur on the baseline. No entropy or TPM qualification. The firmware reader logged its pkg_resources warning.

Les deux premiers brouillons de lanceur ont été écartés avant tout démarrage, l’un contrôlait un dossier avant sa création, l’autre coupait une boucle. La première lecture Arm a été interrompue pendant la pause, les deux séries ont été relues à part. Le premier contrôle annexe attendait à tort un jeu de clés identique. Q35 suit aussi SecureBootEnable et CustomMode. L’inventaire initial masquait la liste des dossiers par celle de la traversée. Correction dans la copie privée et reprise complète avant retrait. Les deux tests de succession suppriment chacun intentionnellement un objet dans une copie jetable. Les diagnostics Git y sont attendus. Les tests de registre 9 + 5 et les deux tests de succession réussissent.

Two discarded drafts checked a missing directory and truncated a loop before any VM launch. The initial Arm reader was interrupted on pause. Both series were reread separately. The initial extra check assumed identical variable sets. Q35 also records SecureBootEnable and CustomMode. An inventory script shadowed its target list. A corrected private copy ran from scratch before cleanup. Both successor tests intentionally remove an object from a disposable repository. Both passed, as did the 9 + 5 registry tests.
