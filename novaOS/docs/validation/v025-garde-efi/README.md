# Protection du premier prêt et retrait EFI sous VT-d

[English](README.en.md) · [Révisions, essais et rejeu](reproduire.md) · [Sources](sources.md) · [Mesures](mesures.json) · [Isolation](isolation.json)

**Décision proposée.** Accepter le résultat pour le seul banc Q35 TCG x86_64. Maintenir le refus des deux PC. Aucune page ne retourne à l’allocateur et aucun droit Live ne découle du verdict, même favorable. A8 fermé, v0.25.0 ouverte, gel 33bfa7c6 maintenu.

## Ce qui a été exécuté

Le [producteur EFI](../../../tests/efi_cooperation/src/unite.rs) est privilégié et limité au laboratoire. OVMF lance le PE. Deux bindings de test partagent une image. Le répartiteur UEFI appelle réellement les deux étapes de Stop. Un support GPT en RAM, en lecture seule, permet à Limine de démarrer le noyau autonome sans accorder un domaine général à un contrôleur de disque. Le banc n’émule ni I219 ni E2400. Les handles de gestion sont de test. Le producteur associe explicitement au prêt une fonction EDU de QEMU.

1. Le début de la garantie est borné. OVMF laisse Command à 7 sur les deux EDU. Le banc exige deux fonctions neuves au repos, sans commande DMA précédente selon le contrat fermé du modèle. Il coupe la maîtrise du bus, masque INTx, vérifie les registres et réserve onze pages de contrôle NVS. Aucune conclusion sur les allocations antérieures du firmware. Aucun remplacement à chaud d’une racine active.
2. Installation d’une racine sans contexte présent, file d’invalidation et remappage des interruptions sans compatibilité. Publication explicite des lignes de 64 octets et barrières sur le profil sans ECAP.C. Après le premier WAIT et activation vérifiée, réservation NVS de trois pages pour le dossier, le prêt et le témoin. Le premier prêt intervient après publication des droits bornés et le deuxième WAIT.
3. À IOVA 0x1000, 00:04.0 (SID 32, domaine 1) lit uniquement la page 0x6001000. 00:05.0 (SID 40, domaine 2) lit et écrit la page 0x6002000. Les routes 1 et 2 vérifient le SID et délivrent les vecteurs 225 et 226. Les transferts et les MSI sont provoqués séparément. La traduction de la lecture cible est observée. Le registre interne de données EDU cible ne fait pas l’objet d’une comparaison indépendante.
4. Après une lecture et une interruption cible, le producteur ferme ses émissions avant Stop. Le contexte et la route restent installés pendant les rappels. Le voisin effectue cinq allers-retours avec marque distincte et cinq MSI traitées, avant Stop, dans les rappels enfant et parent, au retour et après invalidation cible. La fiche CPU peut être libérée. Les cinq tentatives de réallocation EFI de la page échouent et son motif reste intact aux observations. Les trois interfaces bloc et les ouvertures surveillées restent stables.
5. Le retrait efface le contexte, la feuille et la route cible. Les descripteurs demandent les invalidations de contexte, IOTLB et cache d’interruptions, avec drainage en lecture/écriture selon CAP. Les WAIT écrivent à des emplacements distincts les séquences 4353, 4354 et 4355 de la génération 17. QEMU élargit l’invalidation du cache de contextes à toute l’unité. La traduction et la route du voisin persistent et fonctionnent ensuite. Le banc arrête volontairement ses émissions avant la sortie EFI.
6. Après le rappel de sortie et le passage par Limine, NovaKernel lit lui-même les registres avant et après copie, les onze pages complètes, le témoin et le dossier NVS. Les adresses de contrôle sont fixées par ce profil. Le signal de reprise du superviseur ne confère aucun droit.

## Contrôle indépendant et refus

L’[observateur QMP](../../../tests/efi_cooperation/observation.py) suspend l’invité à dix bornes par démarrage. Il lit directement mémoire et registres avant et après allocation, avant prêt, avant Stop, dans les deux rappels, au retour, après retrait, dans le rappel de sortie EFI et dans NovaKernel. Il reconstruit les tables attendues, y compris les entrées absentes. Le [lecteur](valider_garde.py) rapproche ces observations du journal du moteur VT-d, des ouvertures EFI et de la série noyau. Il vérifie notamment les écritures de commande, les descripteurs consommés, les valeurs écrites par WAIT, les traductions et les destinations MSI dans leur ordre. Aucune désactivation enregistrée pendant cet intervalle.

