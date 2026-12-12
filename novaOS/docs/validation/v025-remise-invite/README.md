# Ethernet v0.25.0 · Remise EFI de laboratoire au titulaire invité

[English](README.en.md) · [Recette FR/EN](reproduire.md) · [Résultats et SHA-256](resultats.json)

**Q35, 12–13 décembre 2026.** Sur 26 démarrages du même produit fermé, les deux nominaux aboutissent au retour du dépôt. Les 24 autres refusent l’éligibilité. Les 26 reçus restent conservés. Aucun contexte DMA ni route IRQ publié pour le lot, aucun armement, aucune trame et aucun rendu. Les deux PC restent refusés.

## Ce qui relie les preuves

1. **Démarrage.** Dans le seul profil privé `ethernet-oem-ferme-ram`, le BSP prépare deux désignations à la même initialisation de `boot_id`. Les deux mots de la source x86 habituelle forment l’identité courte et le préfixe de la longue. Deux autres tirages bornés complètent la longue. La publication de l’époque reste unique. Une panne du complément laisse la courte disponible. Une prise atomique retire l’origine longue une seule fois. La trace ne contient ni ces identités ni leur empreinte. Le préfixe commun satisfait `Inventaire::partage`. Le veto supplémentaire exige une pièce distincte.
2. **Titulaire.** Le [superviseur](../../../tests/vtd_natif/titulaire_ferme.rs) lance un vrai `Child`. L’[acteur](../../../tests/vtd_natif/acteur_remise_invitee.rs) lit CS, vérifie son PID par appel système et constate le refus de RECEIVE sur sa racine SEND. `Domain::titre_prive` contrôle dans la table le nœud, la racine, le propriétaire, le droit SEND seul et l’endpoint. L’acteur attend la sortie par rendements bornés. Il ne propose aucune identité de confiance.
3. **Réservation.** [Le registre](../../../tests/vtd_natif/registre_ferme.rs) réserve une seule fois dans `UNITES`. `confier_oem` inscrit ce même `RecuPrive` dans `Domain.oem`. `controler_remise_oem` réemploie `conduire_oem`. Sous Core, le reçu sort par propriété. La place reste occupée. Un appel imbriqué ne l’obtient pas. Après vérification du reçu, [la source de laboratoire](../../../tests/vtd_natif/remise_invitee.rs) exerce le producteur de coopération, la consommation de la pièce et le rapprochement du bail et des mappings.
4. **Transfert.** [La projection](../../../tests/vtd_natif/projection_fermee.rs) présente un gestionnaire PI/GCD et une carte finale synthétiques. Les registres de l’unité viennent de la même réservation. Les désignations de pages du modèle servent de clés dans un bus RAM. Les lectures passives s’effectuent dans une fenêtre du noyau, sans adresse BAR physique. Le gel de l’enfant, la durée, la carte, le titre MAC et les contrôles du domaine fermé restent obligatoires. `verifier_remise_fermee` conclut sous UNITES sans nouvel emprunt de Core, allocation, attente ou rappel du producteur.
5. **Décision et retour.** Le contrôle technique sous UNITES consomme la pièce. Une fois ce verrou relâché, le reçu est de nouveau contrôlé et le noyau valide sous Core le titre complet, le PID vivant et l’état du dépôt. La transition `Remise → Examine` sérialise la décision. Le contrôle final du reçu et celui du titulaire au retour peuvent encore invalider le résultat. La période reste suivie par le superviseur. Le reçu termine dans `Conserve`, y compris au nominal. Aucun résultat n’est réutilisable comme titre. La compilation exclut `installer_oem` et la campagne active pour ce profil.
6. **Contrôle indépendant.** L’instrumentation refuse et compte toute tentative d’écrire le contexte ou la route du SID 8. Le contrôle du registre recoupe toutes les pages du lot, les cinq tables, les mots de contexte et de route, les séquences et le voisin synthétique SID 24, DID 3, avec son témoin mémoire. Après collecte de l’enfant, un autre processus muni de sa propre capacité échoue sur les deux désignations. Le solde ne rend rien.

L’identité du firmware de plateforme, la garde antérieure au BSP, l’historique Boot, les deux tentatives EFI et les exclusions des agents persistants demeurent représentés. OVMF démarre l’invité. **La pièce contrôlée naît dans le noyau invité.** Aucune remise EFI authentifiée vers le noyau n’a été observée. Le voisin ne démontre aucune lecture NVMe ou AHCI.

## Matrice fermée

Chaque ligne est exercée pour **TGP/I219 et ALX/E2400** sur le même ELF x86_64. Un démarrage distinct par cas. Les nombres désignent les opérations EFI représentées, les étapes de reprise et les intervalles logiques. La décision et le retour sont deux bornes différentes.

| Cas par famille | EFI / reprise / intervalles | Décision | Éligible au retour |
|---|---|---|---|
| `ok` | 8 / 11 / 46 | Oui | Oui |
| `emission`, `incomplete` | 0 / 0 / 0 | Non | Non |
| `prefixe` (dernier octet différent), `sans` (pièce absente), `enfant`, `epoque` | 8 / 0 / 5 | Non | Non |
| `titre` (titre PI expiré), `garde` (rupture mémorisée) | 8 / 11 / 44 | Non | Non |
| `sortie-avant`, `retrait-avant` | 8 / 11 / 46 | Non | Non |
| `sortie-retour`, `retrait-retour` | 8 / 11 / 46 | Oui | Non |

