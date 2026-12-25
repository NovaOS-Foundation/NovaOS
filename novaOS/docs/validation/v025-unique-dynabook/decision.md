# Décision MOE · Premier diagnostic passif du TECRA A50-J

[Rapport](README.md) · [English](decision.en.md)

**Différer le premier passif.** Le laboratoire a qualifié le geste manuel et le refus hors cible. Aucune intervention sur PC, clé ou firmware n’est autorisée.

| Élément | Condition |
|---|---|
| Candidat laboratoire | NovaOS `5aeb4e8a7dc1acf50c1717c6626f4abcc27ff822`, un seul BOOTX64.EFI x86_64, 37 888 octets, sans certificat intégré |
| SHA-256 du fichier | `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| Fait manquant | Décision de la politique de chargement en vigueur sur le chemin prévu du TECRA pour ce fichier exact, révocations comprises |
| Passage au passif | Admission établie, risques de repli et retour revus, puis décision nominative distincte de la MOA pour machine, firmware, support, empreinte et périmètre |

L’[ancien relevé](../v025-passif-cible/resultats/README.md) indique Secure Boot désactivé pendant cet essai puis réactivé. L’état présent et la décision sur ce fichier restent inconnus. Le SHA-256 identifie l’artefact. Si la politique exige une autorisation, il faut établir que l’image est déjà admise. Une éventuelle édition autorisée différente demanderait une nouvelle qualification du fichier final. En cas d’inconnu ou de refus, s’arrêter sans changer Secure Boot, les clés ou les réglages.

## Lecture de l’écran après autorisation seulement

- Revoir les [conditions de départ](../v025-passif-cible/operateur.md) et la [sortie approuvée](../v025-passif-cible/recuperation.md). BIOS 2.90, I219-V13, câble débranché, aucune activation réseau, clavier EFI et console texte 80 × 25 minimum. Si le comportement autonome du firmware reste incompatible avec ces conditions, renoncer.
- Attendre « LAB 6 », relâcher les touches, presser brièvement **D** à la première invitation puis **V** à la seconde. Échap annule. Sans action l’attente expire. Toute anomalie, écran incomplet ou nouvelle invitation termine l’essai sans répétition.
- Photographier en privé pendant « Photo 15 s ». Relever le premier motif, produit, BIOS et étape PCI. Selon la progression, l’écran peut aussi montrer les fonctions localisées, les chemins, les unités décrites par DMAR, BME, la classe du voisin et la couverture mémoire observée. Un champ inconnu le reste.
- L’application revient au firmware même en cas de concordance. Le firmware peut proposer un autre démarrage ou réafficher l’invitation. Ne pas confirmer à nouveau. Aucune preuve de garde, de remise, de maîtrise du stockage ou d’aptitude à une prise Ethernet.
