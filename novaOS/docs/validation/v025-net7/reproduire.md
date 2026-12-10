# Rejouer le lot 7 · Reproduce lot 7

[FR](README.md) · [EN](README.en.md) · [Entrées du laboratoire / Lab inputs](../v025-net6/reproduire.md)

## Entrées / Inputs

Depuis la pointe documentaire NovaOS, utiliser les magasins locaux et les objets historiques de l'assemblage Foundation. Le lanceur assemble la révision mesurée, y compris les deux verrous successeurs revus. Ne pas substituer une pointe mobile. Les seules additions ultérieures du lot sont dans ce dossier. Le lecteur nécessite le dépôt Git local pour comparer les verrous. Les quatre sources amont de [sources.sha256](sources.sha256) sont identifiées par commit et chemin dans les [références historiques](../v025-net6/sources.md). Aucune compilation de ces sources.

Run from the NovaOS review checkout with local provider stores and historical objects. The runner assembles the measured revision including both reviewed successor locks. Later lot additions are confined to this directory. The reader needs local Git to compare locks. The four upstream hashes identify reference sources only.

Utiliser le laboratoire Darwin ARM64 avec Rosetta, les [outils épinglés](../v025-pcie-autonome/outils.sha256), le même inventaire privé déjà acquis et les deux magasins inactifs qualifiés. TOP désigne le parent physique de OS-build et OS-worktrees, LAB le Python du banc, LIM l'archive Limine, OEM et RAPPORTS les entrées privées de PCIe 2. ARCHIVE est un dossier privé vide hors des temporaires. LOT est un préfixe alphanumérique inédit. Exiger au moins 50 Gio disponibles avant chaque campagne, dont 30 réservés. Aucun accès aux supports physiques. Vérifier la disponibilité du créneau et l'absence de VM avant chaque campagne. Le contrôle préalable complète le verrou réel des recettes. Ne jamais retirer le verrou d'un autre chantier.

Use Darwin ARM64 and Rosetta with pinned tools, existing private inventories and the two qualified inactive stores. Set TOP, LAB, LIM, OEM and RAPPORTS as in PCIe 2. Use an empty durable private ARCHIVE and a fresh alphanumeric LOT. Require 50 GiB free before each campaign including 30 reserved. Confirm exclusive availability first. Keep original stores read-only. Only the approved ordinary changes and two Q35 initializations are allowed. The recipes check protected variables around each boot and remove the temporary copy under lock. Stop on any discrepancy.

## Campagnes séquentielles / Sequential campaigns

```zsh
set -eu
set -o pipefail
umask 077
export TOP LAB LIM OEM RAPPORTS PYTHONDONTWRITEBYTECODE=1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
export NOVA_PROFIL_RETRAIT_Q35=bail5
: "${ARCHIVE:?}" "${LOT:?}"
N=novaOS/docs/validation/v025-net7
(cd "$N" && shasum -a 256 -c SHA256SUMS)
for bloc in g j h f; do
  test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
  test ! -L "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
  liste=$(ps -axo comm)
  [[ -n "$liste" && "$liste" != *qemu-system-* && "$liste" != *qemu-img* ]]
  df -k "$TOP/OS-build"
  test "$(df -k "$TOP/OS-build" | awk 'END{print $4}')" -ge 52428800
  nom=$bloc
  if [[ $bloc == j ]]; then nom=j2; fi
  ID="$LOT-$nom" PREUVES="$ARCHIVE/$nom" "$LAB" -B "$N/lot7.py" "$bloc" >"$ARCHIVE/$nom-run" 2>&1
done
```

- G reprend les deux contrôleurs de stockage, NET4 à 384 Mio, les suites hôtes, inventaires privés, registre et contrôles Foundation. J2 exerce NET3 à 384 Mio. H exerce NET4 à 4 Gio. Chaque démarrage d'isolation est exécuté sur son ISA avec le profil correspondant. F reprend les trois groupes Q35, y compris les observations QMP du lot 6. Les scripts historiques restent intacts.
- G covers storage, NET4 at 384 MiB, host suites, private inventories, registry and Foundation gates. J2 covers NET3 at 384 MiB. H covers NET4 at 4 GiB. F covers the three Q35 groups including lot 6 QMP observations. Historical scripts remain intact.
- La première extraction de J omettait la préparation du chargeur. Arrêt avant copie firmware et VM. Le lanceur vérifie maintenant la présence de l'étape et du fichier. J2 a repris sur un assemblage neuf. La première lecture G a refusé le nouveau SHA Drivers inscrit en dur dans le lecteur PCIe 2 à son ancienne valeur. Le raccord vérifie le reçu exact, les neuf verrous et l'empreinte du lecteur. Il spécialise en mémoire cette unique constante, conserve toutes les égalités, fixe les deux références paramétrables et refuse quatre substitutions. Les résultats G proviennent de la relecture des preuves initiales.
- Initial J omitted loader preparation and stopped before firmware copy or VM. The runner now checks the step and file. J2 used a fresh assembly. Initial G readback rejected the new Drivers revision against the previous literal. After checking receipt, nine locks and reader hash the adapter changes just that literal in memory, retains all equality checks, pins the two configurable revisions and rejects four identity substitutions. G results reuse the original observations.

## Relecture sans démarrage / Offline review

```zsh
S="$TOP/OS-build/NovaOS/$LOT-g/system"
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
"${LAB}" -B "$N/lot7.py" lire-g "$ARCHIVE/g" >"$ARCHIVE/temoins-relus.json"
"$LAB" -B "$N/relire7.py" "$ARCHIVE" >"$ARCHIVE/files-relues.json"
"$LAB" -B "$N/synthese.py" "$ARCHIVE" >"$ARCHIVE/resultats-relus.json"
cmp "$N/resultats.json" "$ARCHIVE/resultats-relus.json"
```

Si les intermédiaires ont été retirés, recréer uniquement l'assemblage à la révision mesurée avec le bloc ci-dessous dans un dossier neuf sous OS-build. Redéfinir S et PYTHONPATH en conséquence avant la relecture. Le contrôle `check` relit les objets et le reçu. Les modules du pair appartiennent à NovaNet dans cet assemblage.

For archive-only review after cleanup, use this assembly-only step with a fresh S under OS-build and set PYTHONPATH accordingly before readback. The peer modules come from pinned NovaNet.

```zsh
P=$(cd .. && pwd -P)
S="$TOP/OS-build/NovaOS/$LOT-relecture/system"
mkdir "${S:h}"
/opt/homebrew/bin/python3 -B components/novacoreutils.py assemble \
  --revision 25ef9789b68511590ff9863b8725bb6800ef87e9 "$P/NovaCoreUtils" "$S" \
  --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
  --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
  --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
  --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
```

Le dernier contrôle compare la projection des preuves de la campagne livrée. Une nouvelle exécution peut avoir d'autres empreintes de journaux et de binaires, décomptes MSI admissibles ou mesures de tas. Conserver et expliquer chaque écart. Relire aussi les verdicts de G (ABI, chaînes, communs, DMAR, trajets), les refus de F, les journaux de contrôle des magasins, le retrait et le verrou. Les lecteurs ne transforment aucune absence de preuve en succès. Avant nettoyage, vérifier empreintes, dépendances, lecteurs et chaînes d'images. Conserver les preuves privées utiles et mesurer à nouveau l'espace.

The final comparison targets the original archive. New runs may differ in log and binary hashes, admissible MSI counts or heap measurements. Preserve and explain differences. Also inspect G gates, F negative cases, store checks, removal and lock release. Verify hashes, dependencies, readers and image chains before removing reproducible intermediates. Keep private evidence and measure free space again.
