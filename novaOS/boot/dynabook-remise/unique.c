// SPDX-License-Identifier: MIT
// Diagnostic privé autonome. La politique de chargement reste celle du firmware.
#if !defined(NOVA_PE_UNIQUE) || NOVA_PE_UNIQUE != 1 || !defined(NOVA_DYNABOOK_PHOTO) || \
    defined(NOVA_APPEL_DYNABOOK_Q35) || defined(NOVA_TEST_BOOT) || \
    (defined(NOVA_ESSAI_DARWIN) && !defined(__APPLE__))
#error Edition autonome explicite uniquement
#endif
#ifndef NOVA_ESSAI_DARWIN
#include "prequalification.c"
#endif

static EFI_STATUS annoncer(EFI_SYSTEM_TABLE *st, CHAR16 *message) {
    return st->ConOut->OutputString(st->ConOut,message);
}
#include "manuel.h"

_Static_assert(NOVA_ETENDUE >= 4096 && NOVA_ETENDUE <= UINT32_MAX &&
               NOVA_ETENDUE % 4096 == 0, "SizeOfImage PE32+");

// Le lieur fixe la base et le point d'entrée de cette même application.
// Comparaison structurelle en mémoire, jamais un certificat de confiance.
static bool entete_chargee(struct image_pe pe, uintptr_t entree) {
    const uint8_t *p = (const void *)pe.adresse;
    if (le(p,2) != 0x5a4d || entree < pe.adresse || entree-pe.adresse >= pe.taille) return false;
    size_t n = le(p+60,4);
    if (n < 64 || n > pe.taille-264) return false;
    p += n;
    return le(p,4)==0x4550 && le(p+4,2)==0x8664 && le(p+20,2)==240 &&
        le(p+24,2)==523 && le(p+92,2)==10 && le(p+56,4)==4096 &&
        le(p+80,4)==pe.taille && le(p+40,4)==entree-pe.adresse;
}

static enum constat couvrir(EFI_BOOT_SERVICES *bs, struct image_pe pe, uintptr_t entree) {
    struct carte m = {0};
    struct bilan b = {0};
    void *p[3] = {0};
    UINTN n = 0;
    if (bs->GetMemoryMap(&n,NULL,&m.cle,&m.pas,&m.version) != EFI_BUFFER_TOO_SMALL)
        return SERVICE;
    if (!format(n,m.pas,m.version) || n > BUDGET-12*m.pas) return BORNE;
    n += 12*m.pas;
    enum constat r = SERVICE;
    if (!allouer_zone(bs,n,&p[0]) || !allouer_zone(bs,n,&p[1]) ||
        !allouer_zone(bs,n/sizeof(EFI_MEMORY_DESCRIPTOR)*sizeof *m.index,&p[2])) goto fin;
    for (size_t i = 0; i < n; ++i) {
        ((volatile uint8_t *)p[0])[i] = 0;
        ((volatile uint8_t *)p[1])[i] = 0;
    }
    m.descripteurs = p[0];
    m.index = p[2];
    r = obtenir_carte(bs,&m,n);
    if (r != EXACT || (r = indexer(&m,&b)) != EXACT) goto fin;
    r = BORNE;
    if (!lisible(&m,(void *)pe.adresse,pe.taille,PROGRAMME)) goto fin;
    for (size_t i = 0; i < m.nombre; ++i) {
        const uintptr_t *v = m.index[i].valeur;
        if (v[0] < pe.adresse+pe.taille && pe.adresse < v[1] && (v[2] & PERSISTANT))
            goto fin;
    }
    r = entete_chargee(pe,entree) ? carte_stable(bs,&m,p[1],n) : INVALIDE;
fin:
    for (unsigned i = 3; i; --i)
        if (p[i-1] && bs->FreePool(p[i-1])) r = SERVICE;
    return r;
}

// Emprunt local à l'invocation. Deux cartes stables par borne, avec
// allocations intermédiaires autorisées entre les deux bornes.
static enum constat courant(EFI_HANDLE image, EFI_SYSTEM_TABLE *st, struct image_pe pe,
                            uintptr_t entree, EFI_LOADED_IMAGE_PROTOCOL **premier) {
    EFI_GUID guid = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *li = NULL;
    if (st->BootServices->HandleProtocol(image,&guid,(void **)&li)) return SERVICE;
    if (!etendue(li,sizeof *li) || (uintptr_t)li % _Alignof(EFI_LOADED_IMAGE_PROTOCOL) ||
        li->Revision != EFI_LOADED_IMAGE_PROTOCOL_REVISION || li->SystemTable != st ||
        (*premier && li != *premier) || li->ImageCodeType != EfiLoaderCode ||
        li->ImageDataType != EfiLoaderData || (uintptr_t)li->ImageBase != pe.adresse ||
        li->ImageSize != pe.taille || pe.adresse % 4096 ||
        !etendue(li->ImageBase,pe.taille)) return INVALIDE;
    *premier = li;
    return couvrir(st->BootServices,pe,entree);
}

static EFI_STATUS application(EFI_HANDLE image, EFI_SYSTEM_TABLE *st,
                              uintptr_t base, uintptr_t entree) {
    if (!image || !table((const void *)st,EFI_SYSTEM_TABLE_SIGNATURE,sizeof *st) ||
        !table((const void *)st->BootServices,EFI_BOOT_SERVICES_SIGNATURE,sizeof *st->BootServices) ||
        !st->ConOut || !st->ConOut->OutputString || !st->ConOut->ClearScreen) return EFI_ABORTED;
    EFI_BOOT_SERVICES *bs = st->BootServices;
    SIMPLE_INPUT_INTERFACE *clavier = st->ConIn;
    struct format f;
    if (!bs->Stall || !inviter(st,&f,clavier) || !pret(st,&f,clavier)) return EFI_ABORTED;
    if (annoncer(st,u"NovaOS v0.25 / LAB 6 / DYNABOOK A50-J 2.90 / I219-V13 / PE unique "))
        return EFI_ABORTED;
    struct image_pe pe = {base,NOVA_ETENDUE};
    EFI_LOADED_IMAGE_PROTOCOL *premier = NULL;
    enum constat r = SERVICE;
    if (bs->HandleProtocol && bs->GetMemoryMap && bs->AllocatePool && bs->FreePool)
        r = courant(image,st,pe,entree,&premier);
    if (r != EXACT) {
        texte(st,u"\r\nREFUS image ou carte avant diagnostic : ");
        texte(st,motif(r));
        texte(st,u"\r\nAucun inventaire.\r\n");
    } else {
        nombre(st,pe.taille/4096);
        if (annoncer(st,u" pages\r\n")) return EFI_ABORTED;
        #include "diagnostiquer.inc"
        r = courant(image,st,pe,entree,&premier);
        if (r == EXACT) afficher(st,c,etape,&plan);
        else {
            texte(st,u"REFUS image ou carte au retour : ");
            texte(st,motif(r));
            texte(st,u"\r\nResultat invalide.\r\n");
        }
    }
    photo(st,&f);
    return EFI_ABORTED;
}

#ifndef NOVA_ESSAI_DARWIN
extern const uint8_t __ImageBase[];
EFI_STATUS EFIAPI nova_unique(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
    return application(image,st,(uintptr_t)__ImageBase,(uintptr_t)&nova_unique);
}
#endif
