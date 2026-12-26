# -*- coding: utf-8 -*-
"""Applique a index.html les ecarts trouves par compare_aero.py (cycle du XML).

Usage : python3 -I maj_aero.py <XML_SIA.xml> <index.html entree> <index.html sortie>

Seuls les enregistrements des terrains en ecart sont reecrits, chacun par
remplacement de SON texte exact, verifie unique dans le fichier. Ne sont
jamais touches : LFOX (derogation 119.055), les champs « tdp » (tour de
piste saisi a la main), les coordonnees, les QFU des pistes existantes.
"""
import sys, os, io, re, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_aero as C

xml, src, dst = sys.argv[1:4]
s = io.open(src, encoding="utf-8").read()
ecarts, derog, hors = C.compare(xml, src)
vue, _ = C.lit_sia(xml)
fm, ae = C.lit_app(src)
par = collections.OrderedDict()
for e in ecarts:
    par.setdefault(e["oaci"], set()).add((e["table"], e["champ"].split(" ")[0]))
assert "LFOX" not in par, "LFOX ne doit jamais etre reecrit"


def js_str(t):
    """Chaine JS dans le style du fichier : \\xNN pour Latin-1, \\uNNNN au-dela."""
    o = ['"']
    for ch in t:
        c = ord(ch)
        if ch == '"': o.append('\\"')
        elif ch == "\\": o.append("\\\\")
        elif c < 0x20: o.append("\\u%04x" % c)
        elif c < 0x80: o.append(ch)
        elif c < 0x100: o.append("\\x%02X" % c)
        else: o.append("\\u%04x" % c)
    return "".join(o) + '"'


def js_obj(d):
    return "{" + ",".join(js_str(k) + ":" + js_str(v) for k, v in d.items()) + "}"


def remplace_unique(ancien, neuf, quoi):
    global s
    n = s.count(ancien)
    assert n == 1, "%s : %d occurrence(s)" % (quoi, n)
    s = s.replace(ancien, neuf)


def qfu(p, d):
    og = p.get("OrientationGeo")
    if og:
        return int(round(float(og))) % 180
    return (int(re.match(r"\d+", d).group()) * 10) % 180


def rev_txt(p):
    return p.get("Revetement") or ""


