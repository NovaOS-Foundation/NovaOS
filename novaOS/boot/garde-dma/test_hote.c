// SPDX-License-Identifier: BSD-2-Clause
/* Unités VT-d simulées : verrou des bornes, acquittement tardif, pannes. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static struct sim { uint8_t r[4096]; int delai; bool muette, rebelle; } U[17];
#define BASE 0xfed90000ull
#define NU(a) (&U[((a) - BASE) >> 12])
static uint32_t l32(uint64_t a) {
    struct sim *u = NU(a); uint32_t v; memcpy(&v, u->r + (a & 4095), 4);
    if ((a & 4095) == 0x64) {
        if (u->delai && !--u->delai && !u->muette) v = v >> 31 ? v | 1 : v & ~1u;
        memcpy(u->r + 0x64, &v, 4);
    }
    return v;
}
static uint64_t l64(uint64_t a) { uint64_t v; memcpy(&v, NU(a)->r + (a & 4095), 8); return v; }
static bool verrou(struct sim *u) { uint32_t v; memcpy(&v, u->r + 0x64, 4); return v & 0x80000001u; }
static void e32(uint64_t a, uint32_t v) {
    struct sim *u = NU(a); uint32_t o = a & 4095;
    if (o == 0x64) { assert(v == 0x80000000u); u->delai = 3; }
    else { assert(o == 0x68 || o == 0x6c); assert(!verrou(u)); v &= 0xfff00000; if (u->rebelle) v |= 0x40000000; }
    memcpy(u->r + o, &v, 4);
}
static void e64(uint64_t a, uint64_t v) {
    struct sim *u = NU(a); assert((a & 4095) == 0x70 || (a & 4095) == 0x78); assert(!verrou(u));
    uint64_t cap; memcpy(&cap, u->r + 8, 8);
    v &= cap & 64 ? 0x7ffff00000ull : 0; memcpy(u->r + (a & 4095), &v, 8);
}
#define NOVA_LIRE32 l32
#define NOVA_LIRE64 l64
#define NOVA_ECRIRE32 e32
#define NOVA_ECRIRE64 e64
static unsigned etapes; static uint32_t classe = 3;
#define NOVA_CLASSE(f) ((f) == 0x10 ? classe : 1)
#define NOVA_ETAPE(n, faite) (etapes = etapes * 100 + (n) * 10 + (faite))
#define NOVA_POINT(n) (etapes = etapes * 100 + (n) * 10 + 9)
/* Bus simulé : 3 bus, 32 fonctions possibles par bus en fonction 0. */
static uint32_t pci[3][32][8]; static uint32_t collee = ~0u; static unsigned ordre[256], n_ordre;
static uint32_t beaucoup = 1; /* fonctions visibles par emplacement, mêmes registres */
static uint32_t pl(uint32_t x, uint32_t o) { return x >> 8 < 3 && (x & 7) < beaucoup ? pci[x >> 8][x >> 3 & 31][o / 4] | (o == 0xc && beaucoup > 1 ? 1u << 23 : 0) : ~0u; }
static void pc(uint32_t x, uint32_t v) { ordre[n_ordre++] = x; if (x != collee) { uint32_t *c = &pci[x >> 8][x >> 3 & 31][1]; *c = (*c & 0xffff0000) | v; } }
#define NOVA_PCI32(x, o) pl(x, o)
#define NOVA_COMMANDE(x, v) pc(x, v)
static uint64_t horloge; static unsigned coupes_a[8], n_tsc;
static uint64_t cachee;
#define NOVA_PROJETEE(a) ((a) == cachee ? 0u : 3u)
#define NOVA_TSC() (coupes_a[n_tsc++ & 7] = n_ordre, ++horloge)
#include "nova_garde_pmr.h"
static void fonction(int b, int d, uint32_t classe, int secondaire, uint32_t cmd) {
    uint32_t *c = pci[b][d]; c[0] = 0x12348086; c[1] = 0x100000 | cmd; c[2] = classe << 24; c[3] = secondaire ? 1 << 16 : 0; c[6] = secondaire << 8;
}
static void bus(void) {
    memset(pci, 0xff, sizeof pci); collee = ~0u; n_ordre = 0;
    fonction(0, 0, 6, 0, 6); fonction(0, 2, 3, 0, 7); fonction(0, 20, 12, 0, 6); fonction(0, 29, 6, 1, 7);
    fonction(1, 0, 6, 2, 7); fonction(2, 0, 1, 0, 6); fonction(2, 1, 3, 0, 7);
}

