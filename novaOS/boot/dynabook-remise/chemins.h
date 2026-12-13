// SPDX-License-Identifier: MIT
// Accès mémoire seulement. Les plages EFI validées ne valent jamais garde DMA.
static uint64_t le(const uint8_t *p, unsigned n) {
    uint64_t x = 0;
    while (n) x = (x << 8) | p[--n];
    return x;
}
static bool egal(const void *p, const void *q, size_t n) {
    const uint8_t *a = p, *b = q;
    for (size_t i = 0; i < n; ++i) if (a[i] != b[i]) return false;
    return true;
}
static bool nul(const uint8_t *p, size_t n) {
    while (n) if (p[--n]) return false;
    return true;
}
struct carte {
    struct cle_pci *index; // triplets triés [premier, après-dernier, type lisible]
    UINTN nombre, cle, taille, pas;
    uint32_t version;
    void *descripteurs;
};
static enum constat obtenir_carte(EFI_BOOT_SERVICES *bs, struct carte *m, UINTN capacite) {
    m->taille = capacite;
    EFI_STATUS s = bs->GetMemoryMap(&m->taille, m->descripteurs, &m->cle, &m->pas, &m->version);
    if (s == EFI_BUFFER_TOO_SMALL || m->taille > capacite) return BORNE;
    if (s) return SERVICE;
    if (!format(m->taille, m->pas, m->version)) return INVALIDE;
    m->nombre = m->taille/m->pas;
    return EXACT;
}
static enum constat indexer(struct carte *m, struct bilan *b) {
    for (size_t i = 0; i < m->nombre; ++i) {
        const EFI_MEMORY_DESCRIPTOR *d = (const void *)((uint8_t *)m->descripteurs + i*m->pas);
        uint64_t a = d->PhysicalStart, pages = d->NumberOfPages;
        if (a%4096 || !pages || pages > (UINT64_MAX-a)/4096) return INVALIDE;
        m->index[i] = (struct cle_pci){{a, a+pages*4096,
            d->Type | (d->Attribute & EFI_MEMORY_RP ? LECTURE_INTERDITE : 0) |
            (d->Attribute & EFI_MEMORY_RUNTIME ? PERSISTANT : 0)}};
        if (d->Type >= EfiLoaderCode && d->Type <= EfiBootServicesData) b->pages_boot += pages;
        if (d->Type == EfiRuntimeServicesCode || d->Type == EfiRuntimeServicesData ||
            (d->Attribute & EFI_MEMORY_RUNTIME)) b->pages_runtime += pages;
    }
    if (!distinctes(m->index, m->nombre, 0)) return AMBIGU;
    uint64_t precedent = UINT64_MAX;
    for (size_t i = 0; i < m->nombre; ++i) {
        const uintptr_t *z = m->index[i].valeur;
        if (i && m->index[i-1].valeur[1] > z[0]) return AMBIGU;
        if (!sensible(z[2])) continue;
        if (precedent != z[0]) ++b->intervalles;
        b->pages_initiales += (z[1]-z[0])/4096;
        precedent = z[1];
    }
    return EXACT;
}
enum usage { ACPI, PROTOCOLE, PROGRAMME };
static bool lisible(const struct carte *m, const void *p, size_t n, enum usage u) {
    uintptr_t a = (uintptr_t)p;
    if (!etendue(p,n) || a+n > (1ull<<47)) return false;
    size_t i = 0, fin = m->nombre;
    while (i < fin) {
        size_t k = i+(fin-i)/2;
        if (m->index[k].valeur[1] <= a) i = k+1;
        else fin = k;
    }
    for (uintptr_t haut = a+n; a < haut; ++i) {
        if (i == m->nombre || m->index[i].valeur[0] > a) return false;
        uintptr_t t = m->index[i].valeur[2];
        if (t & LECTURE_INTERDITE) return false;
        t &= UINT32_MAX;
        bool acpi = t == EfiACPIReclaimMemory || t == EfiACPIMemoryNVS;
        if (u == PROGRAMME ? t != EfiLoaderData && t != EfiLoaderCode :
            u == ACPI ? !acpi : t != EfiBootServicesData && t != EfiRuntimeServicesData)
            return false;
        a = m->index[i].valeur[1];
    }
    return true;
}

