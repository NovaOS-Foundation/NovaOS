# Première pré-stable autonome · proposition du 10 décembre 2026

[English](README.en.md) · [Matrice et sources par domaine](matrice.md) · [Lot Ethernet](../validation/v025-net2/README.md) · [Décision de sortie](../reconciliation-v0300/jalon-prestable.md) · [Calendrier existant](../reconciliation-v0300/proposition.md)

## Décision proposée

Garder les deux PC obligatoires. Prioriser un bail de bout en bout avec le véritable courtier et, en parallèle, une lecture autonome du voisin après EFI. Aucun essai physique n’est prêt. A8 fermé, veto GM107 et 70 refus maintenus. v0.25.0 reste ouverte. Ce dossier ne modifie aucun jalon officiel.

## Ce qui a été examiné

La [matrice](matrice.md) donne 45 lots de travail, leurs prérequis, leur cible, leur coût indicatif et le critère encore ouvert. **État** S spécifié, I implémenté dans la portée indiquée, M testé sur modèle, G exécuté en invité, P observation physique passive uniquement, ? service complet non retrouvé dans la sélection. Aucun P ne signifie Ethernet actif qualifié. Les niveaux peuvent viser des parties différentes d’une ligne. Les dossiers historiques valent à leur révision. Seul le lot Ethernet lié décrit les exécutions nouvelles.

**Revue** E signifie examen ciblé du critère et de ses pièces, P examen partiel. Les tests de pilote, le registre et les verrous ont été relus ou rejoués dans la portée indiquée. Pour le reste, lecture ciblée de code, décisions et résultats antérieurs. Index lexical de 1 165 chemins versionnés C, C++, Rust, assembleur et Swift, hors catalogue généré, avec tests et exemples. Les chemins identiques dans des dépôts différents comptent séparément. 121 fichiers sont cités à un passage précis. Chercher un terme ne démontre ni présence d’un service ni absence de code. Exemple, TLS peut désigner le stockage local d’un thread.

**Non examinés** en profondeur, les variantes hors profils, les dépendances tierces transitives, l’ensemble des commandes, les droits de redistribution de chaque firmware, chaque rôle protocolaire, les scénarios de panne physiques et la reproductibilité native complète. Vérifier ces points par manifestes de distribution et essais de sortie. Aucun verdict global de sécurité, de conformité ou de couverture.

### Révisions

[Objets, arbres, empreintes et passages](sources.json). Les liens Git identifient les objets privés, y compris les commits non publiés. Utiliser localement `git -C ../NovaKernel show SHA:chemin` en remplaçant le dépôt, le SHA et le chemin. Depuis la racine NovaOS, `python3 -B novaOS/docs/audit-architecture-030/verifier.py` contrôle les objets, les ancres, la parité structurelle et le graphe. Fournir en argument le reçu de l’assemblage **mesuré** pour contrôler aussi ses neuf apports.

- Base intégrateur 3803e0fa, puis candidat mesuré 52ee1d16. Seuls les verrous Kernel 84d23581 → 2c0514f9 et Drivers a2e6093b → e947bc16 changent. NovaNet 2ec802c3 et six autres fournisseurs inchangés. Les lignes hors Ethernet utilisent les mêmes entrées pertinentes. CUT est un passage séparé.
- NovaCoreUtils 543aeb99 est verrouillé. La pointe locale 7567578b ajoute un commit documentaire, neuf chemins. NovaFS f38b6404 est verrouillé. cf61fb95 ajoute deux commits de livraison et de reprise, 21 chemins hors moteur. Ne pas substituer ces pointes. Les cinq autres fournisseurs, dont NovaNet, correspondent à leurs verrous.
- Hors assemblage, NovaUI 303e2269, NovaWM cf27aeb4 (NovaUI.rev concorde) et NovaGPU 8b336f02 sont des prototypes hôtes locaux. Leur présence change le constat des audits de migration. Pas de dépendance graphique imposée au serveur. .github 97684125 porte le profil documentaire. Aucune branche GitHub trouvée pour les trois prototypes, NovaToolchain et les trois NovaCompat lors du relevé. Ces quatre dernières destinations n’ont pas de source locale recensée. Leur besoin fonctionnel demeure distinct.

## Ordonnancement soumis à la MOE

Les engagements viennent du [jalon](../reconciliation-v0300/jalon-prestable.md), du [contrat plateforme](../reconciliation-v0300/contrat-plateforme.md), de la [connectivité](../reconciliation-v0300/connectivite.md) et de la [recette serveur](../reconciliation-v0300/acceptation-serveur.md). Les regroupements, coûts et portes intermédiaires ci-dessous sont proposés. Les reliquats antérieurs restent dus. Toute nouveauté hors gel va par défaut après la stable.

