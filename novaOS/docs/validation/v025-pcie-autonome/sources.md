# Références techniques · Technical references

[FR](README.md) · [EN](README.en.md) · [Sept empreintes relues / seven verified source hashes](../v025-pcie-voisins/sources.sha256) · [Liens vers les fichiers épinglés / pinned source links](../v025-pcie-voisins/sources.md)

| Éditeur, version et passage / publisher, version and passage | Usage et portée / use and scope |
|---|---|
| Linux `97d73c8251226cf27cc6656b4c542869bb8c69fa`, drivers/ata/libahci.c:692 et drivers/nvme/host/pci.c:1841 | Arrêt moteur et ordre de lecture après phase de CQ. Engine stop and ordering after CQ phase. GPL-2.0-or-later et GPL-2.0 respectivement. |
| FreeBSD `833d39bd2e38421a14ea489a956261a0fa993fbc`, sys/dev/ahci/ahci.c:2332 et sys/dev/nvme/nvme_qpair.c:533,681 | Vérification de CR après ST et distinction entre notification et complétion après reprise. Check CR after ST and distinguish notification from completion after restart. BSD-2-Clause. |
| TianoCore edk2-stable202502, PciIo.c:1245, AhciMode.c:1536 et NvmExpress.c:1236–1305 | Localisation, arrêt, libération possible de tampons et fermeture de protocoles. Location, stop, possible buffer release and protocol closure. BSD-2-Clause-Patent. |
| UEFI Forum [2.11 §7.4.6](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) | Frontière des services après ExitBootServices. Service boundary after exit. |
| NVM Express [Base 2.1, files et doorbells](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.1-2024.08.05-Ratified.pdf#page=108) | Distinguer SQ, CQ, phase et attribution. Separate SQ, CQ, phase and attribution. |
| Intel [AHCI 1.3.1, PxCMD, PxCI et FIS](https://www.intel.com/content/dam/www/public/us/en/documents/technical-specifications/serial-ata-ahci-spec-rev1-3-1.pdf) | Lire état moteur, erreur et compte d’octets. Check engine state, errors and byte count. |
| Intel [VT-d 5.0 D51397-017, chapitres 6 et 11](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=290) | Distinguer traduction, remappage et acquittement d’invalidation. Separate translation, interrupt remapping and invalidation acknowledgement. |

Les sept fichiers ont été relus aux empreintes publiées. Pour les spécifications, consultation ciblée des passages disponibles et réemploi des références du lot 1. Aucune certification de conformité. Les sources externes servent à comprendre le matériel. Aucune copie de code tiers ni redistribution des spécifications dans ce lot. Toute réutilisation de leur texte ou source reste soumise aux licences et notices correspondantes. Les routines et lecteurs repris du projet conservent leurs licences. Aucun de ces textes n’établit le comportement du firmware des deux PC.

All seven file hashes were checked. Specification work used available excerpts and the earlier references. No conformance certification. External code informed interpretation only. No third-party code copied or specifications redistributed here. Reuse remains subject to each licence and notice. Project routines and readers retain their licences. None establishes either PC’s firmware behaviour.
