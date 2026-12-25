# Le premier essai I219 exige-t-il de démarrer le pilote NVMe ?

[English](parcours.en.md) · [Contrôle des sources](parcours.py) · 13 décembre 2026

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**Conserver le propriétaire de stockage déjà en place est la voie à privilégier.** Les [garanties D1 à D4](../v025-garanties-admission/README.md) L29–32 imposent de préserver le NVMe, son domaine, ses IRQ et l’intégrité des lectures, sans écriture ni FLUSH supplémentaire. Aucun texte relevé n’impose le lancement d’un second pilote par NovaOS pour prendre puis rendre l’I219 sans trame. Le détenteur existant devrait fournir ces preuves jusqu’au retour. Le Live actuel ne sait pas les recevoir. Le [jalon sans trame](../v025-gestion-p25/README.md) L46 exige le voisin intact. Le jalon TX/RX L47 explicite le contrôle de ses lectures.

| Situation | Décision sous les garanties actuelles |
|---|---|
| Propriétaire déjà sous garde, identifié pour ce démarrage et capable de corroborer l’état de son domaine | Option compatible en principe. Conserver cette autorité et lui emprunter les faits. Lier ses ressources à l’unité partagée reste à réaliser. |
| NVMe silencieux, pilote inconnu ou consultations PCI seules | Insuffisant. Le silence ne démontre ni l’inhibition et le drainage, ni la préservation des usages et des données. Considérer ce seul état comme suffisant demanderait une décision sur les garanties. |
| Démarrer le pilote `nvme-lab` | Hors du Live. Ce profil qualifie le contrôleur Q35 `00:06.0`. Il ne représente ni le propriétaire antérieur ni le contrôleur Dynabook `58:00.0` derrière `00:1d.0`. |

## Du démarrage à la borne de refus

Les références de départ sont NovaOS `9e3bc869` et NovaKernel `e603fad2`. Les chemins noyau partent de `novaOS/kernel/src`.

1. **Avant NovaOS.** L’I219 `00:1f.6` partage `0xfed91000` avec le NVMe. Il manque toujours la garde authentifiée antérieure à la première exposition, maintenue à travers les tentatives de sortie EFI et les reprises, y compris les maîtres, alias et agents persistants ME/SMM. Seule la plateforme ou son moniteur déjà responsable peut la corroborer. L’absence de pièce ne démontre aucune impossibilité matérielle.
2. **Live x86_64.** Le [chemin de départ](../v025-attribution-stockage/parcours.md) va de l’inventaire PCI de Limine au BSP. En `smp-test`, `main_thread` appelle `admission_a8::capturer`, qui passe toujours `None` à `capturer_avec_gel`. Sur la cible sans OS, si le pont est vérifié et les origines disponibles, le candidat appelle `recenser_sans_stockage`. `Observation::recenser_stockage` réutilise le parcours PCI. L’emprunt de la vue et de sa clé ne vaut que pendant le rappel. La géométrie d’une fonction terminale unique `010802h` et les fenêtres de ses ponts peuvent être contrôlées sans commander le SSD. `PasseNvme::projeter` exige la clé de la passe courante. Une réapparition des mêmes valeurs n’efface ni la révocation observée ni l’échec du rappel. Le bilan ordinaire peut subsister malgré un refus de corroboration. Dans `hardware/pci_inventory.rs`, `constater_passe` reçoit `None` pour la réservation. Après contrôle du BAR0, des six mots et de l’égalité bus/CPU, une géométrie conforme s’arrête sur `Ok(())` sans créer de `PreuveBar` ni appeler un consommateur de stockage. L’index physique ne justifie aucun rang PI.
3. **Premier accès.** Le constat ne produit ni détenteur, ni délégation exclusive des 32 pages de BAR0 Ethernet, ni `Gel`. Lorsque les prérequis précédents réussissent, `memory/mac_passif.rs::sonder_mac` s’arrête à `delegation exclusive absente` avant toute lecture MAC. `observer_pci` identifie en Ring 3 puis attend la sortie de l’acteur sans lui confier le matériel. Dans l’autre chemin, sans appelant Live, `Port::lier` lirait déjà la MAC avant le premier rappel de `cycle_ferme`.

## Ce que chacun des contrôles exige réellement

