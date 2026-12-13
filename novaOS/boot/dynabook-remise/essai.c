// SPDX-License-Identifier: MIT
// Exécutable Darwin. Lie directement la fonction d'entrée C, jamais le PE.
// Tous les pointeurs et services ci-dessous appartiennent au processus de test.
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#define NOVA_ESSAI_DARWIN 1
#include "prequalification.c"

static EFI_SYSTEM_TABLE st;
static EFI_BOOT_SERVICES bs;
static SIMPLE_TEXT_OUTPUT_INTERFACE console;
static EFI_LOADED_IMAGE_PROTOCOL li;
static EFI_PCI_IO_PROTOCOL io[4];
static smbios protocole;
static _Alignas(4096) UINT8 page[4096];
static UINT8 *produit, *bios;
static CHAR16 option[] = u"dynabook-remise-v1";
static EFI_HANDLE image = &li;
static char ecran[2048];
static unsigned numero, appels, cartes, enumerations, localisations, lectures, reserves, rendus;
static unsigned sorties, chargements, minuterie, ecritures;
enum cas {
    NORMAL, MAUVAIS_CRC, MAUVAIS_BS, SELECTION, SUFFIXE, SANS_LI, SANS_SM, SM_ERREUR,
    SANS_BIOS, DEUX_BIOS, DEUX_PRODUITS, MEME_HANDLE, INDEX, HORS_PAGE, REPONSE,
    CARTE_LONGUE, MAUVAIS_PAS, INTERDITE, CHEVAUCHEMENT, MEMOIRE, RETOUR_CARTE,
    PCI_ABSENT, PCI_ERREUR, PCI_NOMBRE, PCI_MEMOIRE, AUTRE_BDF, BDF_DOUBLE,
    AUTRE_DOUBLE, HANDLE_DOUBLE, ETAGE_TARDIF, LOCALISATION_TARDIVE, BUS_INVALIDE,
    ID_ECHEC, CLASSE_ECHEC, ENTETE_ECHEC, AUTRE_ID, AUTRE_REVISION, ENTETE_DOUBLE,
    MASQUE, LIBERE_LISTE, LIBERE_CLES, MELANGE, ORDRE, PRODUIT_MSI, CONSOLE, FOURNISSEURS, LIBERE_SM, BIOS_DIFFERENT
};
static enum cas cas;
static void *occupes[9];
static unsigned serie_plan, requetes, mode, fonctions = 3, commandes, classes;
static EFI_STATUS complement(unsigned,EFI_PCI_IO_PROTOCOL_WIDTH,UINT32,UINTN,void *);
static EFI_STATUS carte_plan(UINTN *, EFI_MEMORY_DESCRIPTOR *, UINTN *, UINTN *, UINT32 *);
static EFI_STATUS chemin_plan(EFI_HANDLE, void **);
static void exemple(void);
static bool panne(unsigned, bool);

static EFI_STATUS EFIAPI ecrire(SIMPLE_TEXT_OUTPUT_INTERFACE *s, CHAR16 *p) {
    assert(s == &console);
    if (cas == CONSOLE) return EFI_DEVICE_ERROR;
    size_t i = strlen(ecran);
    while (*p) {
        assert(*p < 128 && i + 1 < sizeof ecran);
        ecran[i++] = (char)*p++;
    }
    ecran[i] = 0;
    return 0;
}

static EFI_STATUS EFIAPI allouer(EFI_MEMORY_TYPE type, UINTN n, void **p) {
    assert(type == EfiLoaderData && n <= BUDGET && reserves < 9);
    if (panne(reserves,false)) return EFI_OUT_OF_RESOURCES;
    if ((cas == MEMOIRE && reserves == 1) || (cas == PCI_MEMOIRE && reserves == 3))
        return EFI_OUT_OF_RESOURCES;
    *p = occupes[reserves++] = calloc(1, n);
    assert(*p);
    return 0;
}

static EFI_STATUS EFIAPI rendre(void *p) {
    unsigned i = 0;
    while (i < reserves && occupes[i] != p) ++i;
    assert(i < reserves && p);
    occupes[i] = NULL;
    free(p);
    ++rendus;
    if (panne(i,true)) return EFI_DEVICE_ERROR;
    if (cas == LIBERE_SM && !i) return EFI_DEVICE_ERROR;
    if ((cas == RETOUR_CARTE && i == 1) || (cas == LIBERE_LISTE && i == 2) ||
        (cas == LIBERE_CLES && i == 3)) return EFI_DEVICE_ERROR;
    return 0;
}

