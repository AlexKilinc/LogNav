# -*- coding: utf-8 -*-
"""Comparateur application <-> XML SIA pour la base aerodromes de LogNavAK.

Usage : python3 -I compare_aero.py <XML_SIA.xml> <index.html> [--json sortie.json]

Compare, pour chaque aerodrome present dans l'application ET au SIA, les
champs que l'application AFFICHE, dans ses deux tables :
  AERO        (carte et log)  : nom, altitude, jeu de pistes, longueur et
                                revetement par piste, frequences par service
  FR_AERO_MAP (fiche AIRAC)   : nom, statut, altitude, situation, type radio
                                et indicatif, nombre de pistes, jeu de pistes,
                                longueur / revetement / principale par piste,
                                frequences (et horaire HO/H24/HX) par type
Les pistes sont prises telles quelles (aucun filtre \\d{2}/\\d{2} : une piste
a sens unique comme « 32 » est une piste).

DEROGATION declaree (regle 1.2 du prompt) : LFOX A/A 119.055, le SIA publie
119.050 -- erreur AIRAC. Signalee a part, exclue du compte.
Hors comparaison (regle 1.3) : QFU, coordonnees, resistances, gestionnaires,
adresses ; altitudes de tour de piste (saisies a la main, regle 1.1).
"""
import sys, os, re, json, io, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sia_xml as sia

EXCLUS = {"PAR", "SRE", "UDF", "D-ATIS", "", None}   # jamais portes par l'appli
ORDRE_FM = ["ATIS", "SOL", "TWR", "APP", "AFIS", "A/A", "FIS", "VDF"]
DEROGATIONS = {("LFOX", "A/A", "119.055", "119.050")}


def lit_app(chemin):
    s = io.open(chemin, encoding="utf-8").read()
    dec = json.JSONDecoder()
    i = s.index("const FR_AERO_MAP=") + len("const FR_AERO_MAP=")
    j = s.index(";const AERO_POS=", i)
    brut = re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: "\\u00" + m.group(1), s[i:j])
    fm = json.loads(brut)
    i = s.index("const AERO=") + len("const AERO=")
    ae, _ = dec.raw_decode(s, i)
    return fm, {a[0]: a for a in ae}


def lit_sia(xml):
    brut = sia.charge(xml)
    vue = sia.vue_par_oaci(brut)
    # Services TWR/APP rattaches a une CTR (et non a l'AD) : rattaches a
    # l'aerodrome dont les autres services portent le meme indicatif de lieu,
    # s'il est unique (ex. « TWR MERIGNAC Tour » rattache a la CTR BORDEAUX).
    lieu = collections.defaultdict(set)
    for k, x in vue.items():
        for s_ in x["services"]:
            lieu[s_.get("IndicLieu")].add(k)
    fq = collections.defaultdict(list)
    for f in brut["Frequence"]:
        if f.get("Frequence"):
            fq[f.get("ref_Service")].append(f)
    rattaches = []
    for s_ in brut["Service"]:
        if s_.get("ref_Ad") or s_.get("Service") not in ("TWR", "APP"):
            continue
        cand = lieu.get(s_.get("IndicLieu"), set())
        if len(cand) == 1:
            k = next(iter(cand))
            s_["_oaci"], s_["_f"], s_["_ctr"] = k, fq.get(s_["pk"], []), True
            vue[k]["services"].append(s_)
            rattaches.append((k, s_["cles"][-1]))
    return vue, rattaches


def ind(s_):
    return ((s_.get("IndicLieu") or "") + " " + (s_.get("IndicService") or "")).strip()


def services_sia(x):
    """Services du terrain ; deux enregistrements de meme type et meme
    indicatif (ex. trois « FIS STRASBOURG Information ») sont reunis."""
    out = collections.OrderedDict()
    for s_ in x["services"]:
        if s_.get("Service") in EXCLUS or not s_["_f"]:
            continue
        g = out.setdefault((s_["Service"], ind(s_)),
                           {"t": s_["Service"], "ind": ind(s_), "f": [], "h": []})
        for f in s_["_f"]:
            if f["Frequence"] not in g["f"]:
                g["f"].append(f["Frequence"])
                g["h"].append(f.get("HorCode") or "")
    return list(out.values())


