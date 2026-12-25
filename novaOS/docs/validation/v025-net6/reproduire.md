# Rejouer et relire le lot 6 · Reproduce and inspect lot 6

[FR](README.md) · [EN](README.en.md) · [Références / References](sources.md)

## Entrées · Inputs

Depuis la pointe de revue NovaOS, dans le laboratoire Darwin ARM64 autorisé avec Rosetta. Utiliser les [outils épinglés](../v025-pcie-autonome/outils.sha256), les originaux inactifs qualifiés, les neuf magasins locaux et les objets historiques de l'intégrateur. Aucun téléchargement, installation, support physique ou changement de réglage. Définir les variables ci-dessous comme pour [PCIe 2](../v025-pcie-autonome/rejouer.zsh). Utiliser un dossier de preuves privé neuf et des identifiants de campagne libres. Prévoir 20 Gio de marge en plus des 30 Gio réservés. La vérification préalable du processus et du créneau commun reste nécessaire.

Run from the NovaOS review checkout in the authorized Darwin ARM64 lab with Rosetta. Use the pinned tools, qualified inactive originals, nine local stores and historical integrator objects. No downloads, installs, physical media or setting changes. Use the PCIe 2 inputs, a fresh private evidence directory and unused run IDs. Allow 20 GiB above the 30 GiB reserve. Check processes and shared bench availability first.

| Variable | Contenu / Value |
|---|---|
| TOP | Parent physique de OS-build et OS-worktrees / Physical parent of both directories |
| LAB | Python du banc firmware / Lab firmware Python |
| LIM | Archive Limine épinglée / Pinned Limine archive |
| OEM, RAPPORTS | Inventaires DMAR et observations passives déjà archivés / Existing DMAR inventories and passive records |
| ARCHIVE | Dossier privé vide existant, hors des temporaires / Existing empty private directory outside scratch |
| LOT | Préfixe inédit, lettres et chiffres ASCII / Fresh ASCII alphanumeric prefix |

## Ordre exclusif · Serial order

```zsh
set -eu
set -o pipefail
umask 077
export TOP LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
export NOVA_PROFIL_RETRAIT_Q35=bail5
: "${ARCHIVE:?}" "${LOT:?}"
R=novaOS/docs/validation/v025-net6
(cd "$R" && shasum -a 256 -c SHA256SUMS)
df -k "$TOP/OS-build"
ID="$LOT-f" PREUVES="$ARCHIVE/f" "$LAB" -B "$R/campagne.py" campagne
export ORIGINAL="$TOP/OS-build/NovaOS/$LOT-f-complet/OS-build/vtd-remise-materielle"
ID="$LOT-i" PREUVES="$ARCHIVE/i" "$LAB" -B "$R/campagne.py" trace
ID="$LOT-g" PREUVES="$ARCHIVE/g" "$LAB" -B "$R/campagne.py" temoins
```

La recette dérive les commandes des recettes épinglées des lots 5 et PCIe 2. Le premier assemblage mesure `e49b790f1acbcb32090bef2a4f6c855e54461862`. Il construit une fois, contrôle le pilote embarqué et exerce 12 profils, 3 refus puis 10 variations mémoire. La deuxième révision `b56644d38cc707d9d7d73529ad58109700b2b620` ajoute uniquement les traces QMP. Réutiliser les deux ELF avant nettoyage. La recette de reprise revérifie aussi leurs empreintes avant copie. Lors de la mesure initiale, comparaison des copies puis contrôle intégral des identités à la relecture. Les témoins utilisent la deuxième révision. Aucun cumul des reprises d'un même cas comme couverture distincte.

The wrapper derives commands from pinned lot 5 and PCIe 2 recipes. The first assembly builds once, checks the embedded driver and exercises 12 profiles, 3 denials and 10 memory variants. The second revision adds QMP tracing only. Keep both ELF files until this step finishes. The replay wrapper also checks their hashes before copying. The measured run compared copies and checked full identities on readback. Witnesses use the second revision. Repeated cases do not increase distinct coverage.

Chaque campagne utilise le verrou commun et les copies inactives selon les règles permanentes. En cas d'échec, arrêter la suite, conserver les bornes, contrôler les lecteurs et la fin effective de la VM, vérifier les bases et la copie sous verrou, retirer uniquement sa propre copie selon la procédure autorisée et revérifier l'original. Ne jamais effacer un verrou tiers. Une reprise demande un nouveau dossier.

