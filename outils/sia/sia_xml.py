# -*- coding: utf-8 -*-
"""Lecteur du XML SIA (bibliotheque standard seule), d'apres le prompt
   « Mise a jour AIRAC directement depuis le zip du SIA ». Les trois pieges
   du format y sont traites : balise enregistrement/reference, clear() sur
   l'enregistrement seul, designateurs dans l'attribut lk."""
import re, xml.etree.ElementTree as ET

ENREGISTREMENTS = ("Ad", "Rwy", "Service", "Frequence")


def charge(chemin_xml):
    out = {t: [] for t in ENREGISTREMENTS}
    for _, el in ET.iterparse(chemin_xml, events=("end",)):
        if el.tag in ENREGISTREMENTS and len(el):          # piege 1
            d = {"pk": el.get("pk"),
                 "cles": re.findall(r"\[([^\]]*)\]", el.get("lk") or "")}  # piege 3
            for c in el:
                if c.get("pk"):
                    d["ref_" + c.tag] = c.get("pk")
                if not len(c):
                    d[c.tag] = (c.text or "").strip()
            out[el.tag].append(d)
            el.clear()                                     # piege 2
    return out


def vue_par_oaci(brut):
    oaci = {a["pk"]: a["cles"][0] + a["cles"][1]
            for a in brut["Ad"] if len(a["cles"]) >= 2}
    vue = {}
    for a in brut["Ad"]:
        k = oaci.get(a["pk"])
        if k:
            vue[k] = {"ad": a, "pistes": {}, "services": [], "freq": []}
    for r in brut["Rwy"]:
        k = oaci.get(r.get("ref_Ad"))
        if k and len(r["cles"]) >= 3:
            vue[k]["pistes"][r["cles"][2]] = r
    services = {}
    for s in brut["Service"]:
        k = oaci.get(s.get("ref_Ad"))
        if k and len(s["cles"]) >= 3:
            s["_oaci"] = k
            s["_f"] = []
            services[s["pk"]] = s
            vue[k]["services"].append(s)
    for f in brut["Frequence"]:
        s = services.get(f.get("ref_Service"))
        if s is not None and f.get("Frequence"):
            s["_f"].append(f)
            vue[s["_oaci"]]["freq"].append(f)
    return vue