static EFI_STATUS EFIAPI cartographier(UINTN *n, EFI_MEMORY_DESCRIPTOR *d,
                                       UINTN *cle, UINTN *pas, UINT32 *v) {
    *cle = ++cartes;
    if (serie_plan && cartes > 3) return carte_plan(n,d,cle,pas,v);
    *pas = sizeof *d;
    *v = 1;
    if (!d) {
        *n = *pas;
        return EFI_BUFFER_TOO_SMALL;
    }
    assert(*n >= 2 * *pas);
    *n = *pas;
    if (cas == CARTE_LONGUE) return EFI_BUFFER_TOO_SMALL;
    if (cas == MAUVAIS_PAS) *pas = 0;
    d->PhysicalStart = (uintptr_t)page;
    d->Type = EfiBootServicesData;
    d->NumberOfPages = 1;
    if (cas == INTERDITE) d->Attribute = EFI_MEMORY_RP;
    if (cas == CHEVAUCHEMENT) { d[1] = d[0]; *n *= 2; }
    return 0;
}

static EFI_STATUS EFIAPI element(smbios *s, UINT16 *h, UINT8 *type, void **p, EFI_HANDLE *parent) {
    assert(s == &protocole && *type <= 1 && !parent && !enumerations && ++appels <= 4);
    if (*h != 0xfffe) {
        if ((cas == DEUX_BIOS && !*type) || (cas == DEUX_PRODUITS && *type)) return 0;
        if (cas == SM_ERREUR) return EFI_DEVICE_ERROR;
        return EFI_NOT_FOUND;
    }
    if (cas == SANS_BIOS && !*type) return EFI_NOT_FOUND;
    *p = *type ? produit : bios;
    *h = ((UINT8 *)*p)[2];
    if (cas == REPONSE) *type = 2;
    return 0;
}

static const EFI_GUID guid_sm = {0x03583ff6,0xcb36,0x4940,{0x94,0x7e,0xb9,0xb3,0x9f,0x4a,0xfa,0xf7}};

static EFI_STATUS EFIAPI lister(EFI_LOCATE_SEARCH_TYPE type, EFI_GUID *g, void *cle,
                                UINTN *n, EFI_HANDLE **p) {
    const EFI_GUID guid = EFI_PCI_IO_PROTOCOL_GUID;
    if (!memcmp(g, &guid_sm, sizeof guid_sm)) {
        assert(type == ByProtocol && !cle && !reserves && !appels);
        if (cas == SANS_SM) return EFI_NOT_FOUND;
        *n = cas == FOURNISSEURS ? 2 : 1;
        assert(!allouer(EfiLoaderData, *n * sizeof **p, (void **)p));
        (*p)[0] = &protocole;
        return 0;
    }
    assert(type == ByProtocol && !memcmp(g, &guid, sizeof guid) && !cle);
    assert(appels == 4 && rendus == 2 && ++enumerations == 1);
    if (cas == PCI_ERREUR) return EFI_DEVICE_ERROR;
    *n = cas == PCI_NOMBRE ? UINT64_MAX : fonctions;
    assert(!allouer(EfiLoaderData, fonctions * sizeof **p, (void **)p));
    for (unsigned i = 0; i < fonctions; ++i) (*p)[i] = &io[cas == ORDRE ? 2-i : i];
    if (cas == HANDLE_DOUBLE) (*p)[2] = &io[1];
    return 0;
}

static EFI_STATUS EFIAPI obtenir(EFI_HANDLE h, EFI_GUID *g, void **p) {
    const EFI_GUID charge = EFI_LOADED_IMAGE_PROTOCOL_GUID, pci = EFI_PCI_IO_PROTOCOL_GUID;
    const EFI_GUID chemin = EFI_DEVICE_PATH_PROTOCOL_GUID;
    if (!memcmp(g,&chemin,sizeof chemin)) return chemin_plan(h,p);
    if (h == image) {
        assert(!memcmp(g, &charge, sizeof charge));
        if (cas == SANS_LI) return EFI_NOT_FOUND;
        *p = &li;
    } else if (h == &protocole) {
        assert(!memcmp(g, &guid_sm, sizeof guid_sm));
        *p = &protocole;
    } else {
        assert(!memcmp(g, &pci, sizeof pci) && !lectures);
        if (cas == ETAGE_TARDIF && h == &io[2]) return EFI_DEVICE_ERROR;
        *p = h;
    }
    return 0;
}

