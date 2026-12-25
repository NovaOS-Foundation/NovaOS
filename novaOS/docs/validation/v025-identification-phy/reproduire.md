# Reproduire les deux lectures PHY

[Rapport français](README.md) · [English report](README.en.md)

Utiliser NovaOS `472f8d8fdedd1d3c0f05362c6844fd3623792747` et ses neuf dépôts verrouillés. La [recette des notifications](../v025-avis-oem-invite/reproduire.md) identifie le Python EFI et l’archive Limine préexistants. Utiliser un nom de lot et une archive privée neufs. Avant la campagne, contrôler les processus, le verrou commun, les outils et le pic prévu. Cette recette exige le banc Darwin qualifié, sa chaîne hors ligne et 30 Gio disponibles pendant toute l’exécution.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM GIT_ALLOW_PROTOCOL=file
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
git rev-parse HEAD >"$a/mesure-3"
[[ "$(cat "$a/mesure-3")" == 472f8d8fdedd1d3c0f05362c6844fd3623792747 ]]
shasum -a 256 components/*.lock.json >"$a/locks-3"
assemble "$(cat "$a/mesure-3")" "$S" >"$a/assemble-3"
cp "$S/components/.novacoreutils.json" "$a/provenance-3.json"
(cd "$S"; "$py" -B components/novacoreutils.py check; shasum -a 256 -c "$a/locks-3")
run "$py" -B "$V/reservation.py" "$b/OS-build/reservations-3" >"$a/reservation-3.log" 2>&1
run "$py" -B "$F/hotes.py" "$b/OS-build/mac" >"$a/mac.log" 2>&1
(cd "$S"; PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O")
controle
run "$py" -B "$F/construire_isolation.py" --oem >"$a/build-3" 2>&1
mkdir "$a/elf-3"
cp "$b/iso-x86_64-unknown-none"/{acteur.elf,novaos} "$a/elf-3/"
(cd "$a/elf-3"; shasum -a 256 acteur.elf novaos >empreintes)
llvm-objcopy --strip-all "$a/elf-3/novaos" "$a/elf-3/NOVAOS.ELF"
/bin/zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 3 q35 \
  avis-tgp avis-alx ferme-avis-tgp ferme-avis-alx
for cas in avis-tgp avis-alx ferme-avis-tgp ferme-avis-alx; do
  cmp "$a/elf-3/NOVAOS.ELF" "$Q/$cas/stage/NOVAOS.ELF"
  "$py" -B "$a/q35/oem_avis_q35.py" relire "$a/q35/$cas/serie.log"
done
controle
```

Le banc utilise des allocations RAM alignées et le registre de domaines du noyau. Les tests de réservation compilent le dépôt privé pour Darwin en substituant les 20 conditions de cible du module. Les sondes de compilation vérifient également le sceau et le refus `E0599` avec le seul droit de programmation. Les compteurs de lecture concernent les relectures de la commande déposée. Le contrôle distinct de la dernière transaction précède chaque dépôt.

L’archive privée `OS-archives/v025-identification-phy-1211` conserve le lecteur hors ligne `relire.py`, les ELF et exécutables qualifiés, les entrées, les reçus de firmware et les traces. Vérifier `FIN.sha256`, puis `MANIFESTE` avec `shasum -a 256 -c`. Depuis le dépôt, lancer `python3 -B "$ARCHIVE/relire.py" "$ARCHIVE"` et comparer la sortie à `resultats.json`. Le catalogue de la révision mesurée et les chemins de construction font partie de la provenance. Les adresses hôtes et les identifiants fictifs des observations ne constituent aucune référence matérielle.

Pour identifier le contre-exemple initial, lire `reservation-1.log` et la révision `03424f840a072f507f34221bc9c7c1043c8a552d`. Le premier nominal a reçu `Conserve(Reprise)` avant le premier dépôt. Le candidat courant exige une fin certaine et l’exclusivité même si le registre du modèle indique un moteur libre.

En fin de reproduction, vérifier les magasins inactifs et le verrou, les empreintes des preuves, les lecteurs, les liens des images et les consommateurs des répertoires avant de retirer les intermédiaires propres à cette reproduction. Les scripts et bilans privés `dependances-fin` et `nettoyage-controle` identifient le périmètre exact de la campagne reçue.
