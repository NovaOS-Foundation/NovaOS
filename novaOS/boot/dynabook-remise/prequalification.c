// SPDX-License-Identifier: MIT
// Programme EFI de préqualification uniquement. Ni chargeur ni pilote.
// Les types EFI proviennent des en-têtes de la source Limine épinglée.
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <efi.h>

#if !defined(NOVA_DYNABOOK_REMISE_V1) || NOVA_DYNABOOK_REMISE_V1 != 1
#error Selection privee obligatoire
#endif

#ifdef NOVA_DYNABOOK_PHOTO
#if NOVA_DYNABOOK_PHOTO != 1 || defined(NOVA_TEST_BOOT)
#error Presentation manuelle sans fournisseur de test
#endif
#endif

// Limites privées de travail, reprises du lecteur A8. Aucun écrêtage
// d'une liste de descripteurs. Une chaîne incomplète reste inconnue.
enum { BUDGET = 1024 * 1024, PAS_MAX = 1024, ENREGISTREMENT_MAX = 65535 };
#include "descriptions.h"
#if defined(NOVA_TEST_BOOT) && (defined(_WIN32) || !defined(__APPLE__) || !defined(NOVA_ESSAI_DARWIN))
#error Services inertes reserves aux essais Darwin
#endif
struct cible { enum constat produit, bios, pci; };

typedef struct smbios smbios;
typedef EFI_STATUS (EFIAPI *suivant)(smbios *, UINT16 *, UINT8 *, void **, EFI_HANDLE *);
struct smbios { void *add, *update, *remove; suivant next; };

static bool etendue(const void *p, size_t n) {
    return p && n && (uintptr_t)p <= UINTPTR_MAX - n;
}

// CRC32 UEFI, octets du CRC traités à zéro sans modifier la table.
// Ne couvre que les deux tailles ABI connues de cette édition 64 bits.
static bool table(const EFI_TABLE_HEADER *h, uint64_t signature, size_t taille) {
    if (!etendue(h, taille) || (uintptr_t)h % 8 || h->Signature != signature ||
        h->HeaderSize != taille || h->Reserved || h->Revision < 0x20000) return false;
    const uint8_t *p = (const uint8_t *)h;
    uint32_t crc = UINT32_MAX;
    for (size_t i = 0; i < taille; ++i) {
        size_t pos = offsetof(EFI_TABLE_HEADER, CRC32);
        if (i < pos || i >= pos + 4) crc ^= p[i];
        for (unsigned j = 0; j < 8; ++j)
            crc = (crc >> 1) ^ ((0u - (crc & 1u)) & 0xedb88320u);
    }
    return ~crc == h->CRC32;
}

// LoadOptions privé, UTF-16 aligné, NUL final compris. Aucun argument
// d'un autre profil, aucun préfixe et aucune sélection par défaut.
struct image_pe { uintptr_t adresse; uint64_t taille; };
static bool selection(EFI_HANDLE image, EFI_SYSTEM_TABLE *st, struct image_pe *pe) {
    static const CHAR16 attendu[] = u"dynabook-remise-v1";
    EFI_GUID guid = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *li = NULL;
    if (!image || st->BootServices->HandleProtocol(image, &guid, (void **)&li) ||
        !li || li->Revision != EFI_LOADED_IMAGE_PROTOCOL_REVISION || li->SystemTable != st ||
        li->LoadOptionsSize != sizeof attendu || (uintptr_t)li->LoadOptions % 2 ||
        !etendue(li->LoadOptions, sizeof attendu)) return false;
    const CHAR16 *options = li->LoadOptions;
    for (size_t i = 0; i < sizeof attendu / sizeof *attendu; ++i)
        if (options[i] != attendu[i]) return false;
    *pe = (struct image_pe){(uintptr_t)li->ImageBase,li->ImageSize};
    return true;
}