def type_fm(t, i):
    if t == "TWR" and (i.endswith(" Sol") or i.endswith(" Prévol")):
        return "SOL"
    return t


def attendu_tc_r(srv):
    """Type radio principal et indicatif de la fiche, d'apres les services."""
    for t, suff in (("TWR", " Tour"), ("AFIS", ""), ("A/A", "")):
        for s_ in srv:
            if s_["t"] == t and (not suff or s_["ind"].endswith(suff)):
                r = s_["ind"][:-2] if s_["ind"].endswith(" .") else s_["ind"]
                return t, r
    return "NIL", None


def situation(t):
    t = (t or "").replace("\\\\", " / ").replace("#", " / ")
    t = re.sub(r"\s*/\s*", " / ", t)
    return re.sub(r"\s+", " ", t).strip()


def parse_dp(dp):
    out = collections.OrderedDict()
    for seg in [x.strip() for x in (dp or "").split(" ; ") if x.strip()]:
        m = re.match(r"^(\S+?)(\*?) \((\d+)m, ([^)]*)\)$", seg)
        if not m:
            out[seg] = ("?", "?", "?")
            continue
        out[m.group(1)] = (m.group(2) == "*", m.group(3), m.group(4))
    return out


def parse_f(f):
    out = collections.defaultdict(list)
    for it in [x.strip() for x in (f or "").split(" ; ") if x.strip()]:
        t, reste = it.split(" ", 1)
        for v in reste.split(" / "):
            m = re.match(r"^(\S+)(?: \(([^)]*)\))?$", v.strip())
            out[t].append((m.group(1), m.group(2) or "") if m else (v, "?"))
    return out


def nom_carte(a):
    """Nom court de la carte : AdNomCarto, sauf terrain ferme (OFF) ou nom
    carto tronque a 30 caracteres par le SIA -> nom complet."""
    c, n = a.get("AdNomCarto") or "", a.get("AdNomComplet") or ""
    if a.get("AdStatut") == "OFF" or (len(c) >= 30 and n.startswith(c)):
        return n
    return c


