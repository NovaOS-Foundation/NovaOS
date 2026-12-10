# SPDX-License-Identifier: MIT
"""Oracle fil indépendant du Rust. Adresses et valeurs imposées par le banc."""
from ipaddress import ip_address
from struct import pack, iter_unpack

A, B = bytes.fromhex("525400123456"), bytes.fromhex("024e56000001")
a, b, x, y, ll, srv, multi, ns = (
    ip_address(s).packed for s in ("192.0.2.1", "192.0.2.2", "2001:db8:1::1",
    "2001:db8:1::2", "fe80::5054:ff:fe12:3456", "fe80::2", "ff02::1:2", "ff02::1:ff00:2"))


def mot(n):
    return pack("!H", n)


def somme(data):
    n = sum(v for v, in iter_unpack("!H", data + bytes(len(data) % 2)))
    while n >> 16:
        n = (n & 65535) + (n >> 16)
    return mot(n ^ 65535)


def ip(src, dst, proto, corps, retour, mac=None, saut=64):
    v6 = len(src) == 16
    pseudo = src + dst + mot(proto) + mot(len(corps)) if proto != 1 else b""
    pos = {1: 2, 58: 2, 17: 6, 6: 16}[proto]
    crc = somme(pseudo + corps)
    if proto == 17 and crc == bytes(2):
        crc = b"\xff\xff"
    corps = corps[:pos] + crc + corps[pos+2:]
    if v6:
        hdr = b"\x60\0\0\0" + mot(len(corps)) + bytes([proto, saut]) + src + dst
    else:
        hdr = (b"\x45\0" + mot(len(corps)+20) + mot(int(proto == 1)) + b"\x40\0"
               + bytes([saut, proto]) + bytes(2) + src + dst)
        hdr = hdr[:10] + somme(hdr) + hdr[12:]
    eth = (A+B if retour else (mac or B)+A) + mot(0x86dd if v6 else 0x800)
    return int(retour), (eth + hdr + corps).ljust(60, b"\0")


def udp(src, dst, port, serveur, data, retour, mac=None):
    return ip(src, dst, 17, pack("!HHHH", port, serveur, len(data)+8, 0)+data, retour, mac)


def option(k, v):
    return mot(k) + mot(len(v)) + v


def dhcp(v6):
    for requete in (0, 1):
        if v6:
            xid = bytes([1, 2, 3+requete])
            client = option(1, mot(3)+mot(1)+A)
            serveur = option(2, bytes.fromhex("00020000002a01"))
            ia = pack("!III", 1, 0, 0)
            if requete:
                ia += option(5, x+bytes(8))
            demande = (bytes([1+2*requete])+xid+client+serveur*requete+option(8, bytes(2))
                       + option(3, ia)+option(25, pack("!III", 2, 0, 0))*(1-requete)+option(6, mot(23)))
            offre = (bytes([7 if requete else 2])+xid+client+serveur+
                     option(3, pack("!III", 1, 5, 8)+option(5, x+pack("!II", 10, 20)))+option(23, y))
            yield udp(ll, multi, 546, 547, demande, False, bytes.fromhex("333300010002"))
            yield udp(srv, ll, 547, 546, offre, True)
        else:
            def boot(op):
                return (bytes([op, 1, 6, 0])+pack("!IHH", 0x10203, 0, 32768 if op == 1 else 0)
                        + bytes(4)+(a if op == 2 else bytes(4))+bytes(8)+A+bytes(202)
                        + bytes.fromhex("63825363"))
            demande = (boot(1)+bytes([53, 1, 1+2*requete, 61, 7, 1])+A+
                       (bytes([50, 4])+a+bytes([54, 4])+b)*requete+
                       bytes.fromhex("3707010306333a3b79ff")).ljust(300, b"\0")
            offre = (boot(2)+bytes([53, 1, 5 if requete else 2, 54, 4])+b+
                     bytes.fromhex("0104fffffff83304000000140304c00002030604")+b+b"\xff")
            yield udp(bytes(4), b"\xff"*4, 68, 67, demande, False, b"\xff"*6)
            yield udp(b, a, 67, 68, offre, True)


def dialogue():
    for v6, l, r in ((False, a, b), (True, x, y)):
        yield from dhcp(v6)
        typ = mot(28 if v6 else 1)+mot(1)
        question = b"\x04nova\x04test\0"+typ
        yield udp(l, r, 49168, 53, pack("!6H", 456, 256, 1, 0, 0, 0)+question, False)
        yield udp(r, l, 53, 49168, pack("!6H", 456, 0x8180, 1, 1, 0, 0)+question+
                  mot(0xc00c)+typ+pack("!IH", 60, len(r))+r, True)
        if v6:
            yield ip(x, ns, 58, bytes([135])+bytes(7)+y+b"\1\1"+A, False, bytes.fromhex("3333ff000002"), 255)
            yield ip(y, x, 58, bytes([136])+bytes(3)+pack("!I", 0x60000000)+y+b"\2\1"+B, True, saut=255)
        else:
            arp = bytes.fromhex("0806000108000604")
            yield 0, b"\xff"*6+A+arp+mot(1)+A+a+bytes(6)+b+bytes(18)
            yield 1, A+B+arp+mot(2)+B+b+A+a+bytes(18)
        for rx, code in enumerate((128, 129) if v6 else (8, 0)):
            yield ip(r if rx else l, l if rx else r, 58 if v6 else 1,
                     bytes([code])+bytes(3)+mot(42)+mot(1)+b"nova-icmp", rx)
        yield udp(l, r, 42001, 43000, b"perte", False)
        yield udp(l, r, 42001, 43000, b"reprise", False)
        yield udp(r, l, 43000, 42001, b"reprise", True)
        # SYN perdu au pair, répétition, données sur le troisième segment de la poignée de main.
        for rx, seq, ack, flags in ((0,100,0,2),(0,100,0,2),(1,900,101,18),(0,101,901,16),
                                    (1,901,112,16),(0,112,912,17),(1,912,113,17),(0,113,913,16)):
            syn = bool(flags & 2)
            ports = (43100,42101) if rx else (42101,43100)
            segment = pack("!HHIIHHHH", *ports, seq, ack, ((6 if syn else 5)<<12)|flags, 512, 0, 0)
            if syn:
                segment += mot(516)+mot(1440 if v6 else 1460)
            if seq in (101,901):
                segment += b"novanet-tcp"
            yield ip(r if rx else l, l if rx else r, 6, segment, rx)
    for n in (16,256):
        yield udp(a,b,42001,43000,b"Z"*n,False)
        yield udp(b,a,43000,42001,b"Z"*n,True)
