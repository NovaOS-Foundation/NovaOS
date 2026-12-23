// SPDX-License-Identifier: BSD-2-Clause
/*
 * Relevé affiché avant toute écriture VT-d, puis repères dessinés dans l'image.
 * Lectures seulement : configuration PCI, unités VT-d, table des pages de
 * l'affichage intégré (Intel 9A49). Aucun registre de l'affichage n'est écrit.
 *
 * Inclus dans common/protos/limine.c, avant le choix du mode vidéo.
 */
#define NOVA_RELEVE
#include <lib/nova_garde_pmr.h>
extern struct nova_garde_rapport *nova_garde;
uint32_t nova_pci32(uint32_t devfn, uint32_t o);
void nova_etape(uint32_t n, bool faite);

/* La page est-elle projetée par le firmware ? Sinon, la lire planterait. */
static bool nova_projetee(uint64_t va) {
    uint64_t t, cr4;
    asm volatile ("mov %%cr3, %0" : "=r" (t));
    asm volatile ("mov %%cr4, %0" : "=r" (cr4));
    for (int d = cr4 & (1 << 12) ? 48 : 39; d >= 12; d -= 9) {
        uint64_t e = mminq((t & 0xffffffffff000ull) + ((va >> d) & 511) * 8);
        if (!(e & 1)) return false;
        if (d == 12 || (d <= 30 && e & 128)) return true;
        t = e;
    }
    return false;
}

static void nova_releve_ecran(uint64_t rmrr, uint64_t rmrr_fin) {
    EFI_GUID guide = EFI_GRAPHICS_OUTPUT_PROTOCOL_GUID;
    EFI_GRAPHICS_OUTPUT_PROTOCOL *gop = NULL;
    if (gBS->LocateProtocol(&guide, NULL, (void **)&gop) || gop == NULL || gop->Mode == NULL) {
        print("Sortie graphique absente\n");
        return;
    }
    uint64_t image = gop->Mode->FrameBufferBase, octets = gop->Mode->FrameBufferSize;
    print("Image %X +%X\n", image, octets);
    if (nova_pci32(0x10, 0) != 0x9a498086) {
        print("Affichage %x : table des pages non lue\n", nova_pci32(0x10, 0));
        return;
    }
    uint64_t bar0 = ((uint64_t)nova_pci32(0x10, 0x14) << 32 | nova_pci32(0x10, 0x10)) & ~15ull;
    uint64_t bar2 = ((uint64_t)nova_pci32(0x10, 0x1c) << 32 | nova_pci32(0x10, 0x18)) & ~15ull;
    print("BAR0 %X BAR2 %X | BDSM %x:%x CMD %x\n", bar0, bar2,
          nova_pci32(0x10, 0xc4), nova_pci32(0x10, 0xc0), nova_pci32(0x10, 4) & 0xffff);
#ifdef NOVA_RELEVE_LABO
    image = bar2 + 0x5000; /* banc QEMU : image fictive derrière la table simulée */
#endif
    uint64_t premiere = (image - bar2) >> 12, n = (octets + 4095) >> 12;
    if (image < bar2 || octets == 0 || octets > (256ull << 20) || premiere + n + 160 > (8ull << 20) / 8 || !(nova_pci32(0x10, 4) & 2)
     || !nova_projetee(bar0 + 0x800000 + premiere * 8)
     || !nova_projetee(bar0 + 0x800000 + (premiere + n + 159) * 8)) {
        print("Table des pages de l'ecran illisible\n");
        return;
    }
    /* L'affichage lit un peu au-delà de l'image : 160 pages de marge. */
    uint64_t mini = ~0ull, maxi = 0; uint32_t absentes = 0, marge = 0;
    for (uint64_t i = 0; i < n + 160; i++) {
        uint64_t e = mminq(bar0 + 0x800000 + (premiere + i) * 8), a = e & 0x3ffffffff000ull;
        bool dehors = !(e & 1) || a < rmrr || a >= rmrr_fin;
        if (i >= n) { marge += dehors; continue; }
        if (!(e & 1)) { absentes++; continue; }
        if (a < mini) mini = a;
        if (a > maxi) maxi = a;
    }
    print("Image en memoire %X-%X absentes %u marge hors plage %u | %s\n", mini, maxi + 0x1000, absentes, marge,
          absentes == 0 && mini >= rmrr && maxi < rmrr_fin ? "DANS la plage reservee" : "HORS de la plage reservee");
}

