// SPDX-License-Identifier: MIT
// Appelant de laboratoire. L'unique PE admis est incorporé lors de la
// construction après vérification de son empreinte complète. Aucun chemin
// de fichier, aucune option de l'appelant ne sélectionne une autre image.
#include <stddef.h>
#include <stdint.h>
#include <efi.h>

#if !defined(NOVA_APPEL_DYNABOOK_Q35) || NOVA_APPEL_DYNABOOK_Q35 != 1
#error Selection explicite du laboratoire obligatoire
#endif
#include "diagnostic.inc"

static CHAR16 option[] = u"dynabook-remise-v1";
_Static_assert(sizeof option == 38, "Selection UTF-16 avec terminaison");

static EFI_STATUS annoncer(EFI_SYSTEM_TABLE *st, CHAR16 *message) {
    return st->ConOut->OutputString(st->ConOut, message);
}

// La signature de la table et la présence des services sont nécessaires.
// Le diagnostic vérifie également les CRC des tables avant son inventaire.
EFI_STATUS EFIAPI nova_appel(EFI_HANDLE parent, EFI_SYSTEM_TABLE *st) {
    if (!parent || !st || st->Hdr.Signature != EFI_SYSTEM_TABLE_SIGNATURE ||
        st->Hdr.HeaderSize != sizeof *st || !st->ConOut || !st->ConOut->OutputString ||
        !st->ConOut->ClearScreen || !st->BootServices) return EFI_ABORTED;
    EFI_BOOT_SERVICES *bs = st->BootServices;
    if (bs->Hdr.Signature != EFI_BOOT_SERVICES_SIGNATURE || bs->Hdr.HeaderSize != sizeof *bs ||
        !bs->CalculateCrc32 || !bs->LoadImage || !bs->HandleProtocol ||
        !bs->UnloadImage || !bs->StartImage || !bs->Stall) return EFI_ABORTED;

    if (st->ConOut->ClearScreen(st->ConOut) ||
        annoncer(st, u"NovaOS / LAB Q35 / prediagnostic prive\r\n")) return EFI_ABORTED;
    // Détection de corruption en mémoire. Le CRC ne donne aucune autorité.
    UINT32 crc = 0;
    if (bs->CalculateCrc32((void *)diagnostic,sizeof diagnostic,&crc) || crc != CRC_ATTENDU) {
        annoncer(st,u"REFUS / integrite du PE\r\n");
        return EFI_ABORTED;
    }
    EFI_HANDLE enfant = NULL;
    EFI_STATUS s = bs->LoadImage(0,parent,NULL,(void *)diagnostic,sizeof diagnostic,&enfant);
    if (s || !enfant || enfant == parent) {
        // La politique de sécurité peut avoir alloué une image non exécutable.
        if (s == EFI_SECURITY_VIOLATION && enfant && enfant != parent && bs->UnloadImage(enfant))
            annoncer(st,u"REFUS / dechargement\r\n");
        annoncer(st,u"REFUS / chargement\r\n");
        return EFI_ABORTED;
    }
    EFI_GUID guid = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *li = NULL;
    if (bs->HandleProtocol(enfant,&guid,(void **)&li) || !li ||
        li->Revision != EFI_LOADED_IMAGE_PROTOCOL_REVISION || li->ParentHandle != parent ||
        li->SystemTable != st || !li->ImageBase || li->ImageSize != TAILLE_CHARGEE ||
        li->LoadOptions || li->LoadOptionsSize ||
        annoncer(st,u"Selection : dynabook-remise-v1 / PE integre\r\n")) {
        if (bs->UnloadImage(enfant)) annoncer(st,u"REFUS / dechargement\r\n");
        annoncer(st,u"REFUS / identite du chargeur ou options\r\n");
        return EFI_ABORTED;
    }
    li->LoadOptions = option;
    li->LoadOptionsSize = sizeof option;
    // L'application appelée est déchargée par EFI au retour. Ni son handle
    // ni son protocole ne sont réutilisés. Aucun tampon ExitData demandé.
    UINTN taille = 0;
    s = bs->StartImage(enfant,&taille,NULL);
    if (s != EFI_ABORTED) {
        annoncer(st,u"REFUS / retour EFI inattendu\r\n");
        return EFI_ABORTED;
    }
    if (annoncer(st,u"\r\nRetour au laboratoire : EFI_ABORTED\r\n"
                    u"Photo : 15 secondes. Puis retour au firmware.\r\n")) return EFI_ABORTED;
    // Un seul délai demandé. Le watchdog reste sous responsabilité EFI.
    if (bs->Stall(15000000)) {
        annoncer(st,u"Delai interrompu / retour au firmware\r\n");
        return EFI_ABORTED;
    }
    annoncer(st,u"Fin du delai / retour au firmware\r\n");
    return EFI_ABORTED;
}
