// SPDX-License-Identifier: MIT
// Copie locale bornée. Aucun accès aux cibles décrites dans les tables.
struct extrait {
    uint8_t rsdp[36], racine[RACINE_MAX], dmar[DMAR_MAX];
    size_t nr, nd;
    struct zone origine[3];
    unsigned pas;
};
static bool somme(const uint8_t *p, size_t n) {
    uint8_t s = 0;
    while (n) s += p[--n];
    return !s;
}
static void copier(uint8_t *dest, const volatile uint8_t *p, size_t n) {
    for (size_t i = 0; i < n; ++i) dest[i] = p[i];
}
static enum constat sdt(const struct carte *m, uintptr_t a, const char *nom,
                        uint8_t *dest, size_t max, size_t *n) {
    const uint8_t *p = (const void *)a;
    if (!lisible(m,p,36,ACPI)) return BORNE;
    *n = le(p+4,4);
    if (*n < 36 || *n > max || !lisible(m,p,*n,ACPI)) return BORNE;
    copier(dest,p,*n);
    if (!egal(dest,nom,4) || le(dest+4,4) != *n || (dest[8] != 1 &&
        !(dest[8] == 2 && egal(nom,"DMAR",4))) || !somme(dest,*n))
        return INVALIDE;
    return EXACT;
}
enum phase_plan { INITIAL, MEMOIRE_EFI, RACINE_ACPI, REPERTOIRE, TABLE_DMAR,
                  CONFIRMATION, STRUCTURES, ETAT_PCI, CLASSE_VOISIN, STABILITE, PREPARATION, RETRAIT };
static enum constat extraire(EFI_SYSTEM_TABLE *st, const struct carte *m, struct extrait *x,
                             enum phase_plan *phase, unsigned *reste) {
    *phase = RACINE_ACPI;
    if (!table(&st->Hdr,EFI_SYSTEM_TABLE_SIGNATURE,sizeof *st)) return INVALIDE;
    const EFI_GUID v1 = ACPI_TABLE_GUID, v2 = ACPI_20_TABLE_GUID;
    const EFI_CONFIGURATION_TABLE *tables = st->ConfigurationTable;
    UINTN n = st->NumberOfTableEntries;
    if (!n) return ABSENT;
    if (n > BUDGET/sizeof *tables || (uintptr_t)tables % _Alignof(EFI_CONFIGURATION_TABLE) ||
        !lisible(m,tables,n*sizeof *tables,PROTOCOLE)) return BORNE;
    const uint8_t *r = NULL;
    bool moderne = false;
    for (UINTN i = 0; i < n; ++i) {
        const EFI_GUID *g = &tables[i].VendorGuid;
        bool v = egal(g,&v2,sizeof v2);
        if (!v && !egal(g,&v1,sizeof v1)) continue;
        if (r) return AMBIGU;
        r = tables[i].VendorTable;
        if (!r) return INVALIDE;
        moderne = v;
    }
    if (!r) return ABSENT;
    size_t nr = moderne ? 36 : 20;
    if ((uintptr_t)r%16 || !lisible(m,r,nr,ACPI)) return BORNE;
    x->origine[0] = (struct zone){(uintptr_t)r,(uintptr_t)r+nr};
    copier(x->rsdp,r,nr);
    r = x->rsdp;
    if (!egal(r,"RSD PTR ",8) || !somme(r,20) || r[15] != (moderne ? 2 : 0) ||
        (moderne && (le(r+20,4) != nr || !somme(r,nr) || !nul(r+33,3)))) return INVALIDE;
    *phase = REPERTOIRE;
    uintptr_t adr = moderne ? le(r+24,8) : le(r+16,4);
    x->pas = moderne ? 8 : 4;
    enum constat c = sdt(m,adr,moderne ? "XSDT" : "RSDT",x->racine,RACINE_MAX,&x->nr);
    if (c != EXACT) return c;
    x->origine[1] = (struct zone){adr,adr+x->nr};
    if (intersection(x->origine[0],x->origine[1]) || (x->nr-36)%x->pas) return INVALIDE;
    uintptr_t dmar = 0;
    for (size_t i = 36; i < x->nr; i += x->pas) {
        uintptr_t p = le(x->racine+i,x->pas);
        if (!lisible(m,(const void *)p,4,ACPI)) return BORNE;
        struct zone z = {p,p+4};
        if (intersection(x->origine[0],z) || intersection(x->origine[1],z)) return AMBIGU;
        for (size_t j = 36; j < i; j += x->pas) {
            if (!*reste) return BORNE;
            --*reste;
            if (le(x->racine+j,x->pas) == p) return AMBIGU;
        }
        // Uniquement les quatre octets de signature pour ignorer les autres SDT.
        if (egal((const void *)p,"DMAR",4)) {
            if (dmar) return AMBIGU;
            dmar = p;
        }
    }
    *phase = TABLE_DMAR;
    if (!dmar) return ABSENT;
    c = sdt(m,dmar,"DMAR",x->dmar,DMAR_MAX,&x->nd);
    if (c != EXACT) return c;
    x->origine[2] = (struct zone){dmar,dmar+x->nd};
    if (intersection(x->origine[0],x->origine[2]) || intersection(x->origine[1],x->origine[2]))
        return AMBIGU;
    for (size_t i = 36; i < x->nr; i += x->pas) {
        uintptr_t p = le(x->racine+i,x->pas);
        if (p != dmar && intersection((struct zone){p,p+4},x->origine[2])) return AMBIGU;
    }
    return EXACT;
}
static bool meme_extrait(const struct extrait *a, const struct extrait *b) {
    return a->pas == b->pas && a->nr == b->nr && a->nd == b->nd &&
        egal(a->origine,b->origine,sizeof a->origine) &&
        egal(a->rsdp,b->rsdp,a->pas == 8 ? 36 : 20) &&
        egal(a->racine,b->racine,a->nr) && egal(a->dmar,b->dmar,a->nd);
}

