// SPDX-License-Identifier: MIT
// Corps unique inclus après la sélection de l'édition et du PE courant.
// Entrées st, bs et pe. Résultats c, etape et plan, sans pointeur emprunté.
// L'inclusion conserve aussi l'unité de traduction historique à l'identique.
struct cible c = {SERVICE, SERVICE, INCONNU};
enum etape etape = AUCUNE;
if (bs->LocateHandleBuffer && bs->GetMemoryMap && bs->AllocatePool && bs->FreePool)
    identite(bs, &c);
struct plan plan;
volatile uint8_t *octets = (volatile uint8_t *)&plan;
for (size_t i = 0; i < sizeof plan; ++i) octets[i] = 0;
if (c.produit == EXACT && c.bios == EXACT) c.pci = ethernet(st,&etape,&plan,pe);
