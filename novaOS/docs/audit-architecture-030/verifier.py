# SPDX-License-Identifier: MIT
"""Relire localement les objets cités et la matrice. Aucun accès distant."""
from graphlib import TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPOS = HERE.parents[3]
ENV = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="file")


def check(ok, cause):
    if not ok:
        raise ValueError(cause)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", REPOS/repo, *args], env=ENV)


def matrix(suffix, anchors):
    text = (HERE/("matrice"+suffix+".md")).read_text()
    rows = {}
    for line in text.splitlines():
        if line.startswith("| ["):
            name, *fields = line.split("|")[1:-1]
            key = name.split("]")[0][2:]
            check(key not in rows and f"](#{key.lower()})" in name, key)
            check(len(fields)==6 and text.count("\n## "+key+"\n")==1, key)
            rows[key] = fields
    edges = {k:set(v[0].strip().split(", ")) - {"-"} for k,v in rows.items()}
    check(set(TopologicalSorter(edges).static_order()) == set(rows), "graphe")
    links = re.findall(r"\]\((https://github.com/NovaOS-Foundation/[^)]+)\)",text)
    check(set(links)==anchors, "ancres")
    return rows,links


def main():
    data = json.loads((HERE/"sources.json").read_text())
    anchors = set()
    for repo,d in data.items():
        rev = d["commit"]
        check(git(repo,"rev-parse",rev+"^{tree}").decode().strip()==d["tree"],repo)
        for path,ref in d["paths"].items():
            raw = git(repo,"show",rev+":"+path)
            check(sha256(raw).hexdigest()==ref["sha256"],path)
            lines = raw.decode().splitlines()
            for n,line in ref["lines"].items():
                check(int(n)>0 and lines[int(n)-1]==line,path)
                anchors.add(f"https://github.com/NovaOS-Foundation/{repo}/blob/{rev}/{path}#L{n}")
    fr = matrix("",anchors)
    check(fr==matrix(".en",anchors),"FR/EN")
    if len(sys.argv)==2:
        receipt = json.loads(Path(sys.argv[1]).read_text())
        check(receipt.pop("novaOS")==data["NovaOS"]["commit"],"NovaOS")
        check(len(receipt)==9,"verrous")
        for key,r in receipt.items():
            repo = "NovaCoreUtils" if key=="coreutils" else "N"+key[1:]
            rev = data[repo]["commit"]
            check(r["commit"] == rev, repo)
            # Le reçu ordinaire CoreUtils épingle uniquement son sous-arbre projeté.
            tree = (git(repo,"rev-parse",rev+":components/coreutils").decode().strip()
                    if key=="coreutils" else data[repo]["tree"])
            check(r["tree"] == tree,repo)
        print("9 verrous du reçu mesuré")
    print(len(data),"révisions",len(anchors),"ancres",len(fr[0]),"domaines")


if __name__=="__main__":
    main()
