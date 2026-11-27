"""Reconstrói a coleta histórica; a fonte pode sofrer revisões."""
import argparse
import re
import time
from io import StringIO
from pathlib import Path
from urllib.parse import urljoin, urlparse
import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://publicoerenda.com.br"
CORTE = pd.Timestamp("2026-10-29")
def baixar(url, **kwargs):
    r = requests.get(url, timeout=60, **kwargs)
    r.raise_for_status()
    return r

def numero(valor):
    s = re.sub(r"R\$|\s", "", str(valor))
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?", s):
        return float("nan")
    return float(s.replace(".", "").replace(",", "."))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", default="data")
    args = parser.parse_args()
    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(baixar(BASE + "/clubes").text, "html.parser")
    links = sorted({urljoin(BASE, a["href"]) for a in soup.find_all("a", href=True)
                    if re.fullmatch(r"/clubes/[^/]+/?", urlparse(urljoin(BASE, a["href"])).path)})
    blocos, erros = [], []
    for url in links:
        try:
            html = baixar(url).text
            clube = BeautifulSoup(html, "html.parser").find("h1").get_text(strip=True)
            tabelas = pd.read_html(StringIO(html), thousands=None,
                                   converters={"Público": str, "Renda bruta": str})
            t = next(t for t in tabelas if {"Adversário", "Público", "Renda bruta"}.issubset(t.columns)).copy()
            t = t.rename(columns={"Data ↓": "data", "Adversário": "visitante", "Competição": "competicao",
                                  "Estádio": "estadio", "Público": "publico_original", "Renda bruta": "renda_original"})
            t["data"] = pd.to_datetime(t["data"], format="%d/%m/%Y", errors="coerce")
            t["ano"] = t["data"].dt.year
            t["mandante"], t["fonte"] = clube, url
            t = t[t["ano"].between(2022, 2026) & (t["data"] <= CORTE) &
                  t["competicao"].isin(["Série A", "Brasileirão Série A"])].copy()
            blocos.append(t)
            print(clube, len(t))
        except (requests.RequestException, ValueError, KeyError, StopIteration, AttributeError) as e:
            erros.append({"fonte": url, "erro": str(e)})
        time.sleep(2)
    if not blocos:
        raise RuntimeError("Nenhuma partida coletada")
    d = pd.concat(blocos, ignore_index=True)
    d["publico"] = d["publico_original"].map(numero)
    d["renda_bruta"] = d["renda_original"].map(numero)
    d["duplicado"] = d.duplicated(["ano", "mandante", "visitante"], keep=False)
    d["registro_invalido"] = (d["publico"].isna() | d["renda_bruta"].isna() |
                            (d["publico"] <= 0) | (d["publico"] % 1 != 0) | (d["renda_bruta"] <= 0))
    d["ticket_medio"] = (d["renda_bruta"] / d["publico"].where(d["publico"] > 0)).round(2)
    d.to_csv(pasta / "brasileirao_auditado.csv", index=False)
    pd.DataFrame(erros, columns=["fonte", "erro"]).to_csv(pasta / "erros_coleta.csv", index=False)
    print(d.groupby("ano").size(), "Erros:", len(erros))
    ipca = pd.DataFrame(baixar("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados",
         params={"formato":"json", "dataInicial":"01/01/2022", "dataFinal":"31/10/2026"}).json())
    ipca["data"] = pd.to_datetime(ipca["data"], format="%d/%m/%Y")
    ipca["mes"] = ipca["data"].dt.to_period("M").astype(str)
    ipca["ipca_mensal"] = pd.to_numeric(ipca["valor"])
    ipca = ipca.sort_values("mes")
    ipca["indice_precos"] = (1 + ipca["ipca_mensal"] / 100).cumprod()
    ipca.to_csv(pasta / "ipca_mensal.csv", index=False)

if __name__ == "__main__":
    main()
