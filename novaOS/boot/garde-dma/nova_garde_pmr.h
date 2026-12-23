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
 * L'unité de l'affichage s'arrête sous la mémoire réservée à l'écran (RMRR).
 * Deux modes d'essai, choisis sur la ligne d'amorçage, l'épargnent ou arment
 * après la sortie du firmware. Le noyau les refuse hors du profil de relevé.
 *
 * Inclus dans common/lib/misc.c. Aucun service UEFI, aucune allocation.
 */
#ifndef NOVA_LIRE32
#define NOVA_LIRE32(a) mmind(a)
#define NOVA_LIRE64(a) mminq(a)
#define NOVA_ECRIRE32(a, v) mmoutd(a, v)
#define NOVA_ECRIRE64(a, v) mmoutq(a, v)
#endif

#ifndef NOVA_CLASSE
/* Classe PCI d'une fonction du bus zéro. */
#define NOVA_CLASSE(devfn) (nova_pci32(devfn, 8) >> 24)
/* Repère visible à l'écran entre deux étapes. */
#define NOVA_ETAPE(n, faite) nova_etape(n, faite)
/* Repère sans pause : aucune attente tant que la protection n'est pas posée. */
#define NOVA_POINT(n) nova_carre(n, true)
#define NOVA_PCI32(bdf, o) nova_pci32(bdf, o)
#define NOVA_COMMANDE(bdf, v) nova_commande(bdf, v)
#define NOVA_TSC() rdtsc()
#define NOVA_PROJETEE(va) nova_projetee(va)
/*
 * Droits de la page dans les tables du firmware : 0 absente, 1 lecture,
 * 3 lecture et écriture. Lire une page absente planterait la machine.
 */
static uint32_t nova_projetee(uint64_t va) {
    uint64_t t, cr4, droits = 3;
    asm volatile ("mov %%cr3, %0" : "=r" (t));
    asm volatile ("mov %%cr4, %0" : "=r" (cr4));
    for (int d = cr4 & (1 << 12) ? 48 : 39; d >= 12; d -= 9) {
        uint64_t e = mminq((t & 0xffffffffff000ull) + ((va >> d) & 511) * 8);
        droits &= e;
        if (!(droits & 1)) return 0;
        if (d == 12 || (d <= 30 && e & 128)) return (uint32_t)droits;
        t = e;
    }
    return 0;
}
#endif

/* Protection complète, armée avant la sortie du firmware. */
#define NOVA_COMPLETE 0
/* Essai : l'unité propre à l'affichage n'a pas de PMR. */
#define NOVA_ECRAN_EXEMPTE 1
/* Essai : en plus, armement juste après la sortie du firmware. */
#define NOVA_APRES_SORTIE 2
/*
 * Le firmware du Dynabook ne sort jamais si ses cartes sont bloquées avant
 * ExitBootServices. Il sort donc sous sa propre traduction ; juste après,
 * les ponts puis les cartes perdent le bus mastering et les PMR sont armées.
 */
#define NOVA_CARTES_COUPEES 3
/*
 * Système ordinaire (requête de révision 1) : même ordre, sans repère, sans
 * pause et sans arrêt. Une étape impossible est laissée au noyau, qui coupe
 * les cartes et pose sa propre protection de toute façon.
 */
#define NOVA_ORDINAIRE 4
#define NOVA_COUPE(m) ((m) == NOVA_CARTES_COUPEES || (m) == NOVA_ORDINAIRE)
#define NOVA_PMR_UNITES 16
#define NOVA_MAITRES 128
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
    uint32_t pmen_apres, drapeaux; /* 1 affichage, 2 sans PMR, 4 toutes les autres fonctions */
    uint64_t plafond;              /* début de la mémoire de l'écran, ou 0 */
    uint64_t reserve2[2];
};

struct nova_garde_rapport {
    char magie[8];
    uint32_t octets, unites, pertes, essais, etat, rmrr_couvertes;
    uint64_t ram_basse, ram_haute, mode;
    uint16_t coupees, restees, ponts, fonctions;
    /* Horloge : appel et retour d'ExitBootServices, cartes coupées, PMR armées. */
    uint64_t tsc[4];
    struct nova_garde_unite u[NOVA_PMR_UNITES];
};
_Static_assert(sizeof(struct nova_garde_unite) == 136, "remise garde");
_Static_assert(sizeof(struct nova_garde_rapport) == 96 + 16 * 136, "remise garde");

static uint16_t nova_l16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static uint64_t nova_l64(const uint8_t *p) {
    uint64_t v = 0;
    for (int i = 7; i >= 0; i--) v = v << 8 | p[i];
    return v;
}