| Cas à 384 Mio | Observation discriminante | Décision noyau |
|---|---|---|
| 0, 3 | Retrait complet, dont demande anticipée dans le cas 3. Les trois acquittements sont présents | FERME_RAM, pages retenues |
| 1 | Enfant détaché, erreur parent, deux ouvertures résiduelles | Quarantaine |
| 11 | Succès agrégé et trois ouvertures résiduelles | Quarantaine |
| 4 | Dette DMA du modèle malgré les acquittements de l’unité | Quarantaine |
| 13 | Rappel tardif injecté dans le modèle après scellement | Quarantaine |
| 15 | Dernier WAIT volontairement omis dans la file réelle. Tête et queue valent 176. Les soldes RAM seuls permettraient la fermeture | Quarantaine, contrôle noyau des tables et acquittements négatif |

Le cas 15 démontre la nécessité d’un acquittement distinct de la consommation de la file. Il ne reproduit pas une perte physique d’acquittement. Les revendications du gestionnaire, transactions résiduelles de son modèle et cas tardif restent simulés. QMP est extérieur au producteur, mais partage QEMU avec le modèle VT-d. Les bornes, la trace et le code du profil fermé étayent la continuité sur ce parcours. Ils ne détectent pas toute écriture transitoire entre deux lectures ni un agent caché. Aucun accès DMA interdit ni MSI de SID incorrect n’a été injecté dans un périphérique. Les droits sont vérifiés par relecture, les refus de traces falsifiées hors ligne. Pas de preuve de cohérence des caches physiques, de drainage du tissu PCIe, de fraîcheur inter-démarrages ou de maîtrise SMM. Pas de preuve de service IRQ continu après stationnement du voisin, ni de visibilité sur chaque reprise interne de Limine.

## Conséquences pour les pilotes et les machines

NovaDrivers renforce le solde privé masqué. Une lecture alignée Command/Status absente, incohérente, instable ou indiquant une interruption en attente bloque la restitution même sous masque INTx. Aucune écriture W1C. TGP exige aussi la stabilité de FWSM/MANC autour du sceau et conserve le contrôle SWFLAG. Les régressions sur lecteurs RAM couvrent la lecture manquante, le statut en attente, le changement de gestion et la perte de SWFLAG. Une valeur nulle ne garantit ni livraison MSI ni repos. Un fournisseur sans observation reste en refus. Ces contrôles ne sont pas exercés sur le silicium par EDU ou par les acteurs isolés.

**Dynabook Tecra A50-J, I219-V13.** Garder les [40 refus](../v025-trajets/trajets.json). Établir la garde dès les premières pages réelles et la maîtrise des allocations de B117 et des autres agents identifiés par [P25-2B](../v025-p25-2b/resultats/README.md). Exiger le titre PI/GCD et l’exclusivité BAR, fermer les incertitudes sur décodeurs, alias, SMM et ME. Préserver H72/NVMe et la racine H406. Démontrer le repos MAC/PHY, SWFLAG, la maîtrise des IRQ et les soldes terminaux.

**MSI GE62 6QC, E2400.** Garder les 30 refus et le veto GM107. Résoudre les trajets ACS/P2P dans les deux sens, les alias et décodeurs et la non-interférence du GPU. Borner B51, préserver B72/H219, H23 et SATA d’après [P25-2](../v025-p25-2/resultats/README.md). Exiger la même garde initiale, la livraison MSI avec INTx masqué, l’arrêt MAC/PHY et le drainage. Les MSI EDU n’établissent aucune de ces propriétés ALX.

**Prochain arbitrage.** Introduire un voisin de stockage PCI émulé à domaine borné, avec lecture témoin et contrôle de ses IRQ autour de Stop. Éprouver ensuite une seconde génération et les reprises EFI, sans recyclage avant solde vérifié. Sur chaque plateforme il faudra une origine de garde et une maîtrise démontrée de tous les allocateurs avant toute délégation de Stop. À défaut, maintenir le refus. Après qualification propre au contrôleur seulement, soumettre un échange borné avec rapprochement du pair et restitution vérifiée. Aucun essai physique demandé ici.
