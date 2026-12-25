# NovaNet sur les anneaux OEM automatiques · 12 décembre 2026

[English](README.en.md) · [Révisions et recette FR/EN](reproduire.md) · [Mesures, identités et SHA-256](resultats.json)

**Réception acquise dans le profil privé `ethernet-oem-novanet-ram` sur Q35.** Dix démarrages du candidat `abe19e27`, un seul ELF x86_64 pour les deux familles, 384 Mio, un vCPU et `-nic none`. Le pilote isolé héberge le service NovaNet. Un second processus Ring 3 exécute la station et utilise le service par IPC. Les pages, les descripteurs, les titres des processus, PORTAL, RECEIVE et les soldes du noyau sont réels dans l’invité. Annonces, lien, carte, garde et acquittements d’invalidation sont représentés en RAM. Le pair est interne. Aucun accès extérieur ni débit utile mesuré.

## Matrice du candidat

Chaque cellule « complet » comprend DHCPv4 et DHCPv6, DNS A et AAAA, ARP et NDP, IPv4 et IPv6 avec écho ICMP, UDP et TCP dans chaque famille IP. Un dialogue complet produit 26 TX et 20 RX, soit 2 698 et 2 330 octets Ethernet avec bourrage, hors FCS. Le service et le client ont relu le lien en bit/s, comparé leurs statistiques et fermé la session. Le noyau a vérifié la préservation du voisin RAM à chaque décision.

| Scénario par famille | Lien duplex intégral | TGP/I219 | ALX/E2400 | Sort du lot par famille |
|---|---|---|---|---|
| `nova-mille` | 1 000 Mbit/s | complet | complet | 1 rendu |
| `nova-cent` | 100 Mbit/s | complet | complet | 1 rendu |
| `nova-dix` | 10 Mbit/s | complet | complet | 1 rendu |
| `nova-reprise` | 1 000 → coupure → 100 Mbit/s | 2 complets | 2 complets | 2 baux successifs, chacun rendu une fois |
| `nova-due` | 100 Mbit/s puis coupure | RX 1 dû | RX 1 dû | conservation et réattribution refusée |

Le même port 71 conserve ses capacités locales. Les annonces du partenaire changent. `lien_oem.rs` et le calcul cuivre existant conduisent à la proposition du pilote, à la relecture MAC et à l’armement unique après copie. La politique de trames est fixée avant programmation. Le modèle ne livre aucun mode multigigabit OEM.

Dans `nova-reprise`, le premier pilote et son client ont les PID 1/4, incarnation et époque de lot 1, titre SEND `4611686018427387905`. Après la coupure, le premier bail refuse le dépôt même au retour. Après le premier rendu, les PID deviennent 5/8, incarnation et époque 2, titre `4611686018427387911`. Même démarrage et même unité RAM `13ef2000`, nouvelles pages, ancien titre et avis refusés, réception vide avant reprise. La file continue des commandes 1–5 aux commandes 6–10. La renégociation en place de [NET4SVC1](../v025-renegociation/README.md) reste distincte.

## Trajet contrôlé

1. Dans NovaKernel, `thread_probe.rs::installer_client` attribue les canaux. Le titre du lot appartient au pilote. Dans NovaNet, `backend.rs::oem` utilise le véritable `Endpoint` du service. Le service exécute en interne NEGOTIATE, OPEN et SET_LINK. Le client privé `OEMSVC01` ne possède que TX, RX et observation. Les fragments passent par les canaux existants, sans accès client aux pages DMA.
2. Dans NovaDrivers, `Port::reseau_oem`, `confirmer_oem`, `silicium::trame_oem` et [station_oem](../../../tests/ethernet_pci/net2/station_oem.rs) fixent la politique du bail, distincte de NET2. Adresses de station et du pair `52:54:00:12:34:56` et `02:4e:56:00:00:01`. Diffusion TX ARP/DHCPv4 et groupes IPv6 sollicités NDP ou DHCPv6 limités aux échanges attendus. Sens, couples de ports, champs de protocoles, longueurs 60–1 514 et bourrage nul contrôlés. Le profil antérieur reste le défaut.
3. `acteur.rs::invite_oem` utilise le même Port, le même `Depot<RecuPrive>`, la même détention et ses anneaux. Un seul encours par sens. [Regie::traiter](../../../tests/vtd_natif/invite_oem.rs) lit la trame TX de la case et appelle le [pair interne](../../../tests/vtd_natif/pair_novanet.rs) distinct du contrôleur. Dans la seule variante privée, l’octet 120 de la réponse TX à l’opération 3 indique si une réponse attend. Il n’accorde aucun crédit. Un silence ne dépose aucun RX. Récolte et solde nécessitent les contrôles du descripteur et du journal. Les attentes IPC ont lieu hors de `UNITES`.
4. Le [lecteur](../../../tests/vtd_natif/lire_novanet_oem.py) recalcule le meilleur mode à partir des annonces et reconstruit les trames indépendamment en Python. Il compare les octets au pair et à la remise, les rangs et index, le TX avant DD et le RX après retour. TGP livre la longueur sans FCS avec DD/EOP. ALX emploie le RFD de 8 octets et le RRD de 16 octets avec longueur augmentée de quatre. Le client redécode les réponses. Les empreintes cumulées avec préfixes de longueur correspondent pour le service et le client (`947150a358daf691`, `29f3f28d011b47e2`). Elles complètent les comparaisons d’octets.

