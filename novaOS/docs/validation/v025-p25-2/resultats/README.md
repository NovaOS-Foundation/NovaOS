# P25-2 · Observations physiques du 10 décembre 2026

[English](README.en.md) · [Diagnostic de départ](../README.md) · [Complément proposé](../../v025-p25-2b/README.md)

## Provenance et portée

La MOA confirme un déroulement normal et l’extinction automatique des deux machines. Aucun incident signalé. Délai exact, BIOS et menu effectifs, état individuel de Secure Boot pendant et après, câble, vérification du fichier, relecture du support et détail du retour système ne sont pas attestés séparément ici. Ne pas importer les conditions de P25-1. Pour les essais suivants, inscrire par défaut « aucun incident signalé » et consigner à part les contrôles effectivement déclarés.

Référence logicielle P25-2 d8f50a89a7a07a30ec06135e7abe941132439165, [image attendue](../identite.json). Les 19 HEIC originaux et leurs sommes sont privés. Les photos 5744 à 5752 donnent les pages 1 à 9 du [MSI](M.txt), 5753 à 5762 les pages 1 à 10 du [Dynabook](D.txt). Transcription visuelle, avec développement des répétitions et des GUID, puis comparaison aux empreintes affichées. Deux ambiguïtés corrigées sur la photo et par contrôle global, 87C8BAD7 et le dernier 8 de 51DD8B21…C748. Les pages sont ordonnées par numéro. Les blancs de fin de ligne sont omis.

Exécuter `python3 -B relire.py` dans ce dossier. Le lecteur recalcule les 20 chemins FV reconstruits et les deux SHA-256 du corps ASCII joint par LF sans LF final. Il exige le refus du Dynabook par le lecteur complet. Dix altérations rejetées. Une somme d’affichage ne signe ni le firmware, ni le support, ni les relations omises. Les numéros de handles ne valent que pour un seul démarrage.

## MSI GE62 6QC · extrait P25-2 complet, deux réserves

335 handles et 584 lignes globales. Les 133 lignes affichées décrivent le périmètre sélectionné. H32, E2400, est géré par B51=D51=I51, version A, fichier FV B1D4863C-71FC-4BB9-9D9A-A5DE27F8F6B7. Les trois pointeurs sont déclarés dans son image. H6 est l’enfant PCI unique, avec NII 3.1 et chemin. B51 gère également le chemin de H32. Ce sont des candidats de ciblage à résoudre à neuf. Ni la provenance du binaire ni sa capacité de drainage ne sont établies.

* Les ouvertures PCI sur H32 totalisent 15 par addition des multiplicités. Gestion et enfant A51 valent chacun 1, GET de A234 vaut 1 et BY_HANDLE de A335 vaut 12. B234 renvoie à I227, fichier 634E8DB5-C432-43BE-A653-9CA2922CC458. I335 publie D6A2CB7F-6A18-4E2F-B43B-9920A733700A sans chemin complet. A50 teste les chemins de H6 et H32. Ces autres ouvertures imposent une revue de leurs usages et de leur durée. Le compte concorde avec P25-1 sans prouver une continuité entre démarrages.
* H219 est géré par B72, image I73 distincte. La racine a 15 autres enfants directs et couvre le démarrage H23. Exclure toute déconnexion globale. Les 13 marqueurs de stockage du périmètre sont H7 à H17, H23 et H24. Pour chacun, A51 a une ligne 04 sur PATH, y compris N3 sur H23. TEST_PROTOCOL constate la présence du protocole. Cette trace seule n’établit aucun pilotage du stockage par A51. La sélection P25-2 ne recense pas systématiquement les usages externes de chaque autre agent.
* Décision possible dès maintenant, limiter l’étude du retrait au gestionnaire NIC et à sa branche, examiner les utilisateurs annexes et les effets de Stop sur les voisins. Aucun second relevé identique nécessaire. Le drainage, la garde DMA/IRQ, la séparation ACS/P2P dans les deux sens et la non-interférence GM107 restent ouverts. Veto maintenu.

## Dynabook Tecra A50-J · observations partielles, refus maintenu

578 handles et 1 282 lignes globales. H82, I219-V13, B117=D117=I117 version 2900, fichier FV 493618A1-35EE-47FC-BC7A-76F150BE202A. Enfant direct H61, NII 3.1, SNP et services réseau. 80 offres sur 45 descendants visibles. H19 porte une ouverture SNP 30 par A137, gestion avec exclusivité sur **cette interface**. Aucun titre exclusif sur le BAR ou le contrôleur ne s’en déduit. Plusieurs relations enfant convergent, par exemple H16 depuis H17 et H30. Examiner toutes les branches avant tout choix d’ordre.

H406, A172, I175, 20 autres enfants directs, sept marqueurs de stockage et démarrage H72 sous la racine. Le même identifiant de fichier de bus 3C1DE39F-D207-408A-AACC-731CFB7F1DD7 apparaît sur MSI. Tailles et versions diffèrent. Aucune identité des exécutables n’en découle.

### Cause exacte et décision

Dès cee75dee7f37509f52384e1f5cd00adaf9563b84, le rendu P25-2 borne à 10 × 16 lignes **après** collecte et comparaison. Au-delà de 160, borner conserve 159 lignes et ajoute STOP avant calcul du SHA. Les plafonds d’inventaire 4 096 et 16 384 n’ont pas déclenché ce message. Les 32 premières lignes, 80 offres et deux résumés de racine laissent 45 lignes auxiliaires jusqu’à H34 A141. Le nombre exact de lignes perdues est inconnu. Les 1 282 lignes globales ne sont pas la longueur du rapport.

Il manque les autres ouvertures de la NIC, le graphe utile au-delà de H34, les images des agents dont A137 et le recoupement des usages externes avec stockage et démarrage. La somme couvre le STOP. Les photos ne peuvent restituer la suite. P25-2B est donc justifié uniquement sur Dynabook. Il doit refaire les identités locales dans le même instantané. Même complet, il reste à établir la garde initiale et continue, les décodeurs et l’exclusivité BAR, les agents persistants et le drainage effectif avant reprise.

[UEFI 2.11, services de protocoles](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) · [Driver Binding et Stop](https://uefi.org/specs/UEFI/2.11/11_Protocols_UEFI_Driver_Model.html) · [GUID EDK II stable202502](https://github.com/tianocore/edk2/blob/edk2-stable202502/MdePkg/MdePkg.dec). Aucune déconnexion autorisée. A8 fermé, v0.25.0 ouverte.