static enum constat champ(const uint8_t *p, size_t n, unsigned type, uint16_t handle) {
    if (n < 6 || (size_t)p[1] + 2 > n) return BORNE;
    if (type > 1 || p[0] != type || p[1] < (type == 0 ? 0x12 : 8) ||
        handle >= 0xfffe || (p[2] | ((uint16_t)p[3] << 8)) != handle || !p[5])
        return INVALIDE;
    const char *attendu = type == 0 ? "Version 2.90" : "TECRA A50-J";
    // Champ d'index 5 dans les deux structures. Ne jamais copier les
    // enregistrements ni restituer les chaînes, y compris sur erreur.
    size_t i = p[1];
    enum constat r = INVALIDE;
    for (unsigned index = 1; i < n; ++index) {
        if (!p[i]) return INVALIDE;
        size_t debut = i;
        while (i < n && p[i]) ++i;
        if (i == n || i + 1 == n) return BORNE;
        if (index == p[5]) {
            size_t longueur = 0;
            while (attendu[longueur]) ++longueur;
            r = i-debut == longueur ? EXACT : DIFFERENT;
            for (size_t j = debut; j < i; ++j) {
                if (p[j] < 0x20 || p[j] > 0x7e) return INVALIDE;
                if (r == EXACT && attendu[j-debut] != (char)p[j]) r = DIFFERENT;
            }
        }
        if (!p[++i]) return r; // double NUL vérifié dans la zone bornée
    }
    return BORNE;
}

static bool format(UINTN taille, UINTN pas, UINT32 version) {
    return taille && taille <= BUDGET && pas >= sizeof(EFI_MEMORY_DESCRIPTOR) &&
           pas <= PAS_MAX && pas % 8 == 0 && taille % pas == 0 && version == 1;
}

// La carte borne les lectures. Elle n'est ni la carte finale ni une garde.
static enum constat lire_champ(EFI_BOOT_SERVICES *bs, void *carte, UINTN capacite,
                               const uint8_t *p, unsigned type, uint16_t handle) {
    UINTN n = capacite, cle = 0, pas = 0;
    UINT32 version = 0;
    EFI_STATUS s = bs->GetMemoryMap(&n, carte, &cle, &pas, &version);
    if (s == EFI_BUFFER_TOO_SMALL || n > capacite) return BORNE;
    if (s) return SERVICE;
    if (!format(n, pas, version)) return INVALIDE;
    uint64_t fin = 0;
    const uintptr_t adresse = (uintptr_t)p;
    for (UINTN i = 0; i < n; i += pas) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((uint8_t *)carte + i);
        uint64_t base = d->PhysicalStart;
        if (base % 4096 || !d->NumberOfPages || d->NumberOfPages > (UINT64_MAX-base)/4096)
            return INVALIDE;
        uint64_t haut = base + d->NumberOfPages * 4096;
        if (adresse < base || adresse >= haut) continue;
        if (fin) return AMBIGU;
        if ((d->Type != EfiBootServicesData && d->Type != EfiRuntimeServicesData &&
             d->Type != EfiACPIReclaimMemory && d->Type != EfiACPIMemoryNVS) ||
            (d->Attribute & EFI_MEMORY_RP)) return INVALIDE;
        fin = haut;
    }
    if (!fin) return BORNE;
    uint64_t limite = fin-adresse;
    if (limite > ENREGISTREMENT_MAX) limite = ENREGISTREMENT_MAX;
    for (UINTN i = 0; i < n; i += pas) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((uint8_t *)carte + i);
        if (d->PhysicalStart > adresse && d->PhysicalStart < adresse + limite) return AMBIGU;
    }
    return champ(p, limite, type, handle);
}

static enum constat unique(EFI_BOOT_SERVICES *bs, smbios *sm, void *carte,
                           UINTN capacite, UINT8 type, UINT16 *id) {
    UINT8 demande = type;
    UINT16 h = 0xfffe;
    void *p = NULL;
    EFI_STATUS s = sm->next(sm, &h, &demande, &p, NULL);
    if (s == EFI_NOT_FOUND) return ABSENT;
    if (s) return SERVICE;
    if (!p || demande != type || h >= 0xfffe) return INVALIDE;
    *id = h;
    enum constat r = lire_champ(bs, carte, capacite, p, type, h);
    // Fin de l'emprunt. Ne garder ni pointeur ni chaîne au second appel.
    p = NULL;
    s = sm->next(sm, &h, &demande, &p, NULL);
    if (!s) return AMBIGU;
    return s == EFI_NOT_FOUND ? r : SERVICE;
}