static EFI_STATUS EFIAPI situer(EFI_PCI_IO_PROTOCOL *p, UINTN *s, UINTN *b, UINTN *d, UINTN *f) {
    assert(!lectures);
    ++localisations;
    unsigned i = (unsigned)(p-io);
    assert(i < fonctions);
    *s = *b = 0;
    *d = i == 0 ? 31 : i;
    *f = i == 0 ? 6 : 0;
    if (serie_plan && i >= 2) *b = 17;
    if (cas == PCI_ABSENT && !i) *s = 1;
    if (cas == AUTRE_BDF && !i) *f = 5;
    if (i == 2) {
        if (cas == BDF_DOUBLE) { *d = 31; *f = 6; }
        if (cas == AUTRE_DOUBLE) *d = 1;
        if (cas == LOCALISATION_TARDIVE) return EFI_DEVICE_ERROR;
        if (cas == BUS_INVALIDE) *b = 256;
    }
    return 0;
}

static EFI_STATUS EFIAPI lire(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH largeur,
                             UINT32 offset, UINTN n, void *sortie) {
    const unsigned positions[] = {0, 8, 12};
    UINT32 valeurs[] = {0x15fc8086, 0x02000020, 0};
    if (lectures == 3 && serie_plan)
        return complement((unsigned)(p-io),largeur,offset,n,sortie);
    assert(p == io && largeur == EfiPciIoWidthUint32 && n == 1 && localisations == fonctions);
    assert(lectures < 3 && offset == positions[lectures]);
    unsigned i = lectures++;
    if (cas == ID_ECHEC + i) return EFI_DEVICE_ERROR;
    if (cas == AUTRE_ID) valeurs[0] = 0xe0a11969;
    if (cas == AUTRE_REVISION) valeurs[1] ^= 1;
    if (cas == ENTETE_DOUBLE) valeurs[2] = 0x00800000;
    if (cas == MASQUE) valeurs[2] = 0xff00ffff;
    *(UINT32 *)sortie = valeurs[i];
    return 0;
}

static EFI_STATUS EFIAPI interdire(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH w,
                                  UINT32 o, UINTN n, void *v) {
    (void)p; (void)w; (void)o; (void)n; (void)v;
    ++ecritures; return EFI_ACCESS_DENIED;
}
static EFI_STATUS EFIAPI quitter(EFI_HANDLE h, UINTN cle) {
    (void)h; (void)cle; ++sorties; return EFI_INVALID_PARAMETER;
}
static EFI_STATUS EFIAPI demarrer(EFI_HANDLE h, UINTN *n, CHAR16 **p) {
    (void)h; (void)n; (void)p; ++chargements; return EFI_ACCESS_DENIED;
}
static EFI_STATUS EFIAPI desarmer(UINTN t, UINT64 code, UINTN n, CHAR16 *p) {
    (void)t; (void)code; (void)n; (void)p; ++minuterie; return EFI_ACCESS_DENIED;
}

static void sceller(EFI_TABLE_HEADER *h, uint64_t type, size_t n) {
    *h = (EFI_TABLE_HEADER){.Signature=type, .Revision=0x20064, .HeaderSize=(UINT32)n};
    h->CRC32 = (UINT32)crc32(0, (const Bytef *)h, (uInt)n);
}