Chaque démarrage observe le PID 1 puis le PID 2, deux clés distinctes, incarnation 1, époque 1, unité fictive `0xfed91000`, SID 8, DID 1, index réservé 6, vecteur 86. TGP conserve 258 pages et ALX 259, cinq tables chacun, séquence 0. Le refus de réutilisation porte sur l’origine, la pièce lorsqu’elle atteint la borne nominale, le reçu et la tentative du tiers. L’index réservé ne correspond à aucune route publiée.

L’injection « avant » intervient après l’examen technique et avant la décision sous Core. « Retour » intervient après cette décision et avant la validation finale. La sortie par PROCESS_EXIT et le retrait réel de la racine par `Domain::close` sont ordonnés par le superviseur sur un seul CPU. Une révocation des seuls descendants laisserait la racine valide. Le test ne mesure ni course SMP ni révocation spontanée. Les traces montrent l’ordre des appels et le statut des pièces. La ligne `FERME preuve` est écrite après l’injection « avant ».

## Témoins et limites de réception

- Sur le **second produit**, quatre témoins actifs `mix-tt/rr` rendent chacun après 26 TX et 21 RX soldés et cinq invalidations représentées. Les quatre `mix-due/sans` conservent. Les triplets engagement, fin, solde valent respectivement TX 0/0/0 et RX 1/0/0, puis TX 1/0/0 et RX 1/1/1. [Référence](../v025-capture-mixte/README.md). Leurs échanges ne font pas partie du contrôle fermé.
- Sur chaque ISA hôte, 5 tests de démarrage ordinaires, 6 privés, 62 de réservation, 51 d’unité, 33 de parcours, 69 à froid, deux contrôles privés séparés et 9 de dossiers. La chaîne hôte réexécute les 38 cas par famille, soit 152 au total. Les sondes intermédiaires des agents couvrent séparément 72 cas du dépôt et 28 projections. Rappel des limites dans la [recette](reproduire.md).
- Les deux relectures concordent. 4 640 mutations des séries fermées par lecture, 749 pour le témoin actif, 13 refus de compilation dont les deux profils de voisin complets. ABI à 48 sélecteurs et neuf verrous contrôlés. Les profils ordinaires, VT-d natif Q35, Live et diagnostic ont été construits et inspectés, sans exécution physique.
- Les 34 démarrages utilisent Q35 à 384 Mio, un CPU, VirtIO-blk et aucune carte réseau externe. Le contrôle est borné au même lot et n’ajoute aucune politique de dimensionnement mémoire. Les points 4, 16, 32, 64 et 128 Gio, ArmVirt, les autres menus, NET4 et le 82574L n’ont pas été rejoués. Le nouveau profil est exclu sur AArch64. Les modifications de sélection, de dépôt et de projection sont privées. L’époque ordinaire est contrôlée sur les deux hôtes et sur l’OEM actif. Les [six témoins EFI précédents](../v025-remise-fermee/README.md) restent à leur révision. Aucune équivalence binaire générale. MSI historique 3/4, réaffirmation IRQ invisible et drainage physique restent ouverts.

## Admission toujours fermée

| Plateforme et refus hors ligne | Raccord local possible | Première preuve externe et vérifications ultérieures |
|---|---|---|
| Dynabook Tecra A50-J, TGP 00:1f.6, 40 refus | Rapprocher un transfert ciblé PI/GCD et la reprise de l’enfant des mesures du voisin NVMe 58:00.0 sur unité partagée. | Le firmware de plateforme et un moniteur précoce authentifié doivent établir la garde des maîtres avant toute exposition. Le gestionnaire doit prouver la délégation exclusive de l’enfant et sa durée. Restent ME/SMM, Runtime, réveil, SWFLAG et la continuité NVMe. |
| MSI GE62 6QC, ALX 03:00.0, 30 refus, veto GM107 | Contrôler les déclarations d’alias et les trajets locaux, DMI et PEG dans les deux sens, séparément du bail AHCI 00:17.0. | Même garde initiale sur ce démarrage. L’intégrateur et le fournisseur du silicium doivent établir les routes et l’exclusion des agents. Restent la non-interférence GPU 01:00.0, INTx masqué et la continuité AHCI. |

**Prochain développement local proposé.** Transporter une pièce de laboratoire produite avant la sortie des services EFI vers le noyau du même démarrage. Réutiliser les mécanismes de [remise EFI/NVS](../v025-voisin-autonome/README.md) en séparant strictement les identités réseau et stockage. Définir après arbitrage comment lier la pièce amont, sa carte finale et son usage unique à la genèse BSP puis au titulaire créé plus tard. Exercer les refus de pièce d’un autre démarrage, de substitution et de consommation répétée avant toute publication. La pièce amont ne peut connaître par avance le PID ni les pages que le noyau allouera. La liaison authentifiée des identités 16/32 octets et la garde réelle restent absentes. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé.