static void identite(EFI_BOOT_SERVICES *bs, struct cible *c) {
    EFI_GUID guid = {0x03583ff6,0xcb36,0x4940,{0x94,0x7e,0xb9,0xb3,0x9f,0x4a,0xfa,0xf7}};
    smbios *sm = NULL;
    EFI_HANDLE *liste = NULL;
    UINTN nombre = 0;
    EFI_STATUS s = bs->LocateHandleBuffer(ByProtocol, &guid, NULL, &nombre, &liste);
    if (s || !liste) {
        c->bios = c->produit = s == EFI_NOT_FOUND ? ABSENT : SERVICE;
        return;
    }
    // LocateProtocol seul ne distinguerait pas deux fournisseurs SMBIOS.
    enum constat r = nombre > 1 ? AMBIGU : ABSENT;
    if (nombre == 1) {
        r = SERVICE;
        if ((uintptr_t)liste % _Alignof(EFI_HANDLE) == 0 && liste[0] &&
            !bs->HandleProtocol(liste[0], &guid, (void **)&sm) && sm && sm->next)
            r = EXACT;
    }
    if (bs->FreePool(liste)) r = SERVICE;
    if (r != EXACT) {
        c->bios = c->produit = r;
        return;
    }
    UINTN n = 0, cle = 0, pas = 0;
    UINT32 version = 0;
    if (bs->GetMemoryMap(&n, NULL, &cle, &pas, &version) != EFI_BUFFER_TOO_SMALL) {
        c->bios = c->produit = SERVICE;
        return;
    }
    if (!format(n, pas, version) || n > BUDGET - 4 * pas) {
        c->bios = c->produit = BORNE;
        return;
    }
    n += 4 * pas;
    void *carte = NULL;
    if (bs->AllocatePool(EfiLoaderData, n, &carte) || !carte) {
        c->bios = c->produit = SERVICE;
        return;
    }
    UINT16 produit = 0xfffe, bios = 0xfffe;
    if (!etendue(carte, n) || (uintptr_t)carte % 8) c->bios = c->produit = BORNE;
    else {
        c->produit = unique(bs, sm, carte, n, 1, &produit);
        c->bios = unique(bs, sm, carte, n, 0, &bios);
        if (bios != 0xfffe && bios == produit) c->bios = c->produit = AMBIGU;
    }
    if (bs->FreePool(carte)) c->bios = c->produit = SERVICE;
}

// Pas de second parcours du bus. Conserver les clés jusqu'à l'examen
// des doublons, puis rendre les deux allocations avant de quitter le PE.
// La même clé sert à trier la carte dans chemins.h.
enum etape { AUCUNE, LISTE, LOCALISATION, UNICITE, IDENTIFIANT, CLASSE, ENTETE, LIBERATION };

static void descendre(struct cle_pci *v, size_t i, size_t n, unsigned k) {
    // n est borné par le budget de travail. Pile constante.
    while (i < n / 2) {
        size_t j = 2*i + 1;
        if (j + 1 < n && v[j].valeur[k] < v[j+1].valeur[k]) ++j;
        if (v[i].valeur[k] >= v[j].valeur[k]) break;
        struct cle_pci t = v[i]; v[i] = v[j]; v[j] = t;
        i = j;
    }
}

static bool distinctes(struct cle_pci *v, size_t n, unsigned k) {
    for (size_t i = n / 2; i; --i) descendre(v, i-1, n, k);
    while (n > 1) {
        --n;
        struct cle_pci t = v[0]; v[0] = v[n]; v[n] = t;
        descendre(v, 0, n, k);
        if (v[0].valeur[k] == v[n].valeur[k]) return false;
    }
    return true;
}