static void initialiser(enum cas c) {
    cas = c;
    ecran[0] = 0;
    appels = cartes = enumerations = localisations = lectures = reserves = rendus = 0;
    protocole.next = element;
    bs = (EFI_BOOT_SERVICES){
        .HandleProtocol = obtenir, .LocateHandleBuffer = lister,
        .AllocatePool = allouer, .FreePool = rendre, .GetMemoryMap = cartographier,
        .ExitBootServices = quitter, .StartImage = demarrer, .SetWatchdogTimer = desarmer,
    };
    console.OutputString = ecrire;
    st = (EFI_SYSTEM_TABLE){.BootServices = &bs, .ConOut = &console};
    li = (EFI_LOADED_IMAGE_PROTOCOL){.SystemTable = &st, .LoadOptions = option,
        .Revision = EFI_LOADED_IMAGE_PROTOCOL_REVISION, .LoadOptionsSize = sizeof option};
    for (unsigned i = 0; i < fonctions; ++i) {
        io[i].GetLocation = situer;
        io[i].Pci.Read = lire;
        io[i].Pci.Write = interdire;
    }
    memset(page, 0, sizeof page);
    produit = page;
    bios = page + 256;
    produit[0] = 1; produit[1] = 8; produit[2] = 1; produit[5] = 2;
    memcpy(produit+8, "AUTRE\0TECRA A50-J\0PRIVE", sizeof "AUTRE\0TECRA A50-J\0PRIVE");
    bios[1] = 18; bios[2] = 2; bios[5] = 1;
    strcpy((char *)bios+18, "Version 2.90");
    if (cas == SELECTION) li.LoadOptions = NULL;
    if (cas == SUFFIXE) li.LoadOptionsSize += 2;
    if (cas == MEME_HANDLE) bios[2] = 1;
    if (cas == INDEX) produit[5] = 4;
    if (cas == HORS_PAGE) {
        memcpy(page + 4096 - 30, bios, 30);
        bios = page + 4096 - 30;
    }
    if (cas == PRODUIT_MSI) strcpy((char *)produit+14, "GE62");
    if (cas == BIOS_DIFFERENT) strcpy((char *)bios+18, "2.90");
    if (cas == MELANGE) bios[0] = 1;
    if (serie_plan) exemple();
    sceller(&st.Hdr, EFI_SYSTEM_TABLE_SIGNATURE, sizeof st);
    sceller(&bs.Hdr, EFI_BOOT_SERVICES_SIGNATURE, sizeof bs);
    if (cas == MAUVAIS_CRC) st.Hdr.CRC32 ^= 1;
    if (cas == MAUVAIS_BS) bs.Hdr.CRC32 ^= 1;
}

static void verifier(enum cas c, const char *nom, const char *mot, unsigned liste, unsigned mots) {
    ++numero;
    initialiser(c);
    EFI_STATUS resultat = nova_prequalification(image, &st);
    assert(resultat == EFI_ABORTED);
#ifdef NOVA_TEST_PHOTO
    verifier_texte(ecran);
#endif
    if (mot && !strstr(ecran,mot)) fprintf(stderr,"%s attend %s, recu %s\n",nom,mot,ecran);
    assert(mot ? strstr(ecran, mot) != NULL : !ecran[0]);
    assert(!strstr(ecran, "PRIVE") && !strstr(ecran, "Version 2.90") && !strstr(ecran, "TECRA"));
    assert((strstr(ecran, "Confiance firmware supposee") != NULL) ==
           (cas == NORMAL || cas == ORDRE || cas == MASQUE));
    assert(!sorties && !chargements && !minuterie && !ecritures && reserves == rendus);
    assert(enumerations == liste && lectures == mots);
    if (cas <= SANS_LI && cas != NORMAL) assert(!cartes && !appels);
    if (serie_plan) {
        printf("plan=%s chemins=%u commandes=%u classes=%u ",nom,requetes,commandes,classes);
    } else assert(!requetes);
    printf("%s sm=%u cartes=%u liste=%u localisations=%u lectures=%u allocations=%u rendus=%u"
           " EBS=%u lancement=%u minuterie=%u ecritures=%u retour=ABORTED\n",
           nom, appels, cartes, enumerations, localisations, lectures, reserves, rendus,
           sorties, chargements, minuterie, ecritures);
}

