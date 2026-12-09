# Ethernet PCIe v0.25.0 · invité NovaOS sous Q35

[English](README.en.md) · [Deux PC](machines.md) · [Verrous et outils](entrees.json) · [Reproduction](reproduire.md) · [Observations filtrées](observations.json) · [Empreintes](SHA256SUMS)

**9 décembre 2026. 12/12 verdicts attendus sur 82574L émulé. A8 fermé, v0.25.0 ouverte.** Le pilote Ring 3, le courtier et les applications sont ceux de l’assemblage Foundation. Le nouveau travail porte sur le banc, la mesure des complétions et la relecture. Aucun changement de pilote, de noyau, de démarrage, d’ABI, de droit ou de verrou fournisseur.

## Qui fait quoi

- Dans `msix`, le pilote invité construit NVT1 avec les 16 octets de corrélation du démarrage. Il soumet les descripteurs sur le port, vérifie NVR1 et demande la fermeture. Le courtier privilégié valide la soumission, pilote les files, contrôle les octets et les interruptions et décide du retrait. Le modèle e1000e de QEMU consomme les descripteurs et effectue les transferts virtuels.
- Le pair Python du superviseur, extérieur à la VM, reçoit la requête sur une paire de sockets Unix et fabrique NVR1. Le filtre QEMU capture le trafic. Le superviseur rapproche capture, journal du pair, série invitée, traces IRQ et lectures QMP. Ces points d’observation partagent le même banc. Aucun deuxième invité, câble ou tiers de confiance. La corrélation n’authentifie personne.
- En ICMP et UDP4, le pilote sert le canal Ethernet du service et du client invités. La suite ajoute l’application UDP SDK et le serveur TCP invité, sorties 0. Le pair et la liaison à pertes restent externes. Le [modèle NV25](../v025-echange-nv25/README.md) reste distinct.

## Ce qui a été observé sur le candidat

| Parcours | Constats |
|---|---|
| MSI-X | Soumission invalide refusée puis soumission admise. À l’entrée de la fermeture du port, lecture indépendante des quatre pages dans l’ordre IOVA. Les deux trames de 60 octets correspondent au pair et au PCAP. DD TX et DD/fin RX présents, quatre IRQ, retrait réussi. |
| Sans réponse | Le pair reçoit NVT1 et s’abstient de répondre. À l’arrêt, le descripteur TX porte DD et les octets concordent. RX est resté libre. La collecte échoue, la route est retirée et les pages restent en quarantaine. La complétion du modèle se distingue du succès de la collecte conjointe. |
| Suite IP | 930 trames dans les deux sens, 611 émissions avec complétions ordonnées et 608 livraisons après le filtre de pertes. Les rangs TX 7, 8 et 25 ont chacun leur DD local. La relecture compare la capture après pertes et les indices par direction, y compris au bouclage. 1 153 remappages observés. |
| ICMP et UDP4 | Un aller-retour chacun. En UDP4, l’observateur distingue la racine dormante du banc de la nouvelle racine. Aucune conclusion sur une racine OEM inconnue. |
| Perte du pilote, faute DMA, IRQ hors session | Le pilote disparu ne restitue rien, même si deux trames sont visibles. La faute DMA est attribuée à la source 0038, page 5000 hexadécimale, cause 6. L’IRQ inattendue ne livre aucune notification de session. Les refus gardent les cadres concernés. |
| Voisins | Refus SATA, NVMe et xHCI avant admission, sans trafic. Dans `multi-faute`, la faute du domaine réseau est attendue. La route et le domaine voisin restent cohérents. Les lectures du disque de données continuent après la faute, sans écriture ni FLUSH supplémentaire. Le témoin interne reste inchangé. Le succès terminal de ce scénario constate le confinement. |

Sur les quatre retraits nominaux, huit WAIT achevés, plus de contexte ni de route Ethernet et huit cadres réalloués au CPU avec marques vérifiées. Sur ces quatre parcours et le délai, la VM a repris après le verdict terminal. Deux observations espacées d’au moins deux secondes hôtes montrent BME coupé, état des tables, empreintes de huit pages, capture, nombre d’événements tracés et compteurs disque stables. En quarantaine, certaines traductions restent épinglées. L’invité stationne après le verdict. Cette fenêtre borne les observations aux témoins et aux instants indiqués. Elle ne démontre ni absence universelle de transaction transitoire ni résistance à un nouvel accès actif après retrait.

