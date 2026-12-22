// SPDX-License-Identifier: BSD-2-Clause
/*
 * Garde DMA de NovaOS : arme les régions protégées (PMR) de TOUTES les unités
 * VT-d entre GetMemoryMap et ExitBootServices. Le firmware coupe sa traduction
 * pendant ExitBootServices ; les PMR couvrent alors toute la mémoire vive
 * jusqu'à la traduction en refus par défaut installée par le noyau.
 *
 * Les plages laissées par le firmware ne sont jamais reprises telles quelles :
 * sur le Dynabook, elles sont vides (base au-delà de la limite).
 *
 * Inclus dans common/lib/misc.c. Aucun service UEFI, aucune allocation.
 */
#ifndef NOVA_LIRE32
#define NOVA_LIRE32(a) mmind(a)
#define NOVA_LIRE64(a) mminq(a)
#define NOVA_ECRIRE32(a, v) mmoutd(a, v)
#define NOVA_ECRIRE64(a, v) mmoutq(a, v)
#endif

#define NOVA_PMR_UNITES 16
#define NOVA_PMR_ACTIVES 0x80000001u
#define NOVA_QUATRE_GIO 0x100000000ull

struct nova_garde_unite {
    uint64_t base, cap, ecap;
    uint32_t ver, reserve0;
    uint32_t fw_plm_base, fw_plm_limite;
    uint32_t gsts_avant, gsts_apres;
    uint32_t pmen_avant, masque_bas;
    uint64_t masque_haut;
    uint64_t fw_phm_base, fw_phm_limite;
    uint32_t plm_base, plm_limite;
    uint64_t phm_base, phm_limite;
    uint32_t pmen_apres, reserve1;
    uint64_t reserve2[3];
};

struct nova_garde_rapport {
    char magie[8];
    uint32_t octets, unites, pertes, essais, etat, rmrr_couvertes;
    uint64_t ram_basse, ram_haute, reserve[2];
    struct nova_garde_unite u[NOVA_PMR_UNITES];
};
_Static_assert(sizeof(struct nova_garde_unite) == 136, "remise garde");
_Static_assert(sizeof(struct nova_garde_rapport) == 64 + 16 * 136, "remise garde");

/* Attribué par le protocole Limine quand le noyau demande la garde. */
struct nova_garde_rapport *nova_garde;

static uint16_t nova_u16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static uint64_t nova_u64(const uint8_t *p) {
    uint64_t v = 0;
    for (int i = 7; i >= 0; i--) v = v << 8 | p[i];
    return v;
}

static bool nova_pmr_attendre(uint64_t base, bool active) {
    for (uint32_t i = 0; i < 4000000; i++) {
        if ((NOVA_LIRE32(base + 0x64) & 1) == active) return true;
        asm volatile ("" ::: "memory");
    }
    return false;
}

/* Bornes de la mémoire vive, [0, basse[ et [4 Gio, haute[. */
static bool nova_garde_bornes(const uint8_t *carte, size_t taille, size_t pas,
                              uint64_t *basse, uint64_t *haute) {
    *basse = 0;
    *haute = 0;
    if (pas < 40 || taille % pas != 0) return false;
    for (size_t o = 0; o < taille; o += pas) {
        uint32_t type = (uint32_t)nova_u64(carte + o);
        uint64_t debut = nova_u64(carte + o + 8), pages = nova_u64(carte + o + 24);
        /* 0 réservé, 11 et 12 registres : pas de la mémoire vive libre. */
        if (type == 0 || type == 11 || type == 12 || pages == 0) continue;
        if (pages > (1ull << 40) || debut > (1ull << 52)) return false;
        uint64_t fin = debut + pages * 4096;
        if (debut < NOVA_QUATRE_GIO) {
            uint64_t f = fin < NOVA_QUATRE_GIO ? fin : NOVA_QUATRE_GIO;
            if (f > *basse) *basse = f;
        }
        if (fin > NOVA_QUATRE_GIO && fin > *haute) *haute = fin;
    }
    return *basse != 0;
}

static bool nova_pmr_couvre(const struct nova_garde_unite *u, uint64_t basse, uint64_t haute) {
    uint64_t b = u->base;
    if (NOVA_LIRE32(b + 0x68) != 0
     || (uint64_t)(NOVA_LIRE32(b + 0x6c) | u->masque_bas) + 1 < basse) return false;
    return haute == 0 || (NOVA_LIRE64(b + 0x70) <= NOVA_QUATRE_GIO
                       && (NOVA_LIRE64(b + 0x78) | u->masque_haut) + 1 >= haute);
}