// Une occurrence effective de chaque préfixe a déjà été exigée. Le bus de
// départ vient de GetLocation sur le premier nœud du suffixe, jamais du rang.
static const struct trajet *resoudre(const uint8_t *s, unsigned seg,
                                    const struct trajet *v, unsigned n, unsigned *reste) {
    const struct trajet *p = NULL;
    unsigned d = (s[1]-6)/2;
    for (unsigned k = 0; k < d; ++k) {
        const struct trajet *r = NULL;
        for (unsigned i = 0; i < n; ++i) {
            if (!*reste) return NULL;
            --*reste;
            const struct trajet *t = v+i;
            if (segment(t) != seg || (t->bdf & 255) != s[6+2*k]*8u+s[7+2*k]) continue;
            if (!p ? bus(t) != s[5] :
                (p->profondeur+1 != t->profondeur || !prefixe(p,t,p->profondeur))) continue;
            if (r) return NULL;
            r = t;
        }
        if (!r) return NULL;
        p = r;
    }
    return p;
}

struct travaux {
    struct extrait premier, second;
    struct unite unites[UNITES_MAX];
    uint64_t affinites[UNITES_MAX];
    const uint8_t *portees[128];
    uint16_t segments[128];
    uint8_t roles[128];
    struct zone reserves[UNITES_MAX];
    uint32_t sid_irq[128];
};
static enum constat portee(const uint8_t *s, unsigned seg, bool reserve, struct travaux *w,
                           size_t index, struct trajet *v, struct bilan *b, unsigned *reste) {
    for (size_t i = 6; i < s[1]; i += 2)
        if (s[i] > 31 || s[i+1] > 7) return INVALIDE;
    for (size_t i = 0; i < index; ++i) {
        const uint8_t *a = w->portees[i];
        if (w->roles[i] != reserve) continue;
        if ((s[0] == 3 || s[0] == 4) && a[0] == s[0] && a[4] == s[4]) return AMBIGU;
        if (w->segments[i] != seg) continue;
        if (a[1] == s[1] && egal(a,s,s[1]) && !reserve) return AMBIGU;
    }
    w->portees[index] = s;
    w->roles[index] = reserve;
    w->segments[index] = seg;
    if (s[0] < 1 || s[0] > 4 || le(s+2,2) || (s[0] < 3 && s[4])) {
        ++b->inconnus;
        return EXACT;
    }
    if (s[0] >= 3) {
        if (reserve) return INVALIDE;
        // Un chemin à plusieurs sauts nécessite la localisation de
        // l'extrémité. N'inventer aucun numéro de bus de sortie.
        uint32_t sid = (seg<<16) | (s[5]<<8) | (s[6]<<3) | s[7];
        if (s[1] > 8) {
            const struct trajet *irq = b->chemin == EXACT ?
                resoudre(s,seg,v,b->localises,reste) : NULL;
            if (!*reste) return BORNE;
            if (!irq) { ++b->inconnus; return EXACT; }
            sid = irq->bdf;
        }
        for (size_t j = 0; j < b->irq; ++j) if (sid == w->sid_irq[j]) return AMBIGU;
        w->sid_irq[b->irq++] = sid; // source déclarée, sans état de route
        return EXACT;
    }
    const struct trajet *t = b->chemin == EXACT ?
        resoudre(s,seg,v,b->localises,reste) : NULL;
    if (!*reste) return BORNE;
    if (!t) { ++b->inconnus; return EXACT; }
    if (!reserve && w->unites[b->unites-1].tous) return INVALIDE;
    if (s[0] == 2 && t->bdf == 0xfe) return DIFFERENT;
    if (s[0] == 2 && !t->parent) { ++b->inconnus; return EXACT; }
    if (s[0] == 1 && t->parent) return INVALIDE;
    if (reserve) return EXACT;
    unsigned touches = 0;
    for (unsigned i = 0; i < b->localises; ++i) {
        const struct trajet *a = &v[i];
        bool enfant = a->profondeur > t->profondeur && prefixe(a,t,t->profondeur);
        // Comme portee de 5U, la portée de type 2 inclut le pont.
        if (a != t && !(s[0] == 2 && enfant)) continue;
        if (v[i].affectation) return AMBIGU;
        v[i].affectation = b->unites;
        ++touches;
    }
    if (!touches) ++b->inconnus;
    return EXACT;
}