static enum constat configuration(EFI_PCI_IO_PROTOCOL *io, enum etape *etape,
                                   UINT32 *classe) {
    static const struct { UINT32 position, masque, attendu; } mots[] = {
        {0, 0xffffffff, 0x15fc8086}, {8, 0xffffffff, 0x02000020}, {12, 0x00ff0000, 0},
    };
    for (unsigned i = 0; i < 3; ++i) {
        *etape = (enum etape)(IDENTIFIANT + i);
        UINT32 v = UINT32_MAX;
        if (!io->Pci.Read || io->Pci.Read(io, EfiPciIoWidthUint32, mots[i].position, 1, &v))
            return SERVICE;
        if (v == UINT32_MAX || (i == 0 && (v & 65535) == 65535)) return ABSENT;
        if ((v & mots[i].masque) != mots[i].attendu) return DIFFERENT;
        if (i == 1) *classe = v;
    }
    return EXACT;
}

static const CHAR16 *motif(enum constat);
static void texte(EFI_SYSTEM_TABLE *, const CHAR16 *);
#include "inventaire.h"

static enum constat ethernet(EFI_SYSTEM_TABLE *st, enum etape *etape, struct plan *plan,
                              struct image_pe pe) {
    EFI_BOOT_SERVICES *bs = st->BootServices;
    EFI_GUID guid = EFI_PCI_IO_PROTOCOL_GUID;
    EFI_HANDLE *liste = NULL;
    UINTN n = 0;
    *etape = LISTE;
    EFI_STATUS s = bs->LocateHandleBuffer(ByProtocol, &guid, NULL, &n, &liste);
    if (s) return s == EFI_NOT_FOUND ? ABSENT : SERVICE;
    if (!liste) return INVALIDE;
    struct cle_pci *cles = NULL;
    EFI_PCI_IO_PROTOCOL *cible = NULL;
    enum constat r = BORNE;
    if (!n || n > BUDGET / (sizeof *cles + sizeof *liste) ||
        (uintptr_t)liste % _Alignof(EFI_HANDLE) || !etendue(liste, n*sizeof *liste)) goto fin;
    r = SERVICE;
    if (bs->AllocatePool(EfiLoaderData, n*sizeof *cles, (void **)&cles) || !cles) {
        cles = NULL;
        goto fin;
    }
    if ((uintptr_t)cles % _Alignof(struct cle_pci) || !etendue(cles, n*sizeof *cles)) goto fin;
    *etape = LOCALISATION;
    for (UINTN i = 0; i < n; ++i) {
        EFI_PCI_IO_PROTOCOL *io = NULL;
        UINTN seg = UINT64_MAX, bus = UINT64_MAX, dev = UINT64_MAX, fn = UINT64_MAX;
        if (!liste[i] || bs->HandleProtocol(liste[i], &guid, (void **)&io) || !io ||
            !io->GetLocation || io->GetLocation(io, &seg, &bus, &dev, &fn)) goto fin;
        if (seg > 65535 || bus > 255 || dev > 31 || fn > 7) { r = INVALIDE; goto fin; }
        cles[i] = (struct cle_pci){{(uintptr_t)liste[i], (uintptr_t)io,
                                   seg<<16 | bus<<8 | dev<<3 | fn}};
        if (!seg && !bus && dev == 31 && fn == 6) cible = io;
    }
    *etape = UNICITE;
    for (unsigned k = 0; k < 3; ++k)
        if (!distinctes(cles, n, k)) { r = AMBIGU; goto fin; }
    UINT32 classe = 0;
    r = cible ? configuration(cible, etape, &classe) : ABSENT;
    if (r == EXACT) {
        struct zone z = {pe.adresse,0};
        if (pe.taille <= UINTPTR_MAX-pe.adresse) z.fin = pe.adresse+pe.taille;
        relever_plan(st,plan,z,cles,n,classe);
    }
fin:
    if (cles && bs->FreePool(cles)) { *etape = LIBERATION; r = SERVICE; }
    if (bs->FreePool(liste)) { *etape = LIBERATION; r = SERVICE; }
    return r;
}

static const CHAR16 *motif(enum constat c) {
    switch (c) {
        case EXACT: return u"conforme";
        case DIFFERENT: return u"discordant";
        case ABSENT: return u"inconnu (absent)";
        case AMBIGU: return u"inconnu (ambigu)";
        case INVALIDE: return u"inconnu (champ invalide)";
        case BORNE: return u"inconnu (borne ou troncature)";
        case SERVICE: return u"inconnu (service EFI)";
        case NON_GERE: return u"inconnu (non pris en charge)";
        default: return u"non examine";
    }
}

