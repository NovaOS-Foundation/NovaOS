// SPDX-License-Identifier: MIT
// Une base publiée ne localise pas à elle seule une ressource. Confronter
// toute la page à la carte validée, avant même une éventuelle consultation
// du détenteur. UC dans la carte signifie capacité, pas attribut effectif.
static struct ressources_boot pages_boot(const struct periode *p, const struct carte *m,
                                          const struct travaux *w) {
    struct ressources_boot r = {.periode=p};
    for (unsigned i = 0; i < p->bilan->unites; ++i) {
        uint64_t base = p->unites[i].base;
        if (!base || base%4096 || base > UINT64_MAX-4096) { ++r.conflits; continue; }
        struct zone z = {base,base+4096};
        bool interdit = intersection(z,p->pe);
        for (unsigned j = 0; j < p->bilan->exceptions; ++j)
            interdit |= intersection(z,w->reserves[j]);
        if (interdit) { ++r.conflits; continue; }
        // indexer a déjà refusé tout chevauchement de descripteurs.
        const EFI_MEMORY_DESCRIPTOR *page = NULL;
        for (size_t j = 0; j < m->nombre; ++j) {
            const EFI_MEMORY_DESCRIPTOR *d = (const void *)((const uint8_t *)m->descripteurs+j*m->pas);
            if (couvre((struct zone){d->PhysicalStart,d->PhysicalStart+d->NumberOfPages*4096},z)) {
                page = d;
                break;
            }
        }
        if (!page) ++r.absentes;
        else if (page->Type != EfiMemoryMappedIO) ++r.type;
        else if ((page->Attribute & (EFI_MEMORY_UC|EFI_MEMORY_RP)) != EFI_MEMORY_UC)
            ++r.interdites;
        else ++r.presentes;
    }
    return r;
}
