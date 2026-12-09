# Ethernet PCIe v0.25.0 · Prise et restitution à froid

9 décembre 2026 · [English](README.en.md) · [Rejeu](reproduire.md) · [Comparaison](comparaison.json) · [Décision par PC](plateformes.md)

**A8 fermé. Aucun essai sur PC à demander.** Le banc exécute sur RAM la séquence privée de prise, arrêt et restitution. Le noyau compile aussi le diagnostic de base. Il manque toujours la garde de plateforme et le raccord actif. La [sortie v0.25.0](../../reconciliation-v0300/connectivite.md) reste ouverte.

## Révisions et assemblage

| Rôle | Révision |
|---|---|
| Témoin NovaOS | `941c7f1a532104a71449913b8993732c537f9555` |
| Lecteur NovaOS avec les neuf anciens verrous | `27c6b2314d1727acf8070613a7655bba4fb403c6` |
| NovaOS mesuré | `8c1633f6ed988a1efc002f7accfeed663f6fa10f` |
| Livraison historique NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` |
| Enfant NovaKernel requis | `e4c8cb630538721f04a826566b61831f91e026ed` |
| Arbre Kernel | `0ded90b1b1a9886c28ae04beff3f24b577518b2d` |

Le [verrou](../../../../components/novakernel.lock.json) a pour SHA-256 `41187bc8e50919be15a46f1a815c5431a3ff87534c6abafec6017b29e445f6c9`. Les huit autres verrous restent identiques. La livraison 04A et ses qualifications décrivent la base. Pour reproduire ce lot, obtenir aussi l’enfant exact dans le magasin local privé avant assemblage.

Le [lecteur](../../../../components/novakernel_source.py) distingue la projection historique et le format explicite `novakernel-replacements-v1`. Il reconstitue le verrou historique par inversion de `previous`, contrôle son empreinte canonique, sa projection, sa livraison, son inventaire et son manifeste, y compris les anciens objets remplacés. Il exige ensuite un enfant direct à parent unique, les mêmes chemins, types et modes, et exactement les remplacements déclarés dans l’arbre entier. Seuls leurs répertoires parents changent aussi d’objet. Ce format délimite ce premier cas. Un autre historique ou des ajouts et retraits nécessiteraient une évolution revue. Aucune obligation de regrouper les travaux futurs.

Les 252 imports courants proviennent des objets vérifiés. Neuf notices sont contrôlées en place. Le reçu indique la base, la projection historique, le successeur, chaque paire avant/après et la somme du verrou. L’assemblage historique avec le nouveau lecteur conserve le reçu Kernel identique. Les références intégratrices et leurs preuves de voisinage suivent chaque révision. Entre témoin et candidat mesuré, les seuls écarts assemblés sont les sept chemins du diff NovaOS, les trois remplacements et le reçu avec sa somme. La somme locale suppose un rédacteur de confiance. Les appels bruts hors contrôle restent hors garantie.

## Deux changements distincts chez Kernel

1. Dans `novaOS/kernel/src/hardware/physical_dma/{natif,port_oem}.rs`, le courtier et le banc partagent maintenant `cycle_ferme`. Sous verrou, le noyau exige un jeton courant, une identité sans alias supplémentaire, un domaine drainé sans prêt, moteur, traduction de données ou route active. Il pose la quarantaine avant les opérations faillibles. Il revalide l’unité et la même vue des pages à chaque borne, notamment juste avant la prise. La séquence consomme le port et s’arrête au premier refus. Seul le succès jusqu’au dernier contrôle permet au courtier de lever cette quarantaine. Un échec final peut donc suivre une restitution locale déjà effectuée. Aucune écriture compensatoire. Les contrôles répètent des lectures déjà autorisées. Aucun nouveau registre, droit, appel Live, reset, octet réseau ou octroi DMA/IRQ.
2. Dans `novaOS/kernel/src/admission_a8.rs`, l’affichage commun appelle `interruption`, mais sa définition dépendait de deux options. Le premier décalage entre appel et définition apparaît dans NovaOS `507b8760bab9d5ff0b9803e0e964b64aec4f73d6`, projeté en Kernel `64a27f07dc3bcba0a0f0272f0143d58f0b9b0f40`. Attribution par diff historique. Le témoin verrouillé reproduit E0425 avec les vrais pilotes passifs et le gestionnaire. Seule la condition du formateur disparaît. Il lit des champs déjà recueillis. Les chemins matériels, menus et refus restent inchangés.

## Résultats nouveaux

- Darwin ARM64 natif et x86_64 sous Rosetta, par architecture, 27 tests réussis au témoin et 30 au candidat. Les trois nouveaux tests couvrent repos et mauvaise clé, ordre et refus à chaque borne, perte locale après prise. Ils exercent le même code du port avec des pages RAM alignées et un retour de garde contrôlé. Les quinze bornes de refus sont sept pour TGP et huit pour ALX, dernière borne comprise. Des bits fictifs rendent les arrêts visibles dans un cas distinct du repos. Comparaison de la RAM aux bornes et à la sortie. TGP prend puis rend SWFLAG en succès. ALX conserve le masque INTx. Aucun test de cette série n’exécute les tables VT-d, le verrou noyau, la levée de quarantaine réelle ou la continuité d’une garde physique.
- Six tests du successeur sur magasin jetable, dont les deux formats, schéma et doublons, absence ou corruption d’objet, filiation, delta, lien, mode et alternates. Neuf tests communs réussis, avec refus des anciens reçus ou deltas incomplets même après recalcul de somme. Les sentinelles Make `-j8` mesurent la délégation. Les constructions ci-dessous sont de vraies exécutions Cargo.
- Index privé de 863 chemins, dont 239 Kernel. Neuf contrôles ABI, 48 sélecteurs, 257 fonctions et cinq contrôles des fiches réussis sous Apple Clang. Échec libc++ Homebrew reproduit également sur l’ancien verrou. Un premier passage Apple a omis `NOVAOS_TMPDIR` pour les fiches. Le passage complet utilise le profil documenté. Aucun changement de registre.
- Noyaux ordinaires x86_64 et AArch64, x86_64 `vtd-natif-q35` et `photo-decodeurs` construits des deux côtés. `live-admission-a8` seul passe de l’échec E0425 à une construction réussie. Le [comparateur](comparer.py) distingue douze paires, variantes dépouillées comprises. Huit identités intégrales, dont gestionnaire, deux pilotes passifs et acteur du modèle. Pour x86 ordinaire et Q35, les ELF de travail diffèrent hors des segments chargés et les sorties dépouillées sont identiques. Dans les deux formes optiques, les 22 octets chargés différents sont des numéros de ligne Rust diminués de un, même fichier, colonne et texte source. Instructions identiques. Prologue optique contrôlé à 49 368 octets hors registres sauvegardés, sans mesure de profondeur maximale. L’avertissement historique de chargement LLVM de rust-objcopy subsiste. Les sorties dépouillées comparées sont produites explicitement avec llvm-objcopy.

## Portée de la décision

Les [échanges Q35](../v025-ethernet-q35/README.md) et le [retrait](../v025-retrait-q35/README.md) restent attribués à leurs révisions et à l’Intel 82574L émulé. Cause MSI 3/4 inconnue, second appel de fermeture seul en Ring 3, ancien jeton contrôlé au courtier, sans titulaire concurrent ni injection tardive après scellement. Aucun transfert de qualification vers TGP/ALX.

Aucune VM, image, variable firmware, mesure de performance, collecte, exécution de menu ou manipulation physique dans ce lot. Les points 384 Mio, 4, 16, 32, 64 et 128 Gio ne sont pas rejoués. Aucun chemin d’allocation ou menu modifié, mêmes segments ordinaires et Q35, aucune voie OEM sur ArmVirt/GICv2. Le nouveau profil compilable et le diagnostic optique restent sans validation de démarrage à cette révision. Toute intégration affectant le démarrage physique reste conditionnée aux validations requises sur les deux PC. Aucune fusion ou publication par ce lot.