## Contrôles de protocole et de retrait

La [station](../../../tests/ethernet_pci/net2/pile.rs) utilise les adresses et DNS obtenus par DHCP dans le réseau synthétique. Elle vérifie les réponses A/AAAA pour `nova.test`, résout le voisin et rejette le second traitement de l’écho ICMP. Les mêmes réponses valides sont proposées au décodeur avec un XID ou identifiant DNS étranger, puis avec l’identifiant attendu. Aucun serveur étranger n’a été sollicité. La perte UDP volontaire donne WOULD_BLOCK, suivie d’une nouvelle demande. La remise en file du doublon est refusée. Les charges supplémentaires de 16 et 256 octets sont IPv4. Chaque TCP attend sa temporisation logique après la perte du premier SYN, retransmet, échange les 11 octets de `novanet-tcp` et se ferme. Les TX 6, 8, 12, 18, 20 et 24 restent sans réponse. Aucune hypothèse de correspondance un pour un entre TX et RX.

- Par dialogue achevé, 46 avis envoyés et reçus avec un vrai passage bloqué → prêt imposé au premier RX. L’avis ne vaut ni fin de descripteur ni solde. Les refus couvrent notamment tiers, ancien titre, destination étrangère, longueur 2 049 et doublons. Les tests hôtes couvrent aussi groupe étranger, prêt avant accord, capacité, FCS et désaccord de longueur.
- Dans `nova-due`, la perte intervient pendant RECEIVE bloqué. Le TX est soldé dans le journal OEM. Le RX reste dû, la purge annule l’attente et les deux processus terminent avec transaction annulée et zéro paire facturée par le service. Le voisin reste inchangé. Le noyau retient respectivement 258/259 pages, cinq tables, contexte, route, index 6 et vecteur 86.
- Au total, 12 baux, 10 rendus et deux conservations. En ordre engagement, fin, solde, **TX 262/262/262 et RX 202/200/200**. Le lecteur a rejeté 1 526 mutations de champs, 2 378 mutations d’octets et 1 286 modifications d’ordre. Ce sont des contre-épreuves hors ligne.

## Défauts et limites

Le premier candidat `230acd56` a échoué au premier démarrage, `nova-mille-tgp`. Les sentinelles héritées des trames de 60 et 157 octets ne couvraient pas la queue de la première trame DHCP de 342 octets. L’opération 3 a conservé le lot à `[1,1,0,0,0,0]`, puis le contrôle de sortie a déclenché une panique après les sorties 255 et 12. Les neuf autres préparations n’ont pas démarré. `abe19e27` initialise les deux cases de 2 048 octets de chacune des 128 pages de données par sens avant exposition et vérifie tout le suffixe inutilisé, sans remplir les anneaux. [Régression](../../../tests/vtd_natif/bords_novanet.rs) sur les bornes, mutations et pages exclues. Même acteur dans les deux candidats.

Le premier lecteur de clôture comparait directement le chargeur source et la copie après `enroll-config`. La [régression](test_verifier.py) vérifie séparément le modèle et la copie avec le BLAKE2b de la configuration. Les 19 copies Q35, échec compris, ont été comparées intégralement avant retrait. Une faute de chemin de manifeste hôte a également été corrigée dans la recette privée. Le détail des contrôles et les autres incidents figurent dans la [recette](reproduire.md).

**v0.25.0 reste ouverte.** Des essais logiciels peuvent encore étendre les ruptures entre fragments, les tailles et les retours d’index de ce dialogue sur les mêmes baux. Le modèle attend au plus une réponse à chaque TX. Aucun RX spontané généralisé, aucune qualification de performance, de SMP général ou de périphérique physique. La garde de démarrage, les identités authentifiées, la remise ciblée du BAR, les effets MAC/PHY, les IRQ, le drainage et la continuité NVMe/AHCI sur les PC requièrent leurs preuves propres. Les limites [MSI historique 3/4 et fins anciennes](../v025-tardif/README.md) demeurent. A8 fermé, mandat physique 3 non engagé.
