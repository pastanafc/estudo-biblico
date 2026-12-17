"""Converte as páginas compiladas do Planalto em JSON artigo por artigo.
Uso: python3 -I parse.py <pasta_htm> <pasta_saida>
Remove o texto tachado (redação revogada) e mantém as notas de alteração."""
import json, re, sys, os, hashlib
from bs4 import BeautifulSoup

LEIS = {
 "cp":  ("Código Penal", "Decreto-Lei nº 2.848, de 7 de dezembro de 1940", "decreto-lei/del2848compilado.htm"),
 "cpp": ("Código de Processo Penal", "Decreto-Lei nº 3.689, de 3 de outubro de 1941", "decreto-lei/del3689compilado.htm"),
 "lep": ("Lei de Execução Penal", "Lei nº 7.210, de 11 de julho de 1984", "leis/l7210.htm"),
 "jecrim": ("Juizados Especiais (JECRIM)", "Lei nº 9.099, de 26 de setembro de 1995", "leis/l9099.htm"),
 "drogas": ("Lei de Drogas", "Lei nº 11.343, de 23 de agosto de 2006", "_ato2004-2006/2006/lei/l11343.htm"),
 "hediondos": ("Crimes Hediondos", "Lei nº 8.072, de 25 de julho de 1990", "leis/l8072.htm"),
 "mariapenha": ("Lei Maria da Penha", "Lei nº 11.340, de 7 de agosto de 2006", "_ato2004-2006/2006/lei/l11340.htm"),
 "desarmamento": ("Estatuto do Desarmamento", "Lei nº 10.826, de 22 de dezembro de 2003", "leis/2003/l10.826.htm"),
 "orcrim": ("Organizações Criminosas", "Lei nº 12.850, de 2 de agosto de 2013", "_ato2011-2014/2013/lei/l12850.htm"),
 "lavagem": ("Lavagem de Dinheiro", "Lei nº 9.613, de 3 de março de 1998", "leis/l9613.htm"),
 "abuso": ("Abuso de Autoridade", "Lei nº 13.869, de 5 de setembro de 2019", "_ato2019-2022/2019/lei/l13869.htm"),
 "intercept": ("Interceptação Telefônica", "Lei nº 9.296, de 24 de julho de 1996", "leis/l9296.htm"),
 "ctb": ("Crimes de Trânsito (CTB)", "Lei nº 9.503, de 23 de setembro de 1997 — arts. 291 a 312-B", "leis/l9503compilado.htm"),
 "tortura": ("Lei de Tortura", "Lei nº 9.455, de 7 de abril de 1997", "leis/l9455.htm"),
 "ambiental": ("Crimes Ambientais", "Lei nº 9.605, de 12 de fevereiro de 1998", "leis/l9605.htm"),
 "contrav": ("Contravenções Penais", "Decreto-Lei nº 3.688, de 3 de outubro de 1941", "decreto-lei/del3688.htm"),
}
GRUPO = {"cp":"Códigos e leis gerais","cpp":"Códigos e leis gerais","lep":"Códigos e leis gerais","jecrim":"Códigos e leis gerais"}

ART = re.compile(r"^Art\.?\s*(\d+(?:\.\d+)?)\s*(?:[º°o]|\.º)?(-[A-Z]{1,2})?(?![A-Za-zÀ-ú])")
HEAD = re.compile(r"^(PARTE|LIVRO|T[ÍI]TULO|CAP[ÍI]TULO|SE[ÇC][ÃA]O|SUBSE[ÇC][ÃA]O|DISPOSI[ÇC][ÕO]ES)\b", re.I)
END = re.compile(r"^(Bras[íi]lia|Rio de Janeiro),?\s+\d", re.I)
NOTE = re.compile(r"\((?:Reda[çc][ãa]o dada|Inclu[íi]d[oa]|Revogad[oa]|Vide|Vig[êe]ncia|Acrescid[oa]|Renumerad[oa]|Regulamento|Promulga)[^()]*(?:\([^()]*\)[^()]*)*\)", re.I)
YEAR = re.compile(r"(?:Lei|Decreto-Lei|Lei Complementar|Medida Provis[óo]ria)\s+n[ºo°]?\s*[\d.]+(?:-\d+)?,?\s+de\s+(?:\d{1,2}[./]\d{1,2}[./])?(\d{4})", re.I)

