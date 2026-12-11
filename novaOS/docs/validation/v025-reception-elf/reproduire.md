# Reproduire la réception ELF / Reproduce the ELF acceptance review

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Vérification hors ligne / Offline verification

Depuis la racine de NovaOS au commit de cette recette, avec NovaKernel voisin, Python sans optimisation, llvm-nm et llvm-objdump 23.1.7. PREUVES désigne l'archive privée en lecture seule `v025-reception-elf-1211`. Les fichiers publiables ne contiennent ni les ELF ni les captures. Les douze ELF bruts et dix dérivés restent dans l'archive pour contrôler la réserve, jusqu'à décision de réception.

From the NovaOS recipe commit with the adjacent NovaKernel store, unoptimized Python and LLVM 23.1.7 tools. PREUVES points to the read-only private evidence directory. Keep the twelve raw files and ten stripped counterparts there until disposition of this review. The repository excludes guest binaries and captures.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
v=novaOS/docs/validation
D=$v/v025-reception-elf
J=$v/v025-programmation-oem
Q7=$v/v025-liaison-remise
Q8=$v/v025-reservation-oem
I=$v/v025-anneaux-invites
py=/opt/homebrew/bin/python3
(cd "$D"; shasum -a 256 -c SHA256SUMS)
: ${PREUVES:?}
(cd "$PREUVES"; echo '20509ebda290d235763d1f12430bcc61f884fb81395dee3b288d47f95619c76d  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c FIN.sha256
 shasum -a 256 -c MANIFESTE)