static uint8_t T[1024], C[480]; static uint32_t nt; static size_t nc;
static void p(uint8_t *d, uint64_t v, int n) { while (n--) { *d++ = v; v >>= 8; } }
static void sceller(void) { p(T + 4, nt, 4); T[9] = 0; uint8_t s = 0; for (uint32_t i = 0; i < nt; i++) s += T[i]; T[9] = -s; }
static void drhd(uint64_t b, int tout) { p(T + nt, 0, 16); p(T + nt + 2, 16, 2); T[nt + 4] = tout; p(T + nt + 8, b, 8); nt += 16; }
/* Portée directe 00:02.0 ajoutée au premier enregistrement (unité propre à l'écran). */
static void propre(void) {
    memmove(T + 72, T + 64, nt - 64); p(T + 64, 0x0801, 2); p(T + 66, 0, 4); T[70] = 2; T[71] = 0; p(T + 50, 24, 2); nt += 8; sceller();
}
static void rmrr(uint64_t d, uint64_t f, int dev) {
    p(T + nt, 1, 2); p(T + nt + 2, 32, 2); p(T + nt + 4, 0, 4); p(T + nt + 8, d, 8); p(T + nt + 16, f - 1, 8);
    p(T + nt + 24, 0x0801, 2); p(T + nt + 26, 0, 4); T[nt + 30] = dev; T[nt + 31] = 0; nt += 32; sceller();
}
static void mem(uint32_t t, uint64_t d, uint64_t f) { p(C + nc, 0, 48); p(C + nc, t, 4); p(C + nc + 8, d, 8); p(C + nc + 24, (f - d) / 4096, 8); nc += 48; }
static struct nova_garde_rapport R;
static void neuf(int n) {
    memset(U, 0, sizeof U); memset(&R, 0, sizeof R); memset(T, 0, sizeof T); memcpy(T, "DMAR", 4); nt = 48; nc = 0;
    for (int i = 0; i < n; i++) {
        p(U[i].r, 0x10, 4); p(U[i].r + 8, 0xd2008c40660462, 8); p(U[i].r + 16, 0xf050da, 8);
        /* Valeurs relevées sur l'unité de l'I219 et du SSD : plages vides. */
        p(U[i].r + 0x68, 0xfff00000, 4); p(U[i].r + 0x6c, 0x5a700000, 4);
        p(U[i].r + 0x70, 0x7ffff00000, 8); p(U[i].r + 0x78, 0x49f700000, 8);
        drhd(BASE + i * 4096, i == n - 1);
    }
    sceller(); mem(7, 0, 0xa0000); mem(7, 0x100000, 0x5a5ff000); mem(10, 0x5a5ff000, 0x5a723000);
    mem(11, 0xe0000000, 0xf0000000); mem(0, 0x5b000000, 0x60000000); mem(7, 0x100000000, 0x49f800000);
}
static const char *armer(void) { return nova_garde_armer(&R, T, C, nc, 48); }
#define REFUS(prep, n, motif) do { neuf(n); prep; const char *m = armer(); if (!m || strcmp(m, motif)) { printf("ligne %d : %s\n", __LINE__, m ? m : "accepte"); return 1; } } while (0)

