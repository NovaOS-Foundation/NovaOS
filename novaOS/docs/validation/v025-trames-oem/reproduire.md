# Recette de vérification

Utiliser le dépôt Foundation NovaOS et les neuf dépôts locaux épinglés. Les sources invitées sont celles de `377dd55673140efefb43e04ad16f7e8b65190d07`, le témoin hôte corrigé est celui de `b85c3102ca0040c5b57640c4150101de95ce0c48`. La sélection explicite du lecteur est validée à `8aac633548c6d1bc3110c8cbdb38fdf331641cea`. [Résultats](resultats.json) · [Rapport](README.md) · [English](README.en.md)

## Vérification des preuves conservées

Partir du dépôt NovaOS. `ARCHIVE` désigne l’archive privée de cette réception et `TEMOIN` l’archive des notifications Q35 de décembre 2026. La première commande valide les fichiers relatifs de l’archive. Les commandes suivantes vérifient les exécutables et relisent les douze séries historiques. Les deux binaires hôtes peuvent également être exécutés sur le banc Darwin qualifié, avec un fil de test à la fois.

```zsh
set -eu
set -o pipefail
: ${ARCHIVE:?} ${TEMOIN:?}
(cd "$ARCHIVE" && shasum -a 256 -c MANIFESTE)
(cd "$ARCHIVE/elf-1" && shasum -a 256 -c SHA256SUMS)
(cd "$ARCHIVE/hotes" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/tests/vtd_natif/test_selection_avis_oem.py
for serie in "$TEMOIN"/qa2/*/serie.log; do
  python3 -B novaOS/tests/vtd_natif/oem_avis_q35.py relire "$serie"
done
/usr/bin/arch -arm64 "$ARCHIVE/hotes/aarch64" --test-threads=1
/usr/bin/arch -x86_64 "$ARCHIVE/hotes/x86_64" --test-threads=1
```

## Reproduction dans un nouvel assemblage contrôlé

`LOT` et `ARCHIVE` doivent désigner de nouvelles sorties dédiées dans OS-build et OS-archives. Utiliser le Python EFI et l’archive Limine préexistants, identifiés dans la [recette des notifications](../v025-avis-oem-invite/reproduire.md). L’environnement vérifie les empreintes des outils. Vérifier la disponibilité du banc et du pic prévu en conservant 30 Gio libres. L’historique Git du dépôt doit contenir les deux révisions mesurées.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
print -r -- 377dd55673140efefb43e04ad16f7e8b65190d07 >"$a/mesure-1"
print -r -- b85c3102ca0040c5b57640c4150101de95ce0c48 >"$a/mesure-2"
for id in 1 2; do
  rev=$(cat "$a/mesure-$id")
  for lock in components/*.lock.json; do
    sha=$(git show "$rev:$lock" | shasum -a 256 | cut -d' ' -f1)
    print -r -- "$sha  $lock"
  done >"$a/locks-$id"
  [[ $(wc -l <"$a/locks-$id") -eq 9 ]]
done
/bin/zsh novaOS/docs/validation/v025-titulaire-invite/construire.zsh 1
llvm-objcopy --strip-all "$a/elf-1/novaos" "$a/elf-1/NOVAOS.ELF"
S="$b/composition-2"
assemble "$(cat "$a/mesure-2")" "$S"
(cd "$S"; "$py" -B components/novacoreutils.py check; shasum -a 256 -c "$a/locks-2")
run "$py" -B "$V/reservation.py" "$b/OS-build/reservations-2"
(cd "$S"; PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O")
controle
```

Pour reproduire la comparaison de l’encodeur, conserver l’archive de référence dans `PREUVES` et le nouveau répertoire de résultats dans `a`. Exécuter `"$py" -B "$PREUVES/verifier-encodeur.py" "$b/composition-1" "$b" "$a"`. Ce contrôle lie le fichier NovaNet issu de l’assemblage, décode la sortie et confronte les quatre suites d’octets au calcul du lecteur Python. Les chemins de compilation et les révisions comptent dans la provenance des ELF. Comparer les empreintes aux pièces archivées et enregistrer tout nouveau produit.

## Réception invitée du 12 décembre

Le script de campagne exécuté après approbation prend explicitement les dix cas ci-dessous, fige les entrées, utilise une copie inactive et enregistre les contrôles de PK, KEK, db et dbx par démarrage. Le profil cible est Q35 x86_64, un vCPU et 384 Mio. Aucune autre taille ou famille de contrôleur n’est requise pour ce contrôle ciblé.

```zsh
/bin/zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 1 q35 \
  trames-tgp trames-alx capacite-tgp capacite-alx longueur-tgp longueur-alx \
  mort-trames-tgp mort-trames-alx avis-tgp avis-alx
```

Relire chaque série avec la copie figée du lecteur. Rapprocher les ELF, les arguments du lanceur, l’identité du titulaire et de l’incarnation, les causes, les octets, les soldes TX/RX, les sentinelles et le dernier état des ressources. Au nominal il faut deux dépôts, deux observations et deux soldes par sens, puis un rendu unique. Les trois cas de refus par famille exigent la conservation et le refus de réadmission. Contrôler les reçus de fin, les empreintes des originaux firmware, le retrait de la copie et la libération du verrou. Avant tout nettoyage, vérifier les preuves, les lecteurs et les dépendances des sorties.


### Relecture de la réception du 12 décembre

Depuis la pointe documentaire livrée, définir `RECEPTION` vers `OS-archives/v025-trames-oem-reception-1212` et `PREUVES` vers `OS-archives/v025-trames-oem-1211`. Les ELF exacts sont conservés dans la seconde archive. La première contient les dix séries, les entrées figées, les reçus de firmware et les empreintes des dix images temporaires retirées. Les comparaisons des fichiers de travail et d’archive ont été consignées dans `produits-reverifies` avant le retrait.

```zsh
(cd "$RECEPTION" && shasum -a 256 -c MANIFESTE)
(cd "$PREUVES" && shasum -a 256 -c MANIFESTE)
python3 -B novaOS/docs/validation/v025-trames-oem/verifier_reception.py \
  "$RECEPTION" "$PREUVES" | cmp - "$RECEPTION/reception.json"
```
