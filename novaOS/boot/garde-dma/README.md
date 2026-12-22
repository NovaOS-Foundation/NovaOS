# Garde DMA avant ExitBootServices

`nova_garde_pmr.h` et `limine.patch` ajoutent à Limine 10.8.5 l'armement des
régions protégées VT-d (PMR) de toutes les unités, entre `GetMemoryMap` et
`ExitBootServices`. Rien n'est fait si le noyau ne demande pas la garde
(`garde-dma-pmr` dans NovaKernel). Le noyau installe ensuite sa traduction en
refus par défaut, puis seulement rend les PMR.

Les plages du firmware sont toujours reprogrammées : sur le Dynabook TECRA
A50-J elles sont vides, et poser `PMEN.EPM` seul ne protégerait rien.

- `chargeur.sh archive source` : construction depuis l'archive vérifiée.
- `test_hote.c` : unités simulées (`cc -std=gnu11 -fsanitize=address,undefined`).
- `imitateur/` : premier étage EFI réservé au banc QEMU Q35. Il reproduit le
  comportement VT-d relevé sur le Dynabook. Ne jamais le placer sur une clé.

Qualification sous QEMU seulement. Aucun essai physique.