static void texte(EFI_SYSTEM_TABLE *st, const CHAR16 *msg) {
    // Console déjà fournie. Pas d'attente, de journal persistant ou de
    // tentative sur une autre sortie si la console refuse le message.
    (void)st->ConOut->OutputString(st->ConOut, (CHAR16 *)msg);
}

static void afficher(EFI_SYSTEM_TABLE *st, struct cible c, enum etape e, const struct plan *plan) {
    static const CHAR16 *const noms[] = {
        u"non lance", u"liste", u"localisation", u"unicite", u"ID", u"classe/revision",
        u"en-tete", u"liberation"
    };
    texte(st, u"Produit : "); texte(st, motif(c.produit));
#ifdef NOVA_DYNABOOK_PHOTO
    texte(st, u"  BIOS : ");
#else
    texte(st, u"\r\nBIOS : ");
#endif
    texte(st, motif(c.bios));
    texte(st, u"\r\nPCI ("); texte(st, noms[e]); texte(st, u") : "); texte(st, motif(c.pci));
    if (c.produit == EXACT && c.bios == EXACT && c.pci == EXACT) {
        texte(st, u"\r\nCible conforme. Confiance firmware supposee avant reprise.\r\n");
        bilan_plan(st,plan);
#ifndef NOVA_DYNABOOK_PHOTO
        texte(st, u"Limite : avant le premier ExitBootServices, reprise comprise.\r\n");
#endif
    } else {
        texte(st, u"\r\nREFUS de cible. Hypothese non appliquee.\r\n");
    }
    texte(st, u"Garde DMA/IRQ et NVMe, exclusivite BAR et repos MAC/PHY inconnus.\r\n"
#ifdef NOVA_DYNABOOK_PHOTO
              u"Arret avant tout ExitBootServices. Aucun BSP ni pilote. Retour au parent.\r\n");
#else
              u"Aucun ExitBootServices, BSP ou pilote. Retour au firmware.\r\n");
#endif
}

// L'appelant EFI reste responsable. Aucun transfert, même sur concordance.
// Sans source de continuité, ne jamais appeler EBS, StartImage ou un pilote.
EFI_STATUS EFIAPI nova_prequalification(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
    if (!table((const void *)st, EFI_SYSTEM_TABLE_SIGNATURE, sizeof *st) ||
        !table((const void *)st->BootServices, EFI_BOOT_SERVICES_SIGNATURE, sizeof *st->BootServices) ||
        !st->ConOut || !st->ConOut->OutputString) return EFI_ABORTED;
    EFI_BOOT_SERVICES *bs = st->BootServices;
    if (st->ConOut->OutputString(st->ConOut,
#ifdef NOVA_DYNABOOK_PHOTO
            u"NovaOS v0.25 / LAB 5 / DYNABOOK A50-J 2.90 / I219-V13 / dynabook-remise-v1\r\n"))
#else
            u"\r\nNovaOS - DYNABOOK - diagnostic prive avant remise\r\n"))
#endif
        return EFI_ABORTED;
    struct image_pe pe;
    if (!bs->HandleProtocol || !selection(image, st, &pe)) {
        texte(st, u"Selection absente ou invalide. Retour sans remise.\r\n");
        return EFI_ABORTED;
    }
    struct cible c = {SERVICE, SERVICE, INCONNU};
    enum etape etape = AUCUNE;
    if (bs->LocateHandleBuffer && bs->GetMemoryMap && bs->AllocatePool && bs->FreePool)
        identite(bs, &c);
    struct plan plan;
    volatile uint8_t *octets = (volatile uint8_t *)&plan;
    for (size_t i = 0; i < sizeof plan; ++i) octets[i] = 0;
    if (c.produit == EXACT && c.bios == EXACT) c.pci = ethernet(st,&etape,&plan,pe);
    afficher(st,c,etape,&plan);
    return EFI_ABORTED;
}