def compare(xml, app):
    fm, ae = lit_app(app)
    vue, rattaches = lit_sia(xml)
    ecarts, derog = [], []

    def E(k, table, champ, va, vs):
        ecarts.append({"oaci": k, "table": table, "champ": champ,
                       "app": va, "sia": vs})

    for k in sorted(set(fm) | set(ae)):
        if k not in vue:
            continue
        x = vue[k]
        a = x["ad"]
        P = x["pistes"]
        srv = services_sia(x)
        alt = a.get("AdRefAltFt") or ""
        # ---------------- AERO
        if k in ae:
            r = ae[k]
            if r[1] != nom_carte(a):
                E(k, "AERO", "nom", r[1], nom_carte(a))
            if r[4] != int(float(alt or 0)):
                E(k, "AERO", "altitude", r[4], alt)
            app_p = {p[0]: p for p in r[5]}
            if set(app_p) != set(P):
                E(k, "AERO", "pistes", sorted(app_p), sorted(P))
            for d, p in app_p.items():
                if d in P:
                    if str(p[2]) != P[d].get("Longueur"):
                        E(k, "AERO", "longueur " + d, p[2], P[d].get("Longueur"))
                    rev = 0 if P[d].get("Revetement") == "non revêtue" else 1
                    if p[3] != rev:
                        E(k, "AERO", "revetement " + d, p[3], P[d].get("Revetement"))
            app_s = collections.OrderedDict(((g["t"], g["ind"]), g["f"])
                                            for g in (r[6] if len(r) > 6 else []))
            src_s = collections.OrderedDict(((g["t"], g["ind"]), g["f"]) for g in srv)
            for cle in list(app_s) + [c for c in src_s if c not in app_s]:
                va, vs = app_s.get(cle), src_s.get(cle)
                if va is not None and vs is not None and set(va) == set(vs):
                    continue          # l'ordre des frequences n'est pas compare
                if (va and vs and len(va) == len(vs) and
                        all(p == q or (k, cle[0], p, q) in DEROGATIONS
                            for p, q in zip(va, vs))):
                    derog.append({"oaci": k, "table": "AERO", "service": " ".join(cle),
                                  "app": va, "sia": vs})
                    continue
                E(k, "AERO", "frequence " + cle[0] + " " + cle[1], va, vs)
        # ---------------- FR_AERO_MAP
        if k in fm:
            f = fm[k]
            if f.get("n") != a.get("AdNomComplet"):
                E(k, "FICHE", "nom", f.get("n"), a.get("AdNomComplet"))
            if f.get("s") != a.get("AdStatut"):
                E(k, "FICHE", "statut", f.get("s"), a.get("AdStatut"))
            if (f.get("e") or "") != alt:
                E(k, "FICHE", "altitude", f.get("e"), alt)
            if situation(f.get("c")) != situation(a.get("AdSituation")):
                E(k, "FICHE", "situation", f.get("c"), a.get("AdSituation"))
            tc, rr = attendu_tc_r(srv)
            if (f.get("tc"), f.get("r")) != (tc, rr):
                E(k, "FICHE", "radio", [f.get("tc"), f.get("r")], [tc, rr])
            if f.get("np") != str(len(P)):
                E(k, "FICHE", "nb pistes", f.get("np"), str(len(P)))
            dp = parse_dp(f.get("dp"))
            if set(dp) != set(P):
                E(k, "FICHE", "pistes", sorted(dp), sorted(P))
            for d, (pr, L, rv) in dp.items():
                if d in P:
                    s_ = P[d]
                    if L != s_.get("Longueur"):
                        E(k, "FICHE", "longueur " + d, L, s_.get("Longueur"))
                    if rv != (s_.get("Revetement") or ""):
                        E(k, "FICHE", "revetement " + d, rv, s_.get("Revetement"))
                    if pr != (s_.get("Principale") == "oui"):
                        E(k, "FICHE", "principale " + d, pr, s_.get("Principale"))
            app_f = parse_f(f.get("f"))
            src_f = collections.defaultdict(list)
            for g in srv:
                for v_, h in zip(g["f"], g["h"]):
                    src_f[type_fm(g["t"], g["ind"])].append((v_, h))
            for t in sorted(set(app_f) | set(src_f)):
                va, vs = sorted(set(app_f.get(t, []))), sorted(set(src_f.get(t, [])))
                if va == vs:
                    continue
                d1 = [p for p in va if p not in vs]
                d2 = [q for q in vs if q not in va]
                if (d1 and len(d1) == len(d2) and
                        all((k, t, p[0], q[0]) in DEROGATIONS and p[1] == q[1]
                            for p, q in zip(d1, d2))):
                    derog.append({"oaci": k, "table": "FICHE", "service": t,
                                  "app": d1, "sia": d2})
                    continue
                E(k, "FICHE", "frequence " + t, app_f.get(t), src_f.get(t))
    hors = {"app_absents_sia": sorted(k for k in set(fm) | set(ae) if k not in vue),
            "rattaches_ctr": rattaches}
    return ecarts, derog, hors


if __name__ == "__main__":
    xml, app = sys.argv[1], sys.argv[2]
    ecarts, derog, hors = compare(xml, app)
    par = collections.OrderedDict()
    for e in ecarts:
        par.setdefault(e["oaci"], []).append(e)
    for k, l in par.items():
        print(k)
        for e in l:
            print("   %-5s %-28s app=%s  sia=%s" % (e["table"], e["champ"],
                  json.dumps(e["app"], ensure_ascii=False),
                  json.dumps(e["sia"], ensure_ascii=False)))
    print("\nDEROGATIONS declarees (hors compte) :")
    for d in derog:
        print("   %s %-5s %-12s app=%s sia=%s" % (d["oaci"], d["table"], d["service"],
              json.dumps(d["app"], ensure_ascii=False), json.dumps(d["sia"], ensure_ascii=False)))
    print("\nAbsents du SIA, conserves : %s" % ", ".join(hors["app_absents_sia"]))
    print("Services rattaches a une CTR, ramenes a leur terrain : %s" %
          ", ".join("%s %s" % r for r in hors["rattaches_ctr"]))
    print("\nECARTS : %d sur %d aerodromes" % (len(ecarts), len(par)))
    if "--json" in sys.argv:
        io.open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8").write(
            json.dumps({"ecarts": ecarts, "derog": derog, "hors": hors},
                       ensure_ascii=False, indent=1))