#ifndef NOVA_RELEVE
/* Attribué par le protocole Limine quand le noyau demande la garde. */
struct nova_garde_rapport *nova_garde;
/* Vrai pour les seuls modes d'essai : un arrêt y redémarre la machine. */
bool nova_garde_essai;

/* Fonctions à couper, recensées avant la sortie : actives d'abord, ponts en tête. */
static uint16_t nova_maitres[NOVA_MAITRES];
static uint32_t nova_n_maitres, nova_n_ponts;

/*
 * Lecture seule. Faux si la liste déborde : rien ne doit être oublié.
 * `tous` : tous les bus, même sans pont qui y mène (autre bus racine), et
 * toutes les classes sauf les ponts hôte et ISA, dont le bit est câblé.
 */
static bool nova_recenser(bool tous) {
    uint8_t bus[256] = {1};
    for (uint32_t b = 0; tous && b < 256; b++) bus[b] = 1;
    nova_n_maitres = nova_n_ponts = 0;
    for (int passe = 0; passe < 4; passe++) {
        for (uint32_t b = 0; b < 256; b++) {
            for (uint32_t d = 0; bus[b] && d < 32; d++) {
                for (uint32_t f = 0; f < 8; f++) {
                    uint32_t x = b << 8 | d << 3 | f;
                    if ((NOVA_PCI32(x, 0) & 0xffff) == 0xffff) {
                        if (f == 0) break;
                        continue;
                    }
                    uint32_t entete = NOVA_PCI32(x, 0xc) >> 16 & 0xff, classe = NOVA_PCI32(x, 8) >> 24;
                    bool pont = (entete & 0x7f) == 1, active = NOVA_PCI32(x, 4) & 4;
                    uint32_t suite = NOVA_PCI32(x, 0x18) >> 8 & 0xff;
                    if (pont && suite > b) bus[suite] = 1;
                    uint32_t sous = NOVA_PCI32(x, 8) >> 16;
                    bool fixe = tous ? sous == 0x0600 || sous == 0x0601 : classe == 6;
                    /* L'écran intégré garde son accès ; pont hôte et ISA n'ont pas de moteur. */
                    if (passe == !active * 2 + !pont && (pont || (!fixe && !(classe == 3 && b == 0)))) {
                        if (nova_n_maitres == NOVA_MAITRES) return false;
                        nova_maitres[nova_n_maitres++] = (uint16_t)x;
                        nova_n_ponts += pont;
                    }
                    if (f == 0 && !(entete & 0x80)) break;
                }
            }
        }
    }
    return true;
}

/* Un pont coupé arrête même une carte externe qui ignorerait son propre bit. */
static void nova_couper(struct nova_garde_rapport *r) {
    r->fonctions = (uint16_t)nova_n_maitres;
    r->ponts = (uint16_t)nova_n_ponts;
    for (uint32_t i = 0; i < nova_n_maitres; i++) {
        uint32_t c = NOVA_PCI32(nova_maitres[i], 4) & 0xffff;
        /* Absente depuis le recensement : plus rien à couper. */
        if (c == 0xffff || !(c & 4)) continue;
        NOVA_COMMANDE(nova_maitres[i], c & ~4u);
        r->coupees++;
    }
}

/* Relecture, hors de la fenêtre : la protection est déjà posée. */
static void nova_verifier_coupure(struct nova_garde_rapport *r) {
    for (uint32_t i = 0; i < nova_n_maitres; i++) {
        uint32_t c = NOVA_PCI32(nova_maitres[i], 4) & 0xffff;
        if (c != 0xffff && c & 4) r->restees++;
    }
    r->coupees -= r->restees < r->coupees ? r->restees : r->coupees;
}

/* Fonction directe du bus zéro désignée par une portée, ou -1. */
static int nova_portee(const uint8_t *s) {
    return s[0] == 1 && s[1] == 8 && s[5] == 0 && s[6] < 32 && s[7] < 8 ? s[6] << 3 | s[7] : -1;
}

/* Les portées d'un enregistrement [e, e + l[ désignent-elles l'affichage ? */
static int nova_affichage(const uint8_t *e, uint32_t o, uint32_t l) {
    while (o + 8 <= l && e[o + 1] >= 6 && e[o + 1] <= l - o) {
        int f = nova_portee(e + o);
        if (f >= 0 && NOVA_CLASSE(f) == 3) return f;
        o += e[o + 1];
    }
    return -1;
}

/*
 * Fin de la mémoire basse que cette unité doit interdire. Une limite couvre
 * jusqu'au bout de son bloc : on s'arrête au bloc qui précède l'écran.
 */