**Rapprochement de laboratoire.** Le profil `nvme-lab` possède un `Domain` de stockage. `superviseur_nvme::observer` ne fournit aucune preuve de passe. Avec une réservation préalable, `recenser_avec_stockage` permet le rapprochement sur hôte via `observer_avec`. `PreuveBar::confronter` revalide le même gestionnaire, le même suivi, le numéro de réservation et le démarrage avant de confronter la géométrie. Le retour vérifie de nouveau la preuve si le consommateur réussit. `Constat::examiner` vérifie le DID et le titre de toute l’étendue avant de confronter la pièce. Même concordante, elle laisse le motif `Origine` si toutes les conditions précédentes sont satisfaites. La simple présence des identités ne prouve pas la garde. Cette décision est distincte du constat géométrique du Live.

**Avant prise.** Dans la [projection froide sur hôte](../v025-voisin-froid/README.md), `hardware/physical_dma.rs::relais_froid` emprunte le stockage sans accès au contrôleur. `Avant::verifier` puis `PeriodeSuivie::couvrir` exigent à chaque borne une mesure cumulative indépendante sans incident et la référence du superviseur. Sont rapprochés le démarrage, le propriétaire, la génération, le DID, la route, les titres du BAR complet et le préfixe CPU. Une concordance géométrique ou deux photographies identiques ne couvrent pas l’intervalle. La voie de test ne lance aucune lecture NVMe pour cette comparaison. L’implémentation de `Superviseur` pour `Domain` ne livre toujours aucune `Detention`, même après le contrôle de complétude.

**Dans le registre commun.** `hardware/physical_dma/natif.rs::installer` demande `perimetre_froid` avant même de chercher une unité existante. Dans `boot/diagnostic-5u`, `garde.rs` L49–51 puis `groupes.rs` L86–101 interdisent les ponts sur cette unité. La [topologie archivée](../v025-voisin-froid/README.md) L42 en comporte deux. Les branches vierge et dormante restent fermées dans cette configuration. Ne pas convertir `010802h` en `010000h`. `Unite::verifier_tables` L825–870 attend des entrées nulles pour les contextes et routes inconnus. Une traduction active cachée au registre échouerait donc également. `prendre_et_rendre_oem_ferme` L6006–6060 contrôle l’unité avant `Port::lier` puis pendant le cycle, sans commande de stockage.

**Avec un bail réseau.** [Le contrôle distinct du retrait](../v025-quatre-blocs/README.md) choisit `reprendre_avec_stockage` avant le gel. Dans `remise_plateforme.rs` L764–826 et 1687–1727, `Suivi::controler` vérifie une lecture identifiée, ses données et les compteurs. `verifier_fin_stockage` exige une lecture soumise au plus tôt à la borne de retrait. Le propriétaire légitime doit fournir cette observation. Les [trois lectures autonomes du banc](../v025-voisin-autonome/README.md) sont un témoin historique. Leur nombre n’est pas un seuil de la prise sans trame. Aucun repli sur la reprise générique n’est admis en cas d’absence du témoin.

**Prochain choix.** Préciser un emprunt révocable du propriétaire déjà protégé et son rapprochement avec les contextes et routes du registre sans réinstaller le stockage. Le premier test discriminant devrait préserver ce voisin et refuser avant `Port::lier` une entrée de contexte étrangère, une route non reconnue ou une rupture d’époque, même après rétablissement apparent. Une voie d’adoption sur unité partagée avec ponts exigerait un arbitrage distinct. Aucun changement de cette portée ici.

**MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Le propriétaire AHCI, les alias, les chemins DMI/PEG, INTx et le veto GM107 restent propres au MSI.

## Vérification hors ligne

Avec Python 3.11 ou ultérieur, `D` désigne ce dossier, `entree` et `os` les assemblages contrôlés, `dep` le fichier `.d` du noyau Live A8.

```sh
python3 -B "$D/parcours.py" "$entree" --entree
python3 -B "$D/parcours.py" "$os" --dep-live "$dep"
```

Le lecteur distingue l’entrée du candidat, vérifie les profils Cargo, seize fonctions relues et les références directes ciblées. `--dep-live` ajoute le contrôle des dépendances du typage. La recherche lexicale ne résout ni macros ni appels indirects. Le typage ne démontre aucune exécution sur PC. Les essais sur hôte doivent appeler directement le raccord puisque `capturer_avec_gel` conserve l’appel historique à `recenser` sur hôte.