int main(void) {
    neuf(4); assert(!armer()); assert(R.unites == 4 && R.etat == 1 && R.ram_basse == 0x5a723000);
    for (int i = 0; i < 4; i++) {
        assert(l32(BASE + i * 4096 + 0x64) == 0x80000001u);
        assert(R.u[i].plm_base == 0 && R.u[i].plm_limite == 0x5a700000 && R.u[i].masque_bas == 0xfffff);
        assert(R.u[i].phm_base == 0x100000000 && R.u[i].phm_limite == 0x49f700000 && R.u[i].masque_haut == 0xfffff);
        assert(R.u[i].fw_plm_base == 0xfff00000 && R.u[i].fw_phm_base == 0x7ffff00000);
    }
    /* Nouvel essai d'ExitBootServices : aucune écriture (verrou simulé). */
    assert(!armer() && R.essais == 2 && R.u[0].pmen_avant == 0 && R.u[0].fw_plm_base == 0xfff00000);
    nova_garde_sortie(&R); assert(R.pertes == 0 && R.etat == 2);
    /* Le firmware retire une PMR pendant la sortie : réarmée et comptée. */
    p(U[2].r + 0x64, 0, 4); nova_garde_sortie(&R);
    assert(R.pertes == 1 && l32(BASE + 0x2064) == 0x80000001u);
    /* La mémoire a grandi entre deux essais. */
    neuf(2); assert(!armer()); mem(7, 0x5a800000, 0x5a900000); assert(!strcmp(armer(), "PMR active mais incomplete"));
    /* Sans mémoire haute : région haute vide, PHMR facultative. */
    neuf(2); nc -= 48; assert(!armer() && R.u[0].phm_base > R.u[0].phm_limite);
    neuf(2); nc -= 48; p(U[1].r + 8, 0xd2008c40660422, 8); assert(!armer());
    neuf(16); assert(!armer() && R.unites == 16);
    REFUS(p(U[1].r + 8, 0xd2008c40660422, 8), 2, "PMR haute absente");
    REFUS(p(U[1].r + 8, 0xd2008c40660442, 8), 2, "unite sans PMR");
    REFUS(p(U[0].r + 8, ~0ull, 8), 2, "unite sans PMR");
    REFUS(U[1].muette = true, 2, "PMR non acquittee");
    REFUS(U[1].rebelle = true, 2, "relecture PMR basse");
    REFUS(p(U[0].r + 0x64, 0x80000001, 4), 2, "PMR deja active par le firmware");
    REFUS(, 17, "unite VT-d");
    REFUS(T[52] = 1; sceller(), 2, "couverture PCI");
    REFUS(T[52 + 16] = 0; sceller(), 2, "couverture PCI");
    REFUS(T[54] = 1; sceller(), 2, "unite VT-d");
    REFUS(T[50] = 0; sceller(), 2, "table DMAR");
    REFUS(T[50] = 200; sceller(), 2, "table DMAR");
    REFUS(T[60]++, 2, "somme DMAR");
    REFUS(nc--, 2, "carte memoire EFI");
    REFUS(nc = 0, 2, "carte memoire EFI");
    neuf(1); assert(!strcmp(nova_garde_armer(&R, NULL, C, nc, 48), "table DMAR absente"));
    /* Dynabook : écran au-dessus de la mémoire, rien ne change, écran armé en dernier. */
    neuf(4); propre(); rmrr(0x64000000, 0x68800000, 2); etapes = 0; assert(!armer() && etapes == 2131);
    assert(R.u[0].plm_limite == 0x5a700000 && R.u[0].drapeaux == 1 && R.u[0].plafond == 0x64000000 && R.u[3].drapeaux == 4);
    /* Mémoire au-dessus de l'écran : seule son unité s'arrête dessous. */
    neuf(4); propre(); rmrr(0x50000000, 0x54800000, 2); assert(!armer());
    assert(R.u[0].plm_limite == 0x4ff00000 && R.u[1].plm_limite == 0x5a700000 && R.u[3].plm_limite == 0x5a700000);
    nova_garde_sortie(&R); assert(R.pertes == 0);
    /* Bloc de protection à cheval sur l'écran : arrondi vers le bas. */
    neuf(4); propre(); rmrr(0x50080000, 0x54800000, 2); assert(!armer() && R.u[0].plm_limite == 0x4ff00000);
    REFUS(propre(); rmrr(0x80000, 0x54800000, 2), 4, "ecran trop bas");
    /* Une réservation qui n'est pas l'affichage n'abaisse rien. */
    neuf(4); propre(); rmrr(0x50000000, 0x54800000, 3); assert(!armer() && R.u[0].plm_limite == 0x5a700000);
    neuf(2); rmrr(0x64000000, 0x68800000, 2); assert(!armer() && R.u[1].plafond == 0);
    REFUS(rmrr(0x50000000, 0x54800000, 2), 2, "ecran sous la memoire, unite partagee");
    /* Écran exempté : aucune écriture sur son unité, les autres armées. */
    neuf(4); propre(); rmrr(0x64000000, 0x68800000, 2); R.mode = 1; etapes = 0; assert(!armer() && etapes == 2130);
    assert(l32(BASE + 0x64) == 0 && l32(BASE + 0x6c) == 0x5a700000 && l32(BASE + 0x3064) == 0x80000001u);
    nova_garde_sortie(&R); assert(R.pertes == 0 && R.etat == 2 && l32(BASE + 0x64) == 0);
    /* Armement après la sortie : rien d'écrit avant. */
    neuf(4); propre(); rmrr(0x64000000, 0x68800000, 2); R.mode = 2; assert(!armer() && l32(BASE + 0x1064) == 0 && l32(BASE + 0x1068) == 0xfff00000);
    nova_garde_sortie(&R); assert(R.pertes == 0 && l32(BASE + 0x1064) == 0x80000001u && l32(BASE + 0x64) == 0);
    neuf(4); propre(); R.mode = 2; assert(!armer()); U[2].muette = true; nova_garde_sortie(&R); assert(R.pertes);
    REFUS(R.mode = 1, 4, "ecran sans unite propre");
    REFUS(R.mode = 5, 4, "mode inconnu");
    /* Correction : rien d'écrit avant la sortie ; ensuite ponts, cartes, puis PMR. */
    neuf(4); propre(); rmrr(0x64000000, 0x68800000, 2); bus(); R.mode = 3; etapes = 0;
    assert(!armer() && !armer() && n_ordre == 0 && etapes == 0 && l32(BASE + 0x64) == 0 && l32(BASE + 0x3064) == 0);
    n_tsc = 0; nova_garde_sortie(&R); assert(R.pertes == 0 && R.etat == 2 && etapes == 39495969 && n_tsc == 3);
    assert(n_tsc == 3 && coupes_a[0] == 0 && coupes_a[1] == 5 && R.tsc[1] < R.tsc[2] && R.tsc[2] < R.tsc[3]);
    assert(R.fonctions == 5 && R.ponts == 2 && R.coupees == 5 && R.restees == 0);
    assert(n_ordre == 5 && ordre[0] == 29 << 3 && ordre[1] == 0x100 && ordre[2] == 20 << 3);
    assert(pci[0][2][1] == 0x100007 && pci[0][0][1] == 0x100006 && pci[2][0][1] == 0x100002 && pci[2][1][1] == 0x100003);
    for (int i = 0; i < 4; i++) assert(l32(BASE + i * 4096 + 0x64) == 0x80000001u);
    assert(R.u[0].plm_limite == 0x5a700000);
    /* Carte inactive recensée en dernier ; réveillée par le firmware, elle est coupée aussi. */
    neuf(4); propre(); bus(); fonction(0, 29, 6, 1, 3); fonction(0, 21, 12, 0, 2); R.mode = 3; assert(!armer() && nova_n_maitres == 6 && nova_n_ponts == 2);
    assert(nova_maitres[0] == 0x100 && nova_maitres[1] == 20 << 3 && nova_maitres[4] == 29 << 3 && nova_maitres[5] == 21 << 3);
    pci[0][21][1] |= 4; nova_garde_sortie(&R); assert(R.coupees == 5 && R.restees == 0 && !(pci[0][21][1] & 4));
    /* Une carte qui refuse la coupure est comptée ; les PMR restent posées. */
    neuf(4); propre(); bus(); collee = 0x200; R.mode = 3; assert(!armer()); nova_garde_sortie(&R);
    assert(R.restees == 1 && R.coupees == 4 && R.pertes == 0);
    /* Carte débranchée entre-temps, pont en boucle. */
    neuf(4); propre(); bus(); R.mode = 3; pci[2][0][6] = 0; pci[1][0][6] = 0; assert(!armer() && R.unites == 4 && nova_n_maitres == 3);
    neuf(4); propre(); bus(); R.mode = 3; assert(!armer()); memset(pci[2][0], 0xff, 32); nova_garde_sortie(&R); assert(R.coupees == 4 && R.restees == 0);
    neuf(4); propre(); bus(); R.mode = 3; assert(!armer()); U[1].muette = true; nova_garde_sortie(&R); assert(R.pertes);
    neuf(2); cachee = BASE + 4096; assert(!strcmp(armer(), "unite VT-d non projetee")); cachee = 0;
    /* Système ordinaire : même ordre, aucun repère, aucun refus fatal. */
#define PREPARER(prep) do { neuf(4); propre(); rmrr(0x64000000, 0x68800000, 2); bus(); R.mode = NOVA_ORDINAIRE; etapes = 0; prep; nova_garde_preparer(&R, T, C, nc, 48); } while (0)
#define COUPEES() (R.coupees == 5 && !(pci[2][0][1] & 4) && !(pci[0][20][1] & 4) && pci[0][2][1] & 4)
    PREPARER(); assert(R.etat == 1 && n_ordre == 0 && l32(BASE + 0x64) == 0);
    nova_garde_preparer(&R, T, C, nc, 48); assert(R.etat == 1 && n_ordre == 0); /* nouvel essai de sortie */
    n_tsc = 0; nova_garde_reduire(&R); assert(R.etat == 2 && R.pertes == 0 && R.restees == 0 && etapes == 0 && COUPEES());
    assert(ordre[0] == 29 << 3 && coupes_a[0] == 0 && coupes_a[1] == 5);
    for (int i = 0; i < 4; i++) assert(R.u[i].pmen_apres == 0x80000001u);
    /* Table absente, refusée ou unité illisible : cartes coupées, rien d'armé. */
    PREPARER(T[60]++); assert(R.etat == 0); nova_garde_reduire(&R); assert(R.etat == 3 && COUPEES() && l32(BASE + 0x64) == 0);
    PREPARER(cachee = BASE + 0x2000); cachee = 0; nova_garde_reduire(&R); assert(R.etat == 3 && COUPEES() && l32(BASE + 0x64) == 0);
    PREPARER(p(U[1].r + 8, 0xd2008c40660442, 8)); nova_garde_reduire(&R);
    assert(R.etat == 3 && COUPEES() && l32(BASE + 0x64) == 0x80000001u && l32(BASE + 0x1064) == 0 && l32(BASE + 0x3064) == 0x80000001u);
    PREPARER(); nova_garde_preparer(&R, NULL, C, nc, 48); nova_garde_reduire(&R); assert(R.etat == 3 && COUPEES());
    /* Le firmware a déjà des PMR, ou une unité ne répond pas : jamais dit complet. */
    PREPARER(p(U[1].r + 0x64, 0x80000001, 4)); nova_garde_reduire(&R); assert(R.etat == 3 && COUPEES());
    PREPARER(U[2].muette = true); nova_garde_reduire(&R); assert(R.etat == 3 && COUPEES() && l32(BASE + 0x64) == 0x80000001u && l32(BASE + 0x3064) == 0x80000001u);
    /* Une carte qui refuse la coupure reste signalée au noyau. */
    PREPARER(); collee = 0x200; nova_garde_reduire(&R); assert(R.restees == 1 && R.coupees == 4 && R.etat == 3);
    /* Autre bus racine, qu'aucun pont n'annonce : coupé aussi. */
    PREPARER(pci[2][0][6] = 0; pci[1][0][6] = 0); nova_garde_reduire(&R); assert(R.etat == 2 && !(pci[2][0][1] & 4) && !(pci[1][0][1] & 4));
    /* Trop de cartes : coupées dans la limite, jamais dit complet. */
    neuf(4); propre(); bus(); R.mode = NOVA_ORDINAIRE;
    fonction(1, 0, 6, 2, 7); for (int d = 1; d < 32; d++) { fonction(1, d, 2, 0, 6); fonction(2, d, 2, 0, 6); fonction(0, d, d == 2 ? 3 : d == 29 ? 6 : 2, d == 29, 6); }
    beaucoup = 2; nova_garde_preparer(&R, T, C, nc, 48); assert(R.etat == 1 && !nova_recensee); n_ordre = 0; nova_garde_reduire(&R); assert(R.etat == 3 && R.coupees > 60 && nova_n_maitres == NOVA_MAITRES); beaucoup = 1;
    puts("garde PMR du chargeur : tous les cas passent"); return 0;
}