recap = collections.OrderedDict()
for k, quoi in par.items():
    x = vue[k]; a = x["ad"]; P = x["pistes"]
    srv = C.services_sia(x)
    lignes = recap.setdefault(k, [])
    # ======================================================= AERO
    if k in ae and any(t == "AERO" for t, _ in quoi):
        r = json.loads(json.dumps(ae[k]))
        ancien = json.dumps(ae[k], ensure_ascii=False, separators=(",", ":"))
        if ("AERO", "nom") in quoi:
            lignes.append("nom carte %s -> %s" % (r[1], C.nom_carte(a)))
            r[1] = C.nom_carte(a)
        if {("AERO", "pistes"), ("AERO", "longueur"), ("AERO", "revetement")} & quoi:
            app_p = [p for p in r[5]]
            garde = [p for p in app_p if p[0] in P]
            if not garde:          # renumerotation complete : ordre du SIA
                garde = []
            nouv = []
            for p in garde:
                q = P[p[0]]
                nouv.append([p[0], p[1], int(q["Longueur"]),
                             0 if q.get("Revetement") == "non revêtue" else 1])
            for d, q in P.items():
                if d not in {p[0] for p in garde}:
                    nouv.append([d, qfu(q, d), int(q["Longueur"]),
                                 0 if q.get("Revetement") == "non revêtue" else 1])
            avant = ", ".join("%s %sm" % (p[0], p[2]) for p in app_p) or "aucune"
            apres = ", ".join("%s %sm" % (p[0], p[2]) for p in nouv)
            lignes.append("pistes (carte) : %s -> %s" % (avant, apres))
            r[5] = nouv
        if ("AERO", "frequence") in quoi:
            app_s = r[6] if len(r) > 6 else []
            src_s = collections.OrderedDict(((g["t"], g["ind"]), g["f"]) for g in srv)
            nouv = []
            for g in app_s:
                cle = (g["t"], g["ind"])
                if cle not in src_s:
                    lignes.append("carte : %s %s retire (%s)" % (g["t"], g["ind"], ", ".join(g["f"])))
                    continue
                if set(g["f"]) != set(src_s[cle]):
                    lignes.append("carte : %s %s %s -> %s" % (g["t"], g["ind"], ", ".join(g["f"]), ", ".join(src_s[cle])))
                    g = {"t": g["t"], "ind": g["ind"], "f": list(src_s[cle])}
                nouv.append(g)
            vus = {(g["t"], g["ind"]) for g in app_s}
            for cle, f in src_s.items():
                if cle not in vus:
                    lignes.append("carte : %s %s ajoute (%s)" % (cle[0], cle[1], ", ".join(f)))
                    nouv.append({"t": cle[0], "ind": cle[1], "f": list(f)})
            if len(r) > 6:
                r[6] = nouv
            elif nouv:
                r.append(nouv)
        neuf = json.dumps(r, ensure_ascii=False, separators=(",", ":"))
        remplace_unique(ancien, neuf, k + " AERO")
    # ======================================================= FR_AERO_MAP
    if k in fm and any(t == "FICHE" for t, _ in quoi):
        f = collections.OrderedDict(fm[k])
        ancien = js_str(k) + ":" + js_obj(fm[k])
        if ("FICHE", "situation") in quoi:
            neuf_c = C.situation(a.get("AdSituation"))
            lignes.append("situation : %s -> %s" % (f.get("c") or "(absente)", neuf_c))
            if "c" in f:
                f["c"] = neuf_c
            else:   # insere apres « f » (ordre des cles du fichier), avant « tdp »
                g = collections.OrderedDict()
                for kk, vv in f.items():
                    if kk == "tdp": g["c"] = neuf_c
                    g[kk] = vv
                if "c" not in g: g["c"] = neuf_c
                f = g
        if {("FICHE", "pistes"), ("FICHE", "nb"), ("FICHE", "longueur"),
                ("FICHE", "revetement"), ("FICHE", "principale")} & quoi:
            dp = C.parse_dp(f.get("dp"))
            garde = [d for d in dp if d in P]
            ordre = garde + [d for d in P if d not in garde]
            segs = ["%s%s (%sm, %s)" % (d, "*" if P[d].get("Principale") == "oui" else "",
                                        P[d]["Longueur"], rev_txt(P[d])) for d in ordre]
            lignes.append("pistes (fiche) : %s -> %s" % (f.get("dp"), " ; ".join(segs)))
            f["dp"] = " ; ".join(segs)
            f["np"] = str(len(P))
        if ("FICHE", "frequence") in quoi:
            grp = collections.OrderedDict()
            for it in [y.strip() for y in (f.get("f") or "").split(" ; ") if y.strip()]:
                grp[it.split(" ", 1)[0]] = it
            app_f = C.parse_f(f.get("f"))
            src_f = collections.OrderedDict()
            for g in srv:
                L = src_f.setdefault(C.type_fm(g["t"], g["ind"]), [])
                for v_, h in zip(g["f"], g["h"]):
                    if (v_, h) not in L: L.append((v_, h))
            out = []
            for t in C.ORDRE_FM + [t for t in list(grp) + list(src_f) if t not in C.ORDRE_FM]:
                if t in [o.split(" ", 1)[0] for o in out]:
                    continue
                if t in src_f and t in grp and set(app_f[t]) == set(src_f[t]):
                    out.append(grp[t]); continue
                if t in src_f:
                    txt = t + " " + " / ".join("%s (%s)" % p for p in src_f[t])
                    lignes.append("fiche : %s -> %s" % (grp.get(t, "(absent)"), txt))
                    out.append(txt)
                elif t in grp:
                    lignes.append("fiche : %s retire" % grp[t])
            # les groupes deja presents gardent leur place ; un groupe nouveau
            # prend la sienne dans l'ordre canonique ATIS SOL TWR APP AFIS A/A FIS VDF
            f["f"] = " ; ".join(out)
        assert f.get("tdp") == fm[k].get("tdp"), k + " : tdp touche"
        remplace_unique(ancien, js_str(k) + ":" + js_obj(f), k + " FICHE")

io.open(dst, "w", encoding="utf-8").write(s)
for k, l in recap.items():
    print(k, "—", (vue[k]["ad"].get("AdNomComplet") or ""))
    for x in l:
        print("    " + x)
print("\n%d terrains reecrits" % len(recap))