Each campaign uses the shared lock and inactive copies under the standing rules. On failure stop the sequence, retain observations, verify readers and actual VM exit, check databases and copy under lock, remove only the owned copy under the authorized procedure and verify the original again. Never remove another job's lock. Use a fresh directory for a retry.

## Relecture hors VM · Offline review

```zsh
S="$TOP/OS-build/NovaOS/$LOT-f-complet/system"
# Pour une relecture ultérieure, choisir un assemblage vérifié de F.
# For a later review use a verified assembly of F.
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
test -f "$PYTHONPATH/pair_ipv4.py"
V=novaOS/tests/vtd_natif
"$LAB" -B "$R/campagne.py" relire "$ARCHIVE/f" >"$ARCHIVE/relecture.json"
"$LAB" -B "$R/controle.py" "$ARCHIVE/f" "$ARCHIVE/i" >"$ARCHIVE/controle.json"
"$LAB" -B "$R/campagne.py" relire-temoins "$ARCHIVE/g" >"$ARCHIVE/temoins.json"
"$LAB" -B "$V/test_relire_bail.py" "$ARCHIVE/f/complet/preuves"
"$LAB" -B "$V/test_relire_tardif.py" "$ARCHIVE/i/tardif/preuves" "$ARCHIVE/f/complet/preuves"
```

Pour les preuves privées de la mesure, comparer les trois JSON respectivement à `resultats.json`, `trace.json` et `temoins.json`. Décompresser au préalable une éventuelle archive privée dans un répertoire isolé et vérifier son manifeste. Pour une nouvelle exécution, comparer les invariants. Adresses, empreintes des trames, lectures témoins et comptes MSI peuvent varier. Deux constructions indépendantes ne sont pas présumées identiques. Préserver les preuves minimales vérifiées puis retirer les seuls intermédiaires sans lecteur, montage, lien ou dépendance. Relever l'espace, les processus, les originaux et la libération du verrou.

For the measured private records compare the three JSON outputs with the files above in order. If compressed, extract to a separate private directory and verify the manifest first. Compare invariants on new runs. Addresses, frame hashes, witness reads and MSI counts may vary. Independent builds need identity checks. Keep verified minimal evidence, remove only unreferenced intermediates after reader, mount, link and dependency checks, and record free space, processes, originals and lock release.

## Relecture des pièces conservées après nettoyage · Review of archived runs after cleanup

Contre-vérifier le manifeste privé avant toute relecture. Le lecteur ci-dessous compare uniquement la mesure d'origine aux trois JSON versionnés et rejoue les contre-épreuves hors VM. Il nécessite le pair du fournisseur verrouillé. Si l'assemblage F a été retiré, le restituer dans un répertoire neuf sous OS-build. Conserver les preuves originales en lecture seule. La variable LOT désigne ici un identifiant neuf.

Verify the private manifest first. This reader compares only the recorded measurement to the three versioned JSON files and repeats offline negative checks. It requires the locked peer. If assembly F was removed, recreate it under OS-build using a fresh LOT identifier. Keep original evidence read-only.

```zsh
set -eu
set -o pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
export NOVA_PROFIL_RETRAIT_Q35=bail5
R=novaOS/docs/validation/v025-net6
(cd "$R" && shasum -a 256 -c SHA256SUMS)
(cd "$ARCHIVE" && shasum -a 256 -c MANIFESTE)
P=$(cd .. && pwd -P)
W=$(cd "$TOP/OS-build/NovaOS" && pwd -P)
[[ "$LOT" = [a-zA-Z0-9]* && "$LOT" != *[^a-zA-Z0-9_-]* ]] || exit 1
W="$W/$LOT"
df -k "$TOP/OS-build"
mkdir "$W"
mkdir "$W/tmp"
export TMPDIR="$W/tmp"
S="$W/system"
python3 -B components/novacoreutils.py assemble --revision e49b790f1acbcb32090bef2a4f6c855e54461862 \
  "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
  --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
  --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
  --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"
PYTHONPATH="$S/novaOS/tests/ethernet_v1" "$LAB" -B "$R/verifier.py" "$ARCHIVE"
```

Le contrôle d'intégrité ne donne aucune autorité matérielle. Appliquer les mêmes vérifications de dépendances avant retrait de cet assemblage. Les lectures préalables des recettes ne demandent aucune VM. Les vérifications de réception demeurent distinctes d'une nouvelle exécution.

Integrity checks grant no hardware authority. Check dependencies before removing this assembly too. Reviewing recipes needs no VM. Receipt verification remains distinct from fresh execution.