"$py" -B -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["produits"],sort_keys=True,indent=2))' "$J/resultats.json" | cmp - "$PREUVES/produits.json"
"$py" -B "$Q8/elf.py" "$PREUVES" | cmp - "$PREUVES/produits.json"
"$py" -B "$D/analyser.py" "$PREUVES/corrigeBuild" "$PREUVES/candidatBuild" "$PREUVES/produits.json" | cmp - "$D/segments.json"
"$py" -B "$D/attribuer.py" "$PREUVES" ../NovaKernel | cmp - "$PREUVES/attribution3.json"
"$py" -B "$D/verifier.py" "$PREUVES" ../NovaKernel
"$py" -B "$PREUVES/mesurer.py" "$PREUVES" | cmp - "$D/mesures.json"
```

`analyser.py` conserve les deux géométries, les SHA-256, le décompte et les bornes par PT_LOAD sans modifier les fichiers. `attribuer.py` est spécifique à ce couple. Il compare les lignes Git, les déplacements et leurs cibles pour les instructions dont les octets changent après rapprochement. Il ne prouve pas l'équivalence de toutes les références implicites ou indirectes. Les deux premiers essais de lecture ont buté sur une tabulation immédiatement après une instruction longue, puis sur un déplacement relatif suivi d'un immédiat. `verifier.py` contrôle les deux cas et les dix paires brut/dépouillé. Ces erreurs de lecture concernent la nouvelle recette d'analyse.

`analyser.py` records both layouts, hashes, counts and boundaries per PT_LOAD without modifying either file. `attribuer.py` is specific to these builds. It checks Git source lines and relative targets of instructions whose bytes change after pairing. It does not prove equivalence of implicit or indirect references. The initial analysis missed the tab immediately after a long instruction, then failed on a relative displacement preceding an immediate. `verifier.py` covers both parser cases and ten raw/stripped pairs.

## Reconstruction contrôlée / Controlled rebuild

Poursuivre dans le même shell avec les [entrées locales](../v025-programmation-oem/reproduire.md) et les [outils figés](../v025-pcie-autonome/outils.sha256). Hôte Darwin ARM64, rustc 1.99.1 (58cf8f9c3, LLVM 23.1.1), cargo 1.99.1, llvm-objcopy 23.1.7. LOT choisit un emplacement neuf sous OS-build, ARCHIVE un répertoire privé neuf. La réception réutilisait l'emplacement libéré de la campagne initiale. Un chemin différent peut produire d'autres empreintes. Arrêter la comparaison à la première discordance et conserver la nouvelle paire séparément.

Continue in the same shell with the linked local inputs and pinned tools. Use fresh LOT and ARCHIVE paths. This review reused the cleared historical location. A path change may affect hashes. On a mismatch stop attribution and keep the new pair separately.

```zsh
: ${TOP:?} ${ARCHIVE:?} ${LOT:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP ARCHIVE LOT LAB LIM OEM RAPPORTS
source "$I/env.zsh"
r0=8e49bed9064ca8d6e6812f11933d1d8da427ef0b
r1=a47a420a4d7cd8193698f2c46e7ee809c5c16466
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
cp "$PREUVES/fige" "$a/fige"
shasum -a 256 -c "$a/fige"
controle
git init -q "$b/integrateur"
git -C "$b/integrateur" -c protocol.file.allow=always fetch -q --no-tags --depth=1 "$O" "$r0"
git -C "$b/integrateur" restore --source="$r0" --staged --worktree -- components
git -C "$b/integrateur" diff --exit-code "$r0" -- components
for phase in avant apres;do
 if [[ $phase == avant ]];then r=$r0;src=$b/temoin;ref=recu-avant.json;else r=$r1;src=$b/system;ref=recu.json;fi
 (if [[ $phase == avant ]];then cd "$b/integrateur";fi; assemble "$r" "$src") >"$a/assemblage-$phase"
 cp "$src/components/.novacoreutils.json" "$a/$ref"
 cmp "$a/$ref" "$PREUVES/$ref"
 (cd "$src";"$py" -B components/novacoreutils.py check) >"$a/check-$phase" 2>&1
 shasum -a 256 "$src"/components/*.lock.json >"$a/verrous-$phase"
 zsh "$Q7/construire.zsh" "$phase"
 du -sk "$b";date
done
"$py" -B "$Q8/elf.py" "$b" >"$a/produits.json"
shasum -a 256 -c "$a/fige" >"$a/fige-fin"
controle
cmp "$PREUVES/produits.json" "$a/produits.json"
for d in corrigeBuild candidatBuild; do
  mkdir -p "$a/$d/OS-build/passif"
  cp -pR "$b/$d/products" "$a/$d/"
  for n in live-admission-a8 photo-decodeurs; do
    cp -p "$b/$d/OS-build/passif/$n" "$b/$d/OS-build/passif/$n.stripped" "$a/$d/OS-build/passif/"
  done
done
"$py" -B "$D/analyser.py" "$a/corrigeBuild" "$a/candidatBuild" "$a/produits.json" >"$a/segments.json"
cmp "$a/segments.json" "$D/segments.json"
"$py" -B "$D/attribuer.py" "$a" ../NovaKernel >"$a/attribution3.json"
cmp "$a/attribution3.json" "$PREUVES/attribution3.json"
"$py" -B "$D/verifier.py" "$a" ../NovaKernel
```

Le contrôle initial a refusé le verrou du témoin depuis la pointe courante. Le dépôt local isolé fournit les composants du témoin à leur révision. La commande restore vise uniquement cet index neuf. La seconde erreur de préparation a été détectée avant la série stockage. Une copie récursive sous umask 077 modifiait les permissions de `novaOS/LICENSE`. La recette finale réassemble depuis les neuf verrous et vérifie le reçu.

The initial baseline assembly failed against the current lock. The fresh local index restores only the baseline components from their exact revision. A recursive copy under umask 077 changed `novaOS/LICENSE` permissions before the storage series. The final procedure assembles that tree again from all nine locks and verifies its receipt.

## Rejeu invité ciblé / Targeted guest replay

Uniquement dans le laboratoire autorisé, un lancement à la fois, QEMU 11.1.4 TCG et 384 Mio. Les lanceurs exacts proviennent du manifeste privé vérifié. Réserver les trois suffixes indiqués. Les contrôles du verrou partagé et des magasins inactifs doivent réussir avant de poursuivre, y compris le contrôle de PK, KEK, db et dbx avant et après chaque démarrage. Aucun démarrage des diagnostics PC. Ne pas réutiliser les anciens journaux comme nouvelles mesures.

Authorized laboratory only, sequential QEMU 11.1.4 TCG runs at 384 MiB. Copy the exact launchers from the verified private manifest. Reserve the three suffixes below. Require the shared lock and inactive store checks, including PK, KEK, db and dbx before and after each boot. Never boot the physical diagnostics in this procedure. Keep historical measurements separate.

```zsh
for suffixe in net4 smp stockage; do
  [[ ! -e "$b-$suffixe" && ! -L "$b-$suffixe" ]]
done
for n in rejeu.zsh lecture.py invite.zsh smp.zsh selection.py stockage2.zsh temoins.py mesurer.py; do
  cp -p "$PREUVES/$n" "$a/$n"
  cmp "$PREUVES/$n" "$a/$n"
done
shasum -a 256 "$a"/{rejeu.zsh,lecture.py,invite.zsh,smp.zsh,selection.py,stockage2.zsh,temoins.py,mesurer.py} >"$a/lanceurs"
controle
zsh "$a/rejeu.zsh"
zsh "$a/invite.zsh"
zsh "$a/smp.zsh"
mkdir "$a/stockage" "$b-stockage"
mkdir "$b-stockage/tmp" "$b-stockage/OS-build" "$b-stockage/OS-build/vtd-remise-materielle"
zsh "$a/stockage2.zsh"
controle
shasum -a 256 -c "$a/lanceurs"
"$py" -B "$a/mesurer.py" "$a" >"$a/mesures.json"
```

| Lanceur / runner | Entrée / input | Critère / check |
|---|---|---|
| rejeu.zsh | q35, 82574L, irq82574 | multi-msi, multi-msix, multi-reprise, multi-neuf, retard · 5 images, contrôles de bail et captures / lease checks and captures |
| invite.zsh | NET4, révision / revision a47a420a | Lecteurs séparés NET4, isolation, pages, notifications / separate readers on both ISAs |
| smp.zsh | arm, x86 · smp-test | 1 vCPU, 1 000 tours IPC, au moins quatre ticks, rendez-vous / 1,000 IPC round trips, at least four ticks, rendezvous |
| stockage2.zsh | même q35 / same q35 | sata, nvme, suite · deux refus sans I/O puis échange long / two refusals without I/O then long exchange |

Comparer les identités de produits, les verdicts et les soldes de [mesures.json](mesures.json). Les chronologies, compteurs IRQ et empreintes des séries peuvent varier. Ne jamais modifier les scripts en cours. En cas d'échec, arrêter la série, conserver le premier défaut et vérifier le retrait des copies et la libération du verrou. Archiver les résultats et relire les empreintes avant tout retrait de temporaires. Vérifier processus, liens, images et dépendances des travaux suspendus. Aucun effacement automatique par cette recette.

Compare product identities, verdicts and balances against [mesures.json](mesures.json). Timing, IRQ counts and log hashes can vary. Freeze running scripts. On failure stop the series, preserve the first failure and verify temporary store removal and lock release. Archive results and verify checksums before removing temporary builds. Check processes, links, images and suspended work dependencies. This recipe does not delete build directories.