## Provenance et corrections

Base `22f0da147b16d42d6440089daaf8cfad025fda77`. Construction comparative à `0faad4a45f20faabd2da3ab6f3eba025c1c2a503`, campagne finale à `68ab2631c3437c3228d15f214c6423e516a1426c`, arbre `cde1bf29735ad2db3f62a776be5f47f65a08be23`. Les ajouts de revue sont documentaires. Les neuf verrous sont identiques. Les reçus reflètent les révisions intégratrices et leurs preuves de filiation.

Deux constructions au même chemin, cible Cargo neuve, profil `vtd-natif-q35` x86_64 sans système. Identité des 187 chemins système distincts de `novaos.d` (répertoires comparés récursivement) et des 45 entrées de sortie, dont les ELF embarqués. Même ELF de travail `5fd73605b274f220c508107173b1b098a2e4d70b49d520fdce2ace98b67c500e`. Même ELF dépouillé dans chaque préparation `2d116b0cb5f011607f5b0df0887e72a9720cbc49fd35327819c59e80b5a48e7a`. Avertissements conservés, dont le SIGABRT de rust-objcopy sur le script de construction hôte (libLLVM.dylib introuvable). Cargo termine et le dépouillement explicite par llvm-objcopy réussit.

Deux défauts du premier raccord remontent à `0faad4a4`.

1. Le lecteur du PID cherchait encore le verrou sous l’ancienne racine relative. Refus avant VM, copie retirée intacte. `a2fa09c3200ab5df9dfaf8d7ee40750372fe07ec` rattache ce lecteur au verrou partagé et ajoute sa régression.
2. Les douze parcours à cette révision sont conservés séparément. Création, ouvertures des VM, contrôles de confiance et retrait sous verrou, mais le parent relisait aussi le SHA de la copie hors verrou. Aucun écart ni accès concurrent constaté. Le candidat supprime cette lecture. Le parent transmet le SHA initial puis celui du journal précédent. L’enfant vérifie sous verrou l’accord lié au SHA effectivement lu, à l’image et au scénario, puis contrôle la copie avant et après utilisation. Les douze ouvertures ont été rejouées sur cette nouvelle chaîne.

La première suite comptait 934 trames, 615 TX et 612 livrées. Le différentiel des captures se chiffre à quatre ACK TCP sortants sans données de moins sur le candidat, deux par famille IP. La cause temporelle exacte reste inconnue. Les deux passages conservent trois séries de 96 tours et les mêmes rangs de perte. Le nombre de lectures du voisin varie aussi, avec deux lectures supplémentaires après faute dans chaque cas.

Une seule copie inactive 5M par campagne. PK, KEK, db, dbx et politique vérifiées, seules initialisations spéciales admises `certdb=04000000` et `VendorKeysNv=01`. Original vérifié, retrait confirmé sous verrou, verrou libéré. Cinq tests de rapprochement et raccord, quatre tests de verrou sur données fictives et dix altérations de traces rejetées à la relecture. Les interceptions avant ouverture ne comptent pas comme démarrages.

## Limites

Q35 TCG, un CPU, 384 Mio. Les marches de tables et le contrôle des cadres du banc sont bornés à cette RAM. Les points 4, 16, 32, 64 et 128 Gio ne sont ni exécutés ni crédités. Aucun chemin commun invité ou réglage mémoire modifié. Pas de nouvelle campagne ArmVirt/GICv2, Rosetta, menus, ABI, registre ou fiches. Les [treize scénarios historiques](../v025-courtier-ethernet/qualification.md), dont le prolongé et le double domaine nominal, gardent leur portée. Les nouveaux refus et échanges ont leurs propres observations. Aucun essai physique, TGP ou ALX actif, aucune qualification de débit, installation ou autorisation de démarrage.