struct trajet {
    const uint8_t *noeuds; // emprunt EFI local, jamais renvoyé
    EFI_PCI_IO_PROTOCOL *io;
    uint32_t bdf, hid, uid;
    bool parent, bme;
    unsigned profondeur, affectation;
    enum constat etat;
};
static unsigned bus(const struct trajet *t) { return (t->bdf >> 8) & 255; }
static unsigned segment(const struct trajet *t) { return t->bdf >> 16; }
static unsigned df(const struct trajet *t, unsigned i) {
    const uint8_t *p = t->noeuds + 12 + 6*i;
    return p[5]*8u+p[4];
}
static enum constat decoder(const struct carte *m, struct trajet *t) {
    const uint8_t *p = t->noeuds;
    if (!lisible(m,p,12,PROTOCOLE)) return BORNE;
    if (le(p,4) != 0x000c0102) return INVALIDE;
    t->hid = (uint32_t)le(p+4,4);
    t->uid = (uint32_t)le(p+8,4);
    if (t->hid != 0x0a0341d0 && t->hid != 0x0a0841d0) return NON_GERE;
    for (unsigned i = 0; i <= 256; ++i) {
        const uint8_t *q = (const void *)((uintptr_t)p+12+6*i);
        if (!lisible(m,q,4,PROTOCOLE)) return BORNE;
        if (le(q,4) == 0x0004ff7f) {
            if (!i || df(t,i-1) != (t->bdf & 255)) return DIFFERENT;
            t->profondeur = i;
            return EXACT;
        }
        if (le(q,4) == 0x0004017f) return AMBIGU; // autre instance
        if (le(q,4) != 0x00060101) return INVALIDE;
        if (!lisible(m,q,6,PROTOCOLE)) return BORNE;
        if (q[4] > 7 || q[5] > 31) return INVALIDE;
    }
    return BORNE;
}
static bool prefixe(const struct trajet *a, const struct trajet *b, unsigned n) {
    return a->hid == b->hid && a->uid == b->uid && segment(a) == segment(b) &&
           a->profondeur >= n && b->profondeur >= n &&
           egal(a->noeuds+12,b->noeuds+12,6*n);
}
// Un parent de chemin unique par bus observé et réciproquement. Chaque
// préfixe PCI doit avoir son propre handle et sa propre localisation.
static enum constat filiation(struct trajet *v, unsigned n, unsigned *reste) {
    for (unsigned i = 0; i < n; ++i) {
        const struct trajet *a = v+i;
        if (a->bdf == 0xfe && a->profondeur != 1) return DIFFERENT;
        unsigned parents = 0;
        for (unsigned j = 0; j < n; ++j) {
            if (i == j) continue;
            const struct trajet *b = v+j;
            unsigned d = a->profondeur;
            if (*reste < d) return BORNE;
            *reste -= d;
            if (a->uid == b->uid && a->hid == b->hid && segment(a) != segment(b))
                return AMBIGU;
            if (segment(a) != segment(b)) continue;
            bool branche = d == b->profondeur && prefixe(a,b,d-1);
            if ((bus(a) == bus(b)) != branche || (branche && prefixe(a,b,d))) return AMBIGU;
            if (b->profondeur < d && prefixe(a,b,b->profondeur)) {
                if (b->bdf == 0xfe) return DIFFERENT;
                v[j].parent = true;
                ++parents;
            }
        }
        if (parents+1 != a->profondeur) return ABSENT;
    }
    return EXACT;
}
static void chemins(const struct carte *m, struct trajet *v, struct bilan *b, unsigned *reste) {
    b->chemin = EXACT;
    for (unsigned i = 0; i < b->localises; ++i) {
        if (v[i].etat == EXACT) v[i].etat = decoder(m,&v[i]);
        if (v[i].etat == EXACT) ++b->chemins;
        else if (b->chemin == EXACT) b->chemin = v[i].etat;
    }
    if (b->chemin == EXACT) b->chemin = filiation(v,b->localises,reste);
    if (b->chemin != EXACT) return;
    for (unsigned i = 0; i < b->localises; ++i) {
        if (v[i].profondeur == 1) ++b->directs;
        else ++b->branches;
    }
}
