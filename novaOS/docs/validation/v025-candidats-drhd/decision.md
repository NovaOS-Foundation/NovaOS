# Décision MOE · TECRA A50-J, BIOS de référence 2.90

[Lot 8](README.md) · [English](decision.en.md)

**Séparer deux décisions MOA.** La seule observation du chargement a de la valeur si l'acceptation actuelle du fichier reste inconnue et si elle conditionne l'emploi du diagnostic. Pour étudier l'I219, c'est le second écran qui apporterait des données de la machine. Aucune opération physique autorisée ici. Les études hors ligne peuvent continuer.

| Périmètre éventuel | Question tranchable | Limite |
|---|---|---|
| [Invitation LAB 6 seule](../v025-amovible-dynabook/decision.md), sans D ni V | Le firmware actuel a-t-il exécuté le fichier identifié jusqu'à l'invitation sur ce chemin précis ? | Les contrôles internes de l'image, du produit et de la carte viennent ensuite. Aucun fait sur l'I219. Un écran absent ne permet pas d'attribuer le refus à Secure Boot. |
| [Diagnostic manuel](../v025-unique-dynabook/decision.md) sur décision distincte | Le premier motif peut situer le blocage avant PCI. Si les contrôles aboutissent, le [bilan](../../../boot/dynabook-remise/inventaire.h) situe l'I219 dans DMAR, les chemins non résolus, voisins possibles, BME instantané, classe NVMe éventuellement vue, sources IRQ déclarées et totaux de pages. Un écart oriente le travail vers la résolution de périmètre ou les ressources mémoire. | « DRHD UC? » reste un total. Ni les attributs détaillés par unité, ni l'identité du propriétaire NVMe, ni un état VT-d, ni la garde DMA/IRQ ne sont établis. |

La [référence LAB 6](../v025-unique-dynabook/README.md) est le PE de 37 888 octets, SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b`. Une éventuelle observation suppose autorisations nominatives du support et de la machine, politique en vigueur respectée et retour firmware maîtrisé. Refus connu, repli non maîtrisé, activation réseau possible ou anomalie excluent la poursuite. Aucun changement de réglage, aucune répétition.

## Une suite logicielle proposée

Dans une édition ultérieure distincte et après arbitrage, ajouter une **consultation GCD bornée par page DRHD** au diagnostic sous Boot. Partir de [la vérification DXE existante](../../../boot/preparation-a8/ressources_mmio.h) et de `GetMemorySpaceDescriptor` (lignes 629–660), sans lancer l'inventaire A8. Interroger les seules plages retenues après `pages_boot`, avant `prealable`. Contrôler table, intégrité, type et durée du code avant tout appel. Exiger concordance aux bornes de chaque page, revalidation de carte et période au retour. Si le service est indisponible ou si un contrôle échoue, écarter l'information sans repli.

**Critère de sortie** — Pour chaque unité, distinguer une attribution GCD individuelle d'une fenêtre englobante, d'un conflit ou d'une absence. Conserver type, limites, capacités, attributs et provenance vérifiable sans exposer de handle. Un accord devient une donnée d'exclusion exploitable. Le descripteur seul ne suffit pas pour classer le producteur DXE ou pont (33/65). Il manque alors image Boot, code et route de la racine corroborés selon `nova_producteur_mmio`. Aucun droit de lecture de registre.

| Inconnue restante | Première donnée à obtenir du même démarrage |
|---|---|
| Propriété du décodeur | Décodage Intel actif et stable du pont hôte indépendant de DMAR, portée concordante, provenance PI et exclusions complètes des autres fenêtres, de la RAM et des réservations. |
| Méthode | Détenteur sous Boot identifié, mandat révocable, page UC effective sans alias, largeurs et opérations autorisées non destructives. |
| Continuité | Couverture des maîtres et interruptions y compris NVMe, invalidations et recouvrement prouvés dès la première reprise, au plus tard au premier appel EBS, jusqu'au retour. |

Ni ce développement proposé ni les deux écrans ne délivrent ces garanties. Les conditions [D2 à D5](../v025-garanties-admission/README.md) restent entières.