def decode(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"): return b.decode("utf-16", "replace")
    try: return b.decode("utf-8")
    except UnicodeDecodeError: return b.decode("cp1252", "replace")

def clean(t):
    t = t.replace("\xa0", " ")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    t = re.sub(r"(§\s*\d+|\b[Aa]rt\.\s*\d+)\s*[o°]\b", r"\1º", t)
    t = re.sub(r"(\d)\s+º", r"\1º", t)
    return t

def parse(key, html):
    soup = BeautifulSoup(html, "html5lib")
    for tag in soup.find_all(["strike", "s", "del"]): tag.decompose()
    for tag in soup.find_all(style=re.compile(r"line-through", re.I)): tag.decompose()
    for tag in soup.find_all(["script", "style"]): tag.decompose()
    for br in soup.find_all("br"): br.replace_with(" ")
    blocks = []
    for p in soup.find_all(["p", "h1", "h2", "h3", "h4"]):
        own = [x for x in p.find_all(string=True) if x.find_parent(["p", "h1", "h2", "h3", "h4"]) is p]
        t = clean("".join(own))
        if not t: continue
        center = (p.get("align", "") or "").lower() == "center" or "center" in (p.get("style", "") or "").lower()
        bold = any(x.find_parent(["b", "strong"]) for x in own if x.strip())
        blocks.append((t, center, bold))
    arts, path, cur, rubrica, started = [], {}, None, None, False
    order = ["PARTE","LIVRO","TÍTULO","CAPÍTULO","SEÇÃO","SUBSEÇÃO"]
    def level(word):
        w = word.upper().replace("TITULO","TÍTULO").replace("CAPITULO","CAPÍTULO").replace("SECAO","SEÇÃO").replace("SUBSECAO","SUBSEÇÃO")
        for o in order:
            if w.startswith(o): return o
        return "TÍTULO"
    pending_head = None; lastbase = 0
    for t, center, bold in blocks:
        if END.match(t) and started: break
        m = ART.match(t)
        if m:
            base = int(m.group(1).replace(".", ""))
            if arts and key != "ctb" and (base < lastbase or base > lastbase + 40) and cur is not None:
                cur["t"].append(t); continue   # artigo citado dentro de outro (lei alteradora)
            lastbase = base
            started = True
            num = m.group(1).replace(".", "") + (m.group(2) or "")
            cur = {"n": num, "rub": rubrica or "", "sec": " › ".join(v for k, v in sorted(path.items(), key=lambda kv: order.index(kv[0]))), "t": [t]}
            arts.append(cur); rubrica = None; pending_head = None
            continue
        if not started: continue
        if HEAD.match(t) and (center or t.split(" ")[0].isupper()):
            lv = level(t.split(" ")[0])
            # remove níveis inferiores
            for o in order[order.index(lv):]: path.pop(o, None)
            path[lv] = NOTE.sub("", t).strip()
            pending_head = lv; cur = None; rubrica = None
            continue
        if pending_head and center and t.isupper() == False and len(t) < 160 and not t.startswith("("):
            path[pending_head] += " — " + NOTE.sub("", t).strip(); pending_head = None; continue
        if pending_head and center and t.isupper():
            path[pending_head] += " — " + NOTE.sub("", t).strip(); pending_head = None; continue
        pending_head = None
        bare = NOTE.sub("", t).strip()
        if bold and len(bare) < 120 and not re.match(r"^(§|[IVXLC]+\s*[-–]|[a-z]\)|Pena|Parágrafo)", bare):
            if bare: rubrica = bare
            continue
        if cur is not None:
            cur["t"].append(t)
    out = []
    seen = {}
    for a in arts:
        text = "\n".join(a["t"])
        if key == "ctb":
            try:
                base = int(re.match(r"\d+", a["n"]).group())
            except Exception: continue
            if not (291 <= base <= 312): continue
        yrs = [int(y) for y in YEAR.findall(" ".join(NOTE.findall(text)))]
        k = a["n"]
        if k in seen:  # numeração repetida (ex.: dispositivo vetado repetido); mantém o último com conteúdo
            seen[k]["t"] = text; continue
        rec = {"n": a["n"], "rub": a["rub"], "sec": a["sec"], "t": text, "alt": max(yrs) if yrs else None}
        seen[k] = rec; out.append(rec)
    return out

def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    index = []
    for key, (nome, ementa, url) in LEIS.items():
        html = decode(open(os.path.join(src, key + ".htm"), "rb").read())
        arts = parse(key, html)
        body = json.dumps(arts, ensure_ascii=False, separators=(",", ":"))
        h = hashlib.sha256(body.encode()).hexdigest()[:12]
        with open(os.path.join(dst, key + ".json"), "w") as f: f.write(body)
        index.append({"id": key, "nome": nome, "ementa": ementa, "grupo": GRUPO.get(key, "Leis Penais Especiais"),
                      "url": "https://www.planalto.gov.br/ccivil_03/" + url, "arts": len(arts), "hash": h})
        print(f"{key:13} {len(arts):5} arts  {len(body)//1024:5} KB")
    with open(os.path.join(dst, "index.json"), "w") as f: json.dump(index, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
