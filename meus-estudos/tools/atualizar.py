"""Atualização semanal: baixa os textos compilados do Planalto, separa por artigo,
compara com a base atual e registra as mudanças em data/novidades.json.
Uso: python3 -I tools/atualizar.py   (a partir da pasta meus-estudos)"""
import json, os, sys, time, datetime, urllib.request, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse import LEIS, parse, decode, main as gerar

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BASE = "https://www.planalto.gov.br/ccivil_03/"
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = os.path.join(raiz, "data")

def baixar(dst):
    for key, (_, _, url) in LEIS.items():
        for t in range(4):
            try:
                req = urllib.request.Request(BASE + url, headers={"User-Agent": UA, "Accept": "text/html"})
                b = urllib.request.urlopen(req, timeout=120).read()
                if len(b) > 1000:
                    open(os.path.join(dst, key + ".htm"), "wb").write(b); break
            except Exception as e:
                print("tentativa", t + 1, key, e)
            time.sleep(3 * (t + 1))
        else:
            raise SystemExit("Falha ao baixar " + key + ": base mantida sem alteração.")

def carregar(pasta, key):
    p = os.path.join(pasta, key + ".json")
    return {a["n"]: a for a in json.load(open(p))} if os.path.exists(p) else {}

def run():
    tmp = tempfile.mkdtemp(); novo = tempfile.mkdtemp()
    baixar(tmp)
    gerar(tmp, novo)
    mud = []
    for key, (nome, *_ ) in LEIS.items():
        antes, depois = carregar(data, key), carregar(novo, key)
        if not depois:
            raise SystemExit("Leitura vazia de " + key + ": base mantida.")
        if antes and len(depois) < 0.8 * len(antes):
            raise SystemExit("Leitura suspeita de " + key + " (artigos a menos): base mantida.")
        for n, a in depois.items():
            if n not in antes: mud.append({"lei": key, "n": n, "tipo": "incluído", "depois": a["t"]})
            elif antes[n]["t"] != a["t"]: mud.append({"lei": key, "n": n, "tipo": "alterado", "antes": antes[n]["t"], "depois": a["t"]})
        for n, a in antes.items():
            if n not in depois: mud.append({"lei": key, "n": n, "tipo": "removido", "antes": a["t"]})
    hoje = datetime.date.today().isoformat()
    np = os.path.join(data, "novidades.json")
    hist = json.load(open(np)) if os.path.exists(np) else {"verificado": None, "entradas": []}
    hist["verificado"] = hoje
    if mud: hist["entradas"] = ([{"data": hoje, "mudancas": mud}] + hist["entradas"])[:60]
    for f in os.listdir(novo): os.replace(os.path.join(novo, f), os.path.join(data, f))
    json.dump(hist, open(np, "w"), ensure_ascii=False, indent=1)
    print(f"Verificado em {hoje}: {len(mud)} mudança(s).")
    for m in mud[:50]: print(" -", m["lei"], "art.", m["n"], m["tipo"])

if __name__ == "__main__":
    run()