| Fenêtre | Travaux parallélisables et condition de passage |
|---|---|
| v0.25.0 | Lier droits, files et crédits à l’incarnation du courtier. Mesurer perte et retrait sous cette autorité. En parallèle, sur Q35, maintenir séparément NVMe puis AHCI/SATA après le relais. Exiger une nouvelle commande **émise par le noyau autonome**, secteur témoin distinct, complétion, IRQ attribuée, aucune écriture et continuité des protections jusqu’au drainage. Le [lot 1](../validation/v025-pcie-voisins/README.md) s’arrêtait au stationnement. Proposer le placement de cette porte à la MOE. Clôture Ethernet seulement après garde continue, décisions physiques distinctes puis trafic complet sur les deux cartes. |
| Avant et pendant .26 | Amorcer mémoire, SMP, temps, entropie et contrats ABI en parallèle. Traiter les reliquats comptes/ACL, données surprotégées et cron. Terminer configuration, routage, DHCP/DNS opérationnels, NTP et pare-feu. Conditionner SSH/SFTP/SCP de .26.1 à la garde, aux droits et à la cryptographie. Lancer les dépendances USB et radio assez tôt. |
| .27 et .27.1 | SDK Rust/C/C++, documentation FR/EN, POSIX nécessaire, chargeur, instances et paquets. Amorçage croisé possible avant la chaîne native. Décider identité des objets P9 avant de figer droits persistants et restauration. |
| .28 | Distribution signée, installation autonome, secours, mise à jour atomique et retour vérifié avec droits et formats compatibles. Exercer les coupures. Chiffrement, sauvegarde et réenrôlement doivent fonctionner ensemble. |
| .29 | Intégrer le serveur et les connectivités obligatoires. Exécuter Rust, C et C++, Cargo, lieur et débogueur sous NovaOS sur les deux ISA. Reconstruire puis démarrer NovaOS depuis les sources installées. Geler les entrées de revue, répéter après correction pertinente. |
| .30 | Première pré-stable autonome seulement après S01–S16, DOC, SVC, CRON, matrice réseau, charge CPU, installation physique autorisée, reprise et auto-compilation. Archiver les clients par ISA et lancer le suivi de compatibilité binaire ascendante. La stable exige une décision ultérieure. |

Le serveur inclut aussi VLAN, agrégation, mDNS/DNS-SD, LDAP(S), Kerberos, HTTP/1.1 et 2, WebDAV, QUIC/HTTP3, 802.1X, WireGuard, IPsec/IKEv2, NFSv4.1/4.2, SMB 3.1.1, iSCSI, SNMPv3, Syslog TLS, SMTP, IMAP et MQTT. Conserver les rôles exacts de la matrice ratifiée. G10/H13, multi-interface, SDK bilingue, garde native et cryptographie hybride sont obligatoires. Le Secure Boot entièrement post-quantique et les compatibilités étendues gardent leur calendrier distinct.

## Dépendances à arbitrer tôt

1. **Temps et identité**. L’heure authentifiée peut dépendre du réseau et de certificats qui exigent déjà une date fiable. Décider une origine de temps bornée au démarrage et le refus explicite en son absence. Garder les délais de bail sur horloge monotone.
2. **Garde et récupération**. Séparer amorçage minimal de NovaKeyStore et authentification complète pour éviter une dépendance circulaire. Décider qui autorise la première clé, ce qui survit à la restauration et quand réenrôler. Refaire les contrôles d’identité sur un clone P9. Un retour logiciel ne doit pas restaurer des droits révoqués.
3. **CPU, mémoire et IRQ**. Le plafond de 16 et les masques fixes demandent une évolution avant le minimum de qualification de 1 024 CPU. Tester l’échec d’allocation partielle, l’équité SMT/NUMA, le retrait pendant acquittement et le petit profil 384 Mio. Ne pas déduire le placement de la seule présence de SRAT.
4. **Amorçage des outils**. Séparer SDK croisé, hôte de construction natif et produit reconstruit. Recenser générateurs, objets Git latéraux, outils de signature et licences avant de rendre l’hôte facultatif. Pour la cryptographie, arbitrer la refonte puis vérifier normes, bibliothèques et identifiants avant gel.
5. **Périmètre serveur**. Arbitrer les profils d’erreur matérielle, watchdog, veille et retrait dynamique. Proposer arrêt sûr si une plateforme ne permet pas une reprise bornée. Aucun élargissement de droit ni obligation de hot-plug universel n’en découle.

### Lecture des charges

P0 ouvre le prochain échange, P1 bloque l’autonomie ou une exigence approuvée, P2 demande un choix de profil, P3 reste hors chemin critique. Les cibles abrégées 25–30 désignent v0.25.0 à v0.30.0. Les dépendances portent sur la sortie du domaine dans la portée requise à chaque étape. Par exemple .25 exige un sous-ensemble IPC, pas la totalité du chantier CPU.

Fourchettes de travail restant en semaines-personne de cinq jours, pour une équipe connaissant le code, avec intégration, preuves et documentation, réemploi des bibliothèques compatibles et un cycle correctif. Confiance faible pour le matériel, les protocoles, la cryptographie et les compilateurs, moyenne au mieux ailleurs. Hors délais externes, nouvelle carte et réécriture imprévue. Une preuve matérielle impossible rend la durée indéterminée. Ne pas sommer les lignes qui partagent les mêmes travaux. Réestimer après le premier relais autonome, le choix de garde et un premier compilateur natif.

## Relecture et limites du comptage

14 domaines ont fait l'objet d'un examen ciblé et 31 d'un examen partiel. Les quatre dépôts réservés sans révision exploitable dans ce relevé (NovaCompatPOSIX, NovaCompatDarwin, NovaCompatWin32 et NovaToolchain) n'ont pas de source de fournisseur à citer. Vérifier de nouveau leurs références avant planification détaillée. Aucun état privé hors Git n'est inclus.

Depuis la racine, `python3 -B novaOS/docs/audit-architecture-030/termes.py | cmp - novaOS/docs/audit-architecture-030/termes.json` reproduit le [comptage](termes.json) par dépôt et mot, commentaires compris. Les zéros dépendent des extensions, des révisions et de l'orthographe. Les 140 passages cités dans 121 fichiers résultent de lectures ciblées complémentaires. Les empreintes seules ne démontrent aucune exécution.

Le contrôle compare le sous-arbre projeté CoreUtils au reçu. Une contre-épreuve substituant une identité incorrecte est refusée. Le contrôle ne remplace pas l'assembleur. Pour qualifier une nouvelle pointe, réexaminer les entrées modifiées et les lignes qui en dépendent. Cette proposition ne modifie aucune décision officielle.