static void nova_releve(uint64_t mode) {
    static const char *noms[] = {"protection complete avant la sortie", "ecran sans protection avant NovaOS", "secours : ecran exempte, armement apres le firmware", "correction : cartes coupees puis protegees a la sortie"};
    const uint8_t *dmar = acpi_get_table("DMAR", 0);
    print("\e[2J\e[H\nNovaOS - releve avant essai DMA | %s\n\n", noms[mode]);
    print("Pont TOLUD %x BDSM %x BGSM %x TSEG %x\n", nova_pci32(0, 0xbc), nova_pci32(0, 0xb0), nova_pci32(0, 0xb4), nova_pci32(0, 0xb8));
    uint64_t rmrr = 0, fin = 0;
    uint32_t n = dmar ? (uint32_t)nova_l64(dmar + 4) : 0;
    for (uint32_t o = 48; dmar && o + 24 <= n;) {
        const uint8_t *e = dmar + o;
        uint16_t genre = nova_l16(e), l = nova_l16(e + 2);
        if (l < 16 || l > n - o) break;
        o += l;
        uint64_t a = nova_l64(e + 8);
        if (genre == 1 && l >= 32) {
            print("RMRR %X-%X fonction %x classe %x\n", a, nova_l64(e + 16) + 1, e[30] << 3 | e[31], nova_pci32(e[30] << 3 | e[31], 8) >> 8);
            if (nova_pci32(e[30] << 3 | e[31], 8) >> 24 == 3) { rmrr = a; fin = nova_l64(e + 16) + 1; }
        }
        if (genre == 0)
            print("VT-d %X %s GSTS %x FSTS %x PMEN %x PLM %x-%x PHM %X-%X\n", a, e[4] & 1 ? "autres" : "propre", mmind(a + 0x1c), mmind(a + 0x34),
                  mmind(a + 0x64), mmind(a + 0x68), mmind(a + 0x6c), mminq(a + 0x70), mminq(a + 0x78));
    }
    nova_releve_ecran(rmrr, fin);
    /* Carte mémoire : fin de la mémoire basse et tout ce qui touche l'écran. */
    static uint8_t carte[32768];
    UINTN taille = sizeof carte, cle, pas; uint32_t version;
    if (gBS->GetMemoryMap(&taille, (void *)carte, &cle, &pas, &version) == 0) {
        uint64_t derniere = 0, haute = 0; uint32_t type = 0;
        for (size_t o = 0; o < taille; o += pas) {
            uint32_t t = (uint32_t)nova_l64(carte + o);
            uint64_t d = nova_l64(carte + o + 8), f = d + nova_l64(carte + o + 24) * 4096;
            if (rmrr && d < fin && f > rmrr) print("Carte EFI %X-%X type %u touche l'ecran\n", d, f, t);
            if (t == 0 || t == 11 || t == 12) continue;
            if (d < NOVA_QUATRE_GIO) { if (f > derniere) { derniere = f; type = t; } }
            else if (f > haute) haute = f;
        }
        print("Memoire basse jusqu'a %X (type %u), haute %X | ecran %s\n", derniere, type, haute,
              rmrr == 0 ? "sans plage" : derniere <= rmrr ? "au-dessus, jamais couvert" : "SOUS la limite, epargne");
    } else {
        print("Carte EFI illisible\n");
    }
    print("\nAucun registre VT-d ecrit a ce stade. Photographie cet ecran.\nSuite dans 20 secondes : ecran noir, puis des carres blancs, un par etape.\n");
    stall(20000000);
}