static uint64_t nova_basse(const struct nova_garde_unite *u, uint64_t basse) {
    uint64_t p = u->plafond & ~(uint64_t)u->masque_bas;
    return u->plafond && p < basse ? p : basse;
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
        uint32_t type = (uint32_t)nova_l64(carte + o);
        uint64_t debut = nova_l64(carte + o + 8), pages = nova_l64(carte + o + 24);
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
    basse = nova_basse(u, basse);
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
    if (nova_basse(u, basse) == 0) return "ecran trop bas";
    uint32_t limite = (uint32_t)(nova_basse(u, basse) - 1) & ~m;
    NOVA_ECRIRE32(b + 0x68, 0);
    NOVA_ECRIRE32(b + 0x6c, limite);
    if (NOVA_LIRE32(b + 0x68) != 0 || NOVA_LIRE32(b + 0x6c) != limite) return "relecture PMR basse";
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

/* Mémoire de l'écran : plafond de l'unité qui porte l'affichage. */
static const char *nova_ecran(struct nova_garde_rapport *r, const uint8_t *dmar, uint32_t n) {
    struct nova_garde_unite *propre = NULL, *defaut = NULL;
    for (uint32_t i = 0; i < r->unites; i++) {
        if (r->u[i].drapeaux & 1) propre = &r->u[i];
        if (r->u[i].drapeaux & 4) defaut = &r->u[i];
    }
    struct nova_garde_unite *u = propre ? propre : defaut;
    for (uint32_t o = 48; o < n; o += nova_l16(dmar + o + 2)) {
        const uint8_t *e = dmar + o;
        uint16_t l = nova_l16(e + 2);
        if (nova_l16(e) != 1 || l < 32 || nova_affichage(e, 24, l) < 0) continue;
        uint64_t debut = nova_l64(e + 8);
        if (debut < NOVA_QUATRE_GIO && (u->plafond == 0 || debut < u->plafond)) u->plafond = debut;
    }
    /* Abaisser la limite d'une unité partagée ouvrirait la mémoire à d'autres. */
    if (u->drapeaux & 4 && u->plafond) {
        if (u->plafond < r->ram_basse) return "ecran sous la memoire, unite partagee";
        u->plafond = 0;
    }
    if (r->mode == NOVA_COMPLETE) return NULL;
    if (r->mode == NOVA_CARTES_COUPEES) return nova_recenser(false) ? NULL : "trop de cartes PCI";
    if (r->mode == NOVA_ORDINAIRE) return NULL; /* recensement déjà fait */
    if (r->mode > NOVA_ORDINAIRE) return "mode inconnu";
    if (propre == NULL || propre->drapeaux & 4) return "ecran sans unite propre";
    propre->drapeaux |= 2;
    return NOVA_LIRE32(propre->base + 0x64) & NOVA_PMR_ACTIVES ? "PMR deja active par le firmware" : NULL;
}

/* L'affichage en dernier : si l'image se perd, le repère 3 manque. */
static const char *nova_tout_armer(struct nova_garde_rapport *r, bool premier) {
    const char *premier_refus = NULL;
    for (uint32_t ecran = 0; ecran < 2; ecran++) {
        bool faite = false;
        for (uint32_t i = 0; i < r->unites; i++) {
            struct nova_garde_unite *u = &r->u[i];
            if ((u->drapeaux & 1) != ecran || u->drapeaux & 2) continue;
            const char *refus = nova_pmr_armer(u, r->ram_basse, r->ram_haute);
            /* Système ordinaire : une unité refusée ne prive pas les autres. */
            if (refus && r->mode != NOVA_ORDINAIRE) return refus;
            if (refus && !premier_refus) premier_refus = refus;
            faite = true;
        }
        if (premier && !NOVA_COUPE(r->mode)) NOVA_ETAPE(2 + ecran, faite);
    }
    return premier_refus;
}

/* Une unité n'a pas de PMR : les autres sont armées, jamais dit complet. */
static bool nova_sans_pmr;

/* Avant ExitBootServices. Rend un motif de refus, ou NULL si tout est armé. */
static const char *nova_garde_armer(struct nova_garde_rapport *r, const uint8_t *dmar,
                                    const uint8_t *carte, size_t taille, size_t pas) {
    if (!nova_garde_bornes(carte, taille, pas, &r->ram_basse, &r->ram_haute))
        return "carte memoire EFI";
    if (dmar == NULL) return "table DMAR absente";
    uint32_t n = (uint32_t)nova_l64(dmar + 4);
    uint8_t somme = 0;
    if (n < 48 || n > 131072) return "table DMAR";
    for (uint32_t i = 0; i < n; i++) somme += dmar[i];
    if (somme) return "somme DMAR";
    bool premier = r->essais++ == 0;
    uint32_t vus = 0, defauts = 0;
    r->rmrr_couvertes = 0;
    for (uint32_t o = 48; o < n;) {
        if (n - o < 4) return "table DMAR";
        uint16_t genre = nova_l16(dmar + o), l = nova_l16(dmar + o + 2);
        if (l < 4 || l > n - o) return "table DMAR";
        const uint8_t *e = dmar + o;
        o += l;
        if (genre == 1 && l >= 24 && nova_l64(e + 8) < r->ram_basse) r->rmrr_couvertes++;
        if (genre != 0) continue;
        if (l < 16 || vus == NOVA_PMR_UNITES) return "unite VT-d";
        struct nova_garde_unite *u = &r->u[vus++];
        uint64_t b = nova_l64(e + 8);
        if (b == 0 || (b & 4095) || nova_l16(e + 6) != 0) return "unite VT-d";
        if (NOVA_PROJETEE(b) != 3) return "unite VT-d non projetee";
        defauts += e[4] & 1;
        u->drapeaux = (e[4] & 1) << 2 | (nova_affichage(e, 16, l) >= 0);
        u->plafond = 0;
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
        if (u->cap == ~0ull || !(u->cap & (1 << 5))) {
            if (r->mode != NOVA_ORDINAIRE) return "unite sans PMR";
            u->drapeaux |= 2;
            nova_sans_pmr = true;
        }
    }
    if (defauts != 1) return "couverture PCI";
    r->unites = vus;
    const char *refus = nova_ecran(r, dmar, n);
    if (refus) return refus;
    r->etat = 1;
    return r->mode >= NOVA_APRES_SORTIE ? NULL : nova_tout_armer(r, premier);
}

/*
 * Système ordinaire, avant chaque essai d'ExitBootServices. Lectures seules.
 * Le recensement passe d'abord : les cartes seront coupées même sans VT-d.
 * Une liste incomplète est coupée quand même, mais jamais dite complète.
 */
static bool nova_recensee;
static void nova_garde_preparer(struct nova_garde_rapport *r, const uint8_t *dmar,
                                const uint8_t *carte, size_t taille, size_t pas) {
    r->etat = 0;
    nova_sans_pmr = false;
    nova_recensee = nova_recenser(true);
    if (nova_garde_armer(r, dmar, carte, taille, pas) != NULL) r->etat = 0;
}

/* Système ordinaire, juste après la sortie : cartes coupées, puis PMR. */
static void nova_garde_reduire(struct nova_garde_rapport *r) {
    r->tsc[1] = NOVA_TSC();
    nova_couper(r);
    r->tsc[2] = NOVA_TSC();
    bool armees = r->etat == 1 && nova_tout_armer(r, false) == NULL;
    r->tsc[3] = NOVA_TSC();
    nova_verifier_coupure(r);
    for (uint32_t i = 0; r->etat == 1 && i < r->unites; i++) {
        struct nova_garde_unite *u = &r->u[i];
        u->gsts_apres = NOVA_LIRE32(u->base + 0x1c);
        u->pmen_apres = NOVA_LIRE32(u->base + 0x64);
    }
    /* 2 : tout est coupé et armé. 3 : protection partielle, le noyau la pose. */
    r->etat = armees && nova_recensee && !nova_sans_pmr && r->restees == 0 ? 2 : 3;
}

/*
 * Juste après ExitBootServices. Une PMR retirée par le firmware est réarmée,
 * mais la perte est comptée et le noyau refusera de démarrer.
 */
static void nova_garde_sortie(struct nova_garde_rapport *r) {
    r->tsc[1] = NOVA_TSC();
    if (r->mode == NOVA_CARTES_COUPEES) {
        nova_couper(r);
        r->tsc[2] = NOVA_TSC();
    }
    if (r->mode >= NOVA_APRES_SORTIE && nova_tout_armer(r, true) != NULL) r->pertes++;
    if (r->mode == NOVA_CARTES_COUPEES) {
        r->tsc[3] = NOVA_TSC();
        /* Relire et dessiner plus tôt prolongeraient la fenêtre. */
        nova_verifier_coupure(r);
        for (uint32_t n = 3; n < 7; n++) NOVA_POINT(n);
    }
    for (uint32_t i = 0; i < r->unites; i++) {
        struct nova_garde_unite *u = &r->u[i];
        u->gsts_apres = NOVA_LIRE32(u->base + 0x1c);
        u->pmen_apres = NOVA_LIRE32(u->base + 0x64);
        if (u->drapeaux & 2) continue;
        if ((u->pmen_apres & NOVA_PMR_ACTIVES) != NOVA_PMR_ACTIVES
         || !nova_pmr_couvre(u, r->ram_basse, r->ram_haute)) {
            r->pertes++;
            nova_pmr_armer(u, r->ram_basse, r->ram_haute);
        }
    }
    r->etat = 2;
}
#endif