static const char *nova_pmr_armer(struct nova_garde_unite *u, uint64_t basse, uint64_t haute) {
    uint64_t b = u->base;
    /* Déjà armées par nous (nouvel essai) : ne jamais les relâcher. */
    if (NOVA_LIRE32(b + 0x64) & NOVA_PMR_ACTIVES) {
        if (u->masque_bas == 0) return "PMR deja active par le firmware";
        return (NOVA_LIRE32(b + 0x64) & NOVA_PMR_ACTIVES) == NOVA_PMR_ACTIVES
            && nova_pmr_couvre(u, basse, haute) ? NULL : "PMR active mais incomplete";
    }
    NOVA_ECRIRE32(b + 0x6c, 0xffffffffu);
    uint32_t m = ~NOVA_LIRE32(b + 0x6c);
    NOVA_ECRIRE64(b + 0x78, ~0ull);
    uint64_t large = NOVA_LIRE64(b + 0x78);
    if (m < 0xfff || m > 0xfffffff || (m & (m + 1)) != 0) return "alignement PMR basse";
    u->masque_bas = m;
    u->masque_haut = m;
    NOVA_ECRIRE32(b + 0x68, 0);
    NOVA_ECRIRE32(b + 0x6c, (uint32_t)(basse - 1) & ~m);
    if (NOVA_LIRE32(b + 0x68) != 0
     || NOVA_LIRE32(b + 0x6c) != ((uint32_t)(basse - 1) & ~m)) return "relecture PMR basse";
    if (u->cap & (1 << 6)) {
        if (large == 0) return "alignement PMR haute";
        uint64_t mh = (large & -large) - 1;
        if (mh < 0xfff || mh > 0xfffffff) return "alignement PMR haute";
        u->masque_haut = mh;
        /* Sans mémoire au-delà de 4 Gio, région volontairement vide. */
        uint64_t hb = haute ? NOVA_QUATRE_GIO : large;
        uint64_t hl = haute ? (haute - 1) & ~mh : 0;
        NOVA_ECRIRE64(b + 0x70, hb);
        NOVA_ECRIRE64(b + 0x78, hl);
        if (NOVA_LIRE64(b + 0x70) != hb || NOVA_LIRE64(b + 0x78) != hl)
            return "relecture PMR haute";
    } else if (haute) {
        return "PMR haute absente";
    }
    NOVA_ECRIRE32(b + 0x64, 0x80000000u);
    if (!nova_pmr_attendre(b, true)) return "PMR non acquittee";
    if (!nova_pmr_couvre(u, basse, haute)) return "PMR incomplete";
    u->plm_base = NOVA_LIRE32(b + 0x68);
    u->plm_limite = NOVA_LIRE32(b + 0x6c);
    u->phm_base = NOVA_LIRE64(b + 0x70);
    u->phm_limite = NOVA_LIRE64(b + 0x78);
    return NULL;
}

/* Avant ExitBootServices. Rend un motif de refus, ou NULL si tout est armé. */
static const char *nova_garde_armer(struct nova_garde_rapport *r, const uint8_t *dmar,
                                    const uint8_t *carte, size_t taille, size_t pas) {
    if (!nova_garde_bornes(carte, taille, pas, &r->ram_basse, &r->ram_haute))
        return "carte memoire EFI";
    if (dmar == NULL) return "table DMAR absente";
    uint32_t n = (uint32_t)nova_u64(dmar + 4);
    uint8_t somme = 0;
    if (n < 48 || n > 131072) return "table DMAR";
    for (uint32_t i = 0; i < n; i++) somme += dmar[i];
    if (somme) return "somme DMAR";
    bool premier = r->essais++ == 0;
    uint32_t vus = 0, defauts = 0;
    r->rmrr_couvertes = 0;
    for (uint32_t o = 48; o < n;) {
        if (n - o < 4) return "table DMAR";
        uint16_t genre = nova_u16(dmar + o), l = nova_u16(dmar + o + 2);
        if (l < 4 || l > n - o) return "table DMAR";
        const uint8_t *e = dmar + o;
        o += l;
        if (genre == 1 && l >= 24 && nova_u64(e + 8) < r->ram_basse) r->rmrr_couvertes++;
        if (genre != 0) continue;
        if (l < 16 || vus == NOVA_PMR_UNITES) return "unite VT-d";
        struct nova_garde_unite *u = &r->u[vus++];
        uint64_t b = nova_u64(e + 8);
        if (b == 0 || (b & 4095) || nova_u16(e + 6) != 0) return "unite VT-d";
        defauts += e[4] & 1;
        if (premier) {
            u->base = b;
            u->ver = NOVA_LIRE32(b);
            u->cap = NOVA_LIRE64(b + 8);
            u->ecap = NOVA_LIRE64(b + 16);
            u->gsts_avant = NOVA_LIRE32(b + 0x1c);
            u->pmen_avant = NOVA_LIRE32(b + 0x64);
            u->fw_plm_base = NOVA_LIRE32(b + 0x68);
            u->fw_plm_limite = NOVA_LIRE32(b + 0x6c);
            u->fw_phm_base = NOVA_LIRE64(b + 0x70);
            u->fw_phm_limite = NOVA_LIRE64(b + 0x78);
        } else if (u->base != b) {
            return "table DMAR modifiee";
        }
        if (u->cap == ~0ull || !(u->cap & (1 << 5))) return "unite sans PMR";
    }
    if (defauts != 1) return "couverture PCI";
    r->unites = vus;
    for (uint32_t i = 0; i < vus; i++) {
        const char *refus = nova_pmr_armer(&r->u[i], r->ram_basse, r->ram_haute);
        if (refus) return refus;
    }
    r->etat = 1;
    return NULL;
}

/*
 * Juste après ExitBootServices. Une PMR retirée par le firmware est réarmée,
 * mais la perte est comptée et le noyau refusera de démarrer.
 */
static void nova_garde_sortie(struct nova_garde_rapport *r) {
    for (uint32_t i = 0; i < r->unites; i++) {
        struct nova_garde_unite *u = &r->u[i];
        u->gsts_apres = NOVA_LIRE32(u->base + 0x1c);
        u->pmen_apres = NOVA_LIRE32(u->base + 0x64);
        if ((u->pmen_apres & NOVA_PMR_ACTIVES) != NOVA_PMR_ACTIVES
         || !nova_pmr_couvre(u, r->ram_basse, r->ram_haute)) {
            r->pertes++;
            nova_pmr_armer(u, r->ram_basse, r->ram_haute);
        }
    }
    r->etat = 2;
}