// Même sous-ensemble que 5I pour DRHD, RMRR, RHSA et chemins classiques.
// Toute extension non interprétée bloque l'attribution résiduelle.
static enum constat decrire(struct travaux *w, struct trajet *v, struct bilan *b,
                            struct zone pe, unsigned *reste) {
    const uint8_t *p = w->premier.dmar;
    size_t n = w->premier.nd;
    if (n < 48 || p[36] < 31 || p[36] > 63 || p[37] > 7 || !nul(p+38,10)) return INVALIDE;
    b->ir_demande = p[37] & 1;
    b->opt_in = p[37] & 4;
    b->hors_largeur = ((pe.fin-1) >> p[36]) > 1;
    unsigned na = 0, ns = 0, lignes = 0;
    for (size_t i = 48; i < n;) {
        if (n-i < 4) return BORNE;
        const uint8_t *r = p+i;
        unsigned type = le(r,2), taille = le(r+2,2);
        if (taille < 4 || taille > n-i) return BORNE;
        i += taille;
        if (type == 3) {
            if (taille != 20 || le(r+4,4)) return INVALIDE;
            if (na == UNITES_MAX) return BORNE;
            uint64_t base = le(r+8,8);
            for (unsigned j = 0; j < na; ++j) if (base == w->affinites[j]) return AMBIGU;
            w->affinites[na++] = base;
            continue;
        }
        if (type > 1) { ++b->inconnus; continue; }
        if (++lignes > UNITES_MAX) return BORNE;
        unsigned pos = type ? 24 : 16;
        if (taille < pos) return BORNE;
        uint64_t base = le(r+8,8);
        unsigned seg = le(r+6,2);
        if (base%4096 || (base >> p[36]) > 1 || r[5]) return INVALIDE;
        if (!type) {
            if (!base || base > UINT64_MAX-4096 || r[4] > 1 || (!r[4] && taille == pos))
                return INVALIDE;
            for (unsigned j = 0; j < b->unites; ++j) {
                struct unite u = w->unites[j];
                if (u.base == base || (u.segment == seg && u.tous)) return AMBIGU;
            }
            w->unites[b->unites++] = (struct unite){base,seg,r[4]!=0,0};
            b->globales += r[4];
        } else {
            uint64_t limite = le(r+16,8);
            if (r[4] || limite < base || (limite >> p[36]) > 1 || limite%4096 != 4095 ||
                limite == UINT64_MAX || taille == pos) return INVALIDE;
            struct zone z = {base,limite+1};
            for (unsigned j = 0; j < b->exceptions; ++j)
                if (intersection(z,w->reserves[j])) return AMBIGU;
            if (intersection(z,pe)) b->conflit = true;
            w->reserves[b->exceptions++] = z;
        }
        while (pos < taille) {
            const uint8_t *s = r+pos;
            if (taille-pos < 2 || s[1] < 8 || s[1] > 38 || s[1]%2 || s[1] > taille-pos)
                return BORNE;
            if (ns == 128) return BORNE;
            enum constat c = portee(s,seg,type==1,w,ns++,v,b,reste);
            if (c != EXACT) return c;
            pos += s[1];
        }
    }
    for (unsigned i = 0; i < na; ++i) {
        bool trouve = false;
        for (unsigned j = 0; j < b->unites; ++j) trouve |= w->unites[j].base == w->affinites[i];
        if (!trouve) return INVALIDE;
    }
    if (!b->unites) return ABSENT;
    unsigned cible = 0;
    for (unsigned i = 0; i < b->localises; ++i) {
        unsigned u = v[i].affectation;
        bool explicite = u != 0;
        if (!u && b->chemin == EXACT && !b->inconnus) {
            for (unsigned j = 0; j < b->unites; ++j)
                if (w->unites[j].tous && w->unites[j].segment == segment(v+i)) u = j+1;
        }
        if (!u) { ++b->sans_portee; continue; }
        v[i].affectation = u;
        if (explicite) ++b->explicites;
        else ++b->par_defaut;
        ++w->unites[u-1].fonctions;
        if (v[i].bdf == 0xfe) {
            cible = u;
            b->cible = explicite ? EXPLICITE : RESIDUEL;
        }
    }
    b->unite_cible = cible;
    if (cible) b->voisins = w->unites[cible-1].fonctions-1;
    return EXACT;
}
