# Reproduction hors matériel

Révision mesurée NovaOS e4567c16d67bd70978c8952c12371712bdd29f38. Le dossier de revue est ajouté ensuite. Conserver son chemin absolu dans Y. Employer une récupération locale propre de la révision mesurée avec les objets auxiliaires et les neuf magasins vérifiés, ou la pointe documentaire après comparaison du delta. Le reçu change avec la pointe. Aucune opération sur un périphérique.

Sur Darwin ARM64 avec Rosetta, reprendre les outils de [P25-2](../v025-p25-2/reproduire.md), Rust stable résolu 1.99.1 et Cargo verrouillé hors ligne. Réserver 30 Gio libres en plus du pic prévu de 12 Gio. Définir TOP, OUT neuf sous OS-build/NovaOS, LAB et LIM selon cette fiche. Depuis la racine, reprendre exactement son bloc de préparation jusqu’à la définition de run incluse. Employer **system** comme nom de l’assemblage pour les invités. Conserver le répertoire livraison neuf et vide. Exécuter avec arrêt à la première erreur.

```sh
for isa in aarch64 x86_64; do
  for feature in '' complement; do
    run cargo test --offline --locked --lib --features "$feature" --target "$isa-apple-darwin" \
      --manifest-path "$H/Cargo.toml" --target-dir "$B/OS-build/tests"
  done
done
run "$py" -B "$H/construire.py" --complement
"$py" -B "$V/conditionner.py" "$B/OS-build" "$B/livraison"
cmp "$B/livraison/identite.json" "$Y/identite.json"
(cd "$B/livraison" && mv P25-2.img.gz P25-2B.img.gz && sed -i '' 's/P25-2\./P25-2B./g' SHA256SUMS)
run "$LAB" -B "$H/laboratoire.py" --complement "$B/OS-build/q35"
"$py" -B "$Y/relire_banc.py" "$B/OS-build/q35"
"$py" -B "$Y/../v025-p25-2/resultats/relire.py"
run "$py" -B novaOS/tests/ethernet_pci/hotes.py "$B/OS-build/host"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O")
```

Le conditionnement commun donne provisoirement le nom historique dans le dossier neuf. Ne diffuser aucun fichier intermédiaire. Comparer le JSON avant renommage. Le gzip dépend aussi de la bibliothèque de compression. Vérifier systématiquement la taille et la somme du brut décompressé. Les durées, handles, compteurs et sommes des écrans peuvent varier. Relire les huit captures et leurs relations.

Pour le contre-exemple, assembler séparément 50eb50ffa5d829c510f4883851c57a3a6339ab8a et lancer hotes.py dans une autre sortie. Sur ARM64, chercher le seul échec sondage_simple_encadre_la_resolution et les quatorze acceptations. Le banc s’interrompt avant Rosetta sur ce témoin. Rejouer les [contrôles historiques](../v025-p25-2/reproduire.md) de P25-1, DMAR et trajets avec leurs entrées privées autorisées. Pour les deux chaînes de verrous, lancer components/test_successor_chain.py avec les dépôts Kernel, Drivers et une sortie de contrôle existante vide. Pour les contrôles communs, utiliser components/test_novacoreutils.py avec CoreUtils, cette sortie et les mêmes huit options de fournisseurs que l’assemblage.

Pour les acteurs, reprendre la séquence [isolation des invités](../v025-efi-reel/reproduire.md) à la révision mesurée, depuis une base de travail neuve de même profondeur. Garder la sortie de construire_isolation.py dans tech-build, le reçu dans tech.json, les contrôles et journaux dans q35 et arm. Exécuter `python3 -B "$Y/isolation.py" ANCIEN NOUVEAU` sur les dossiers privés de P25-2 et du présent passage. Ce lecteur vérifie la révision mesurée précise.

Ne lancer les invités qu’avec les prérequis locaux du protocole permanent, profils inactifs, verrou partagé et contrôles des variables protégées à chaque passage. Aucun démarrage simultané. Vérifier retrait, originaux, dépendances et preuves avant nettoyage des seuls temporaires de campagne. Ne jamais utiliser une image de lanceur sur un PC.
