# PCIe v0.25.0 · maintien du stockage pendant un retrait ciblé

[English](README.en.md) · [Feuille de route](roadmap.md) · [Rejeu, révisions et limites](reproduire.md) · [Sources](sources.md) · [Mesures](mesures.json) · [Isolation](isolation.json)

**Décision demandée le 10 décembre 2026.** Retenir la qualification Q35 des deux voisins séparément. Autoriser ensuite le lot Ethernet indépendant sous les contrôles existants. L’admission des deux PC reste refusée. A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` maintenu.

## Ce qui devient réutilisable

Dans NovaKernel `84d2358114c27cb2eb837b38c79ab23c5e453fb8`, `hardware/physical_dma/tables.rs::verifier_voisins` compare le registre attendu du courtier aux copies des tables. Le contrôle parcourt les contextes et les feuilles, vérifie les droits et la disjonction des cadres, exclut les réservations fournies et vérifie toutes les entrées de remappage des interruptions, y compris les absentes. Une route exige le RID entier, son index, un vecteur et une destination distincts en tant que paire. Le nombre de domaines et de routes vient des entrées. Aucun identifiant Ethernet ou de stockage ne décide du verdict commun.

Portée stricte VT-d classique, vecteurs non partagés en xAPIC, pages de 4 Kio, sans alias ni ATS. L’appelant reste responsable de l’inventaire complet, de l’origine et de la stabilité des copies, de la topologie, de la génération et des acquittements. Les comparaisons par balayage peuvent être quadratiques. Une erreur de provenance, une entrée supplémentaire, un épuisement ou un mode non représenté doit interdire la prise. Aucun droit public ajouté. Le noyau autonome relit aussi la fonction arrêtée et le dernier secteur en mémoire dans les deux profils de laboratoire.

## Expérience réellement exécutée

NovaOS mesuré à `5d59edbb383734e0dbf0fb5b153016843ba784a6`. OVMF, services de retrait, rappels de deux bindings de test partageant une image, Limine et noyau autonome s’exécutent sous Q35 TCG x86_64. Le [banc de stockage](../../../tests/efi_cooperation/src/stockage.rs) reste dans l’intégrateur. Les cibles et le stockage sont émulés. Aucun pilote Ethernet physique ne participe.

- L’unité appartient au banc fermé. La commande PCI initiale du stockage permet déjà la maîtrise du bus. Le banc coupe celle-ci, masque INTx, vérifie le repos et exige de simples consultations PCI_IO. L’intervalle qualifié commence avec la traduction restrictive installée avant allocation du prêt. Le passé OVMF, les autres allocateurs et la prise d’un disque système déjà géré restent hors preuve.
- EDU cible 00:04.0, domaine 1, vecteur 225. EDU voisin 00:05.0, domaine 2, vecteur 226. Stockage 00:06.0, domaine 3, entrée 3, vecteur 227. Les mêmes adresses virtuelles DMA aboutissent à des cadres distincts. Trois supports Block I/O en RAM demeurent suivis séparément. La génération 17 est unique.
- Cinq lectures de 512 octets par démarrage, LBA 8 à 12, avant Stop, dans Stop enfant puis parent, au retour et après retrait des traductions et de la route de la cible. La dernière lecture se produit aussi dans le cas privé d’acquittement. Elle ne solde jamais la cible.
- Après cette cinquième lecture, arrêt volontaire du stockage, BME coupé et MSI ou MSI-X désactivé avant le relais. Les pages, le domaine et la route réservée restent conservés. Le noyau vérifie le stationnement PCI. Si les registres et la file concordent, il vérifie aussi tables et secteur déjà lu. Dans le cas 15 la vérification s’arrête avant ce second contrôle. Aucune lecture disque autonome après EFI, aucune preuve de disponibilité continue pendant ce relais.
- Dix pauses QMP par passage. Le [lecteur](valider.py) rapproche série, ordre des appels, traces des traductions, invalidations et routes du modèle, copies mémoire, BAR et compteurs bloc. Il reconstruit les files et complétions sans les verdicts de l’invité. Les lectures QMP et la trace partagent le modèle QEMU. Elles ne couvrent pas tous les états intermédiaires d’un silicium.

| Voisin exclusif par VM | NVMe émulé | ICH9 AHCI et SATA émulés |
|---|---|---|
| Identité, fenêtre relue | 1b36:0010, BAR0 64 bits à `0xc000000000`, 16 Kio | 8086:2922, BAR5 à `0x80200000`, 4 Kio |
| Droits DMA des cinq pages dans l’ordre IOVA | lecture, écriture, lecture, écriture, écriture | lecture et écriture, écriture, lecture, absente, écriture |
| Complétions par démarrage | Deux créations de files puis cinq lectures, CID, phase et tête contrôlés. Sept MSI-X sur le premier vecteur, second masqué | Cinq READ DMA EXT, FIS de retour, PRDBC et fin de commande contrôlés. Cinq MSI |
| Support synthétique de 8 Mio | Lecture seule | Base protégée par calque jetable, exigence de zéro écriture même dans le calque |
| Total des huit démarrages retenus | 40 lectures, 56 IRQ, zéro écriture | 40 lectures, 40 IRQ, zéro écriture |

Pour chaque profil, à 384 Mio, le cas 3 diffère la libération précoce et clôt le bilan RAM avec rétention. Le cas 11 conserve trois associations malgré le succès UEFI. Le cas 15 omet le dernier WAIT malgré l’égalité tête/queue à 176. Ces deux derniers cas restent en quarantaine. Le même PE du cas 3 a réussi à 4, 16, 32, 64 et 128 Gio. **Aucune page du prêt n’est recyclée**, même après clôture. Les autres contrôles et les premiers essais sont séparés dans le [relevé](reproduire.md).

## Décisions par machine

**Dynabook Tecra A50-J, I219-V13.** Le témoin NVMe donne un critère concret de préservation. Garder les 40 refus. Il manque la garde depuis les premières allocations, le contrôle du gestionnaire B117, de H72/NVMe et de la racine H406 du [relevé P25-2B](../v025-p25-2b/resultats/README.md), le titre PI/GCD et l’exclusivité BAR malgré décodeurs, alias et agents SMM/ME. Démontrer le repos MAC/PHY, SWFLAG, la livraison et le drainage des IRQ. LGMR inactif à une lecture ne couvre pas cet intervalle.

**MSI GE62 6QC, E2400.** Préserver B72/H219, H23 et SATA en bornant B51 selon [P25-2](../v025-p25-2/resultats/README.md). Exiger la même garde initiale. Garder les 30 refus ACS/P2P et le veto GM107 jusqu’à preuve de non-interférence bidirectionnelle. Établir la livraison MSI ALX sous masque INTx, le repos MAC/PHY et le drainage. Les MSI du stockage n’établissent rien sur la livraison ALX. Les identifiants de handles sont propres aux collectes.

## Lot Ethernet proposé pour arbitrage

Commencer par raccorder les échanges du pilote isolé à la pile existante sous bail borné. Distinguer soumission, complétion locale, réception du pair et retour à l’application. Exiger perte puis reprise de lien, retrait sans réemploi incertain et rapprochement avec un pair indépendant. Tester séparément les deux profils puis la [matrice réseau](roadmap.md). Examiner la frontière du verrou NovaNet avant toute évolution de ses sources. Sur PCIe, l’étape utile suivante est le maintien d’un voisin déjà géré sur reprise EFI et changement de génération, avec refus des anciens acquittements. Chaque ouverture physique exige une décision distincte.
