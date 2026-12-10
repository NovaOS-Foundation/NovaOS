# SPDX-License-Identifier: MIT
"""Contrôle local par défaut. --heads demande la lecture des branches GitHub."""
import argparse
import os
import subprocess
import sys

FOUNDATION = (
    "NovaOS NovaKernel NovaDrivers NovaSDK NovaFS NovaCoreUtils NovaShell NovaNet "
    "NovaAuth NovaKeyStore NovaCompatPOSIX NovaCompatDarwin NovaCompatWin32 "
    "NovaToolchain NovaUI NovaWM NovaGPU .github"
).split()
DEPOTS = ("NaviStorm/NovaOS", *("NovaOS-Foundation/" + n for n in FOUNDATION))


class Refus(RuntimeError):
    pass


def environnement():
    env = os.environ.copy()
    # Git 2.56.1 teste la présence, même pour la chaîne vide, 0 ou false.
    if "GIT_SSL_NO_VERIFY" in env:
        raise Refus("GIT_SSL_NO_VERIFY présente. La retirer avant toute opération.")
    if any(k.startswith("GIT_TRACE") or k == "GIT_CURL_VERBOSE" for k in env):
        raise Refus("Trace Git ou HTTP active.")
    if "GIT_ALLOW_PROTOCOL" in env and "https" not in env["GIT_ALLOW_PROTOCOL"].split(":"):
        raise Refus("HTTPS interdit dans cet environnement.")
    env.update(GIT_ALLOW_PROTOCOL="https", GIT_TERMINAL_PROMPT="0")
    return env


def lire(args, env, facultatif=False):
    # Ne jamais réimprimer une URL réécrite, un diagnostic de transport ou un en-tête.
    r = subprocess.run(["git", *args], env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    if facultatif and r.returncode == 1 and not r.stdout:
        return None
    if r.returncode:
        raise Refus("Échec du contrôle Git ou de la lecture distante.")
    return r.stdout


def options(url):
    return ["-c", "http.sslVerify=true", "-c", "http.followRedirects=false",
            "-c", f"http.{url}.sslVerify=true", "-c", f"http.{url}.followRedirects=false"]


def preparer(depot):
    if depot not in DEPOTS:
        raise Refus("Destination hors périmètre.")
    url = f"https://github.com/{depot}.git"
    env = environnement()
    if lire(["ls-remote", "--get-url", url], env) != (url + "\n").encode():
        raise Refus("Réécriture de la destination.")
    tls = ["config", "--type=bool", "--get-urlmatch", "http.sslVerify", url]
    if lire(tls, env, facultatif=True) not in (None, b"true\n"):
        raise Refus("Vérification TLS désactivée dans la configuration applicable.")
    opts = options(url)
    if lire([*opts, *tls], env) != b"true\n" or lire(
        [*opts, "config", "--get-urlmatch", "http.followRedirects", url], env
    ) != b"false\n":
        raise Refus("Politique HTTPS effective incorrecte.")
    return [*opts, "ls-remote", "--heads", url], env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("depot", choices=DEPOTS)
    parser.add_argument("--heads", action="store_true")
    args = parser.parse_args()
    try:
        commande, env = preparer(args.depot)
        if args.heads:
            sys.stdout.buffer.write(lire(commande, env))
        else:
            print("Contrôle local conforme. Aucune connexion.")
    except (OSError, Refus) as e:
        parser.exit(1, f"STOP {e if isinstance(e, Refus) else 'Git indisponible'}\n")


if __name__ == "__main__":
    main()