#ifdef NOVA_TEST_BOOT
static unsigned serie_boot;
static void ajouter_pages(UINTN *, EFI_MEMORY_DESCRIPTOR *, UINTN *);
#endif
#include "essai_plan.h"
#ifdef NOVA_TEST_BOOT
#include "essai_boot.h"
#endif
#define CAS(c,m,l,n) verifier(c,#c,m,l,n)
int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1],"--dmar")) return dmar_seule();
    assert(argc == 1);
    CAS(NORMAL, "RSDP - inconnu (absent)", 1, 3);
    CAS(MAUVAIS_CRC, NULL, 0, 0);
    CAS(MAUVAIS_BS, NULL, 0, 0);
    CAS(SELECTION, "Selection absente", 0, 0);
    CAS(SUFFIXE, "Selection absente", 0, 0);
    CAS(SANS_LI, "Selection absente", 0, 0);
    CAS(SANS_SM, "inconnu (absent)", 0, 0);
    CAS(SM_ERREUR, "service EFI", 0, 0);
    CAS(SANS_BIOS, "BIOS : inconnu (absent)", 0, 0);
    CAS(DEUX_BIOS, "BIOS : inconnu (ambigu)", 0, 0);
    CAS(DEUX_PRODUITS, "Produit : inconnu (ambigu)", 0, 0);
    CAS(MEME_HANDLE, "inconnu (ambigu)", 0, 0);
    CAS(INDEX, "champ invalide", 0, 0);
    CAS(HORS_PAGE, "troncature", 0, 0);
    CAS(REPONSE, "champ invalide", 0, 0);
    CAS(CARTE_LONGUE, "borne ou troncature", 0, 0);
    CAS(MAUVAIS_PAS, "champ invalide", 0, 0);
    CAS(INTERDITE, "champ invalide", 0, 0);
    CAS(CHEVAUCHEMENT, "inconnu (ambigu)", 0, 0);
    CAS(MEMOIRE, "service EFI", 0, 0);
    CAS(RETOUR_CARTE, "service EFI", 0, 0);
    CAS(PCI_ABSENT, "unicite) : inconnu (absent)", 1, 0);
    CAS(PCI_ERREUR, "liste) : inconnu (service EFI)", 1, 0);
    CAS(PCI_NOMBRE, "borne ou troncature", 1, 0);
    CAS(PCI_MEMOIRE, "service EFI", 1, 0);
    CAS(AUTRE_BDF, "unicite) : inconnu (absent)", 1, 0);
    CAS(BDF_DOUBLE, "unicite) : inconnu (ambigu)", 1, 0);
    CAS(AUTRE_DOUBLE, "unicite) : inconnu (ambigu)", 1, 0);
    CAS(HANDLE_DOUBLE, "unicite) : inconnu (ambigu)", 1, 0);
    CAS(ETAGE_TARDIF, "localisation) : inconnu (service EFI)", 1, 0);
    CAS(LOCALISATION_TARDIVE, "localisation) : inconnu (service EFI)", 1, 0);
    CAS(BUS_INVALIDE, "champ invalide", 1, 0);
    CAS(ID_ECHEC, "ID) : inconnu (service EFI)", 1, 1);
    CAS(CLASSE_ECHEC, "classe/revision) : inconnu (service EFI)", 1, 2);
    CAS(ENTETE_ECHEC, "en-tete) : inconnu (service EFI)", 1, 3);
    CAS(AUTRE_ID, "ID) : discordant", 1, 1);
    CAS(AUTRE_REVISION, "classe/revision) : discordant", 1, 2);
    CAS(ENTETE_DOUBLE, "en-tete) : discordant", 1, 3);
    CAS(MASQUE, "RSDP - inconnu (absent)", 1, 3);
    CAS(LIBERE_LISTE, "liberation) : inconnu", 1, 3);
    CAS(LIBERE_CLES, "liberation) : inconnu", 1, 3);
    CAS(MELANGE, "champ invalide", 0, 0);
    CAS(ORDRE, "RSDP - inconnu (absent)", 1, 3);
    CAS(PRODUIT_MSI, "Produit : discordant", 0, 0);
    CAS(CONSOLE, NULL, 0, 0);
    CAS(FOURNISSEURS, "inconnu (ambigu)", 0, 0);
    CAS(LIBERE_SM, "service EFI", 0, 0);
    CAS(BIOS_DIFFERENT, "BIOS : discordant", 0, 0);

    // Les deux NUL doivent tenir dans la borne, y compris au dernier octet.
    for (size_t i = 0; i < 32; ++i) assert(champ(bios, i, 0, 2) != EXACT);
    assert(champ(bios, 32, 0, 2) != EXACT); // dernière entrée discordante
    strcpy((char *)bios+18, "Version 2.90");
    for (size_t i = 0; i < 32; ++i) assert(champ(bios, i, 0, 2) != EXACT);
    assert(champ(bios, 32, 0, 2) == EXACT);
    bios[5] = 0; assert(champ(bios, 32, 0, 2) == INVALIDE);
    bios[5] = 1; bios[18] = 0x80; assert(champ(bios, 32, 0, 2) == INVALIDE);
    assert(!etendue((void *)(UINTPTR_MAX-3), 4));
    printf("scenarios=%u EBS=%u reprise=0 lancement=%u minuterie=%u ecritures=%u\n",
           numero, sorties, chargements, minuterie, ecritures);
    tester_plan();
#ifdef NOVA_TEST_BOOT
    tester_boot();
#endif
    return 0;
}
