"""Reproduz os principais indicadores e a validação temporal a partir de dados locais."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dados", default="data/brasileirao_auditado.csv")
    parser.add_argument("--ipca", default="data/ipca_mensal.csv")
    parser.add_argument("--saida", default="resultados_recalculados")
    args = parser.parse_args()
    out = Path(args.saida)
    out.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(args.dados, parse_dates=["data"]).sort_values("data")
    raw["ordem_jogo"] = raw.groupby(["ano", "mandante"]).cumcount() + 1
    d = raw[~raw["registro_invalido"] & ~raw["duplicado"]].copy()
    d["ano"] = d["ano"].astype(int)
    d["mes"] = d["data"].dt.to_period("M").astype(str)
    ipca = pd.read_csv(args.ipca).sort_values("mes")
    ipca = ipca[ipca["mes"] <= "2026-10"]
    ref = ipca["indice_precos"].iloc[-1]
    d = d.merge(ipca[["mes", "indice_precos"]], on="mes", how="left", validate="many_to_one")
    d["ticket_nominal"] = d["renda_bruta"] / d["publico"]
    d["ticket_real"] = d["ticket_nominal"] * ref / d["indice_precos"]
    d["salario_minimo"] = d["ano"].map({2022:1212, 2023:1320, 2024:1412, 2025:1518, 2026:1621})
    d.loc[(d["ano"] == 2023) & (d["data"].dt.month <= 4), "salario_minimo"] = 1302
    d["percentual_salario"] = d["ticket_nominal"] / d["salario_minimo"] * 100
    valid = d.dropna(subset=["ticket_real"])
    anual = valid.groupby("ano").agg(partidas=("mandante","size"),
        ticket_nominal=("ticket_nominal","mean"), ticket_real=("ticket_real","mean"),
        percentual_salario=("percentual_salario","mean"))
    anual.to_csv(out / "resumo_anual.csv")
    painel = valid[valid["ordem_jogo"] <= 15].groupby(["mandante","ano"]).agg(
        ticket_real=("ticket_real","mean"), publico_medio=("publico","mean"),
        jogos=("ticket_real","size")).reset_index()
    painel = painel[painel["jogos"] >= 12].copy()
    ant = painel[["mandante","ano","ticket_real","publico_medio"]].copy()
    ant["ano"] += 1
    ant = ant.rename(columns={"ticket_real":"ticket_anterior","publico_medio":"publico_anterior"})
    ds = painel.merge(ant, on=["mandante","ano"])
    features = ["ticket_anterior","publico_anterior"]
    def prever(nome, treino, teste):
        if nome == "Baseline":
            return teste["ticket_anterior"].to_numpy()
        if nome == "Crescimento histórico":
            taxa = (treino["ticket_real"] / treino["ticket_anterior"] - 1).median()
            return teste["ticket_anterior"].to_numpy() * (1 + taxa)
        model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
        model.fit(treino[features], treino["ticket_real"])
        return model.predict(teste[features])
    nomes = ["Baseline","Crescimento histórico","Ridge Regression"]
    rows = []
    for ano in [2024,2025,2026]:
        treino, teste = ds[ds["ano"] < ano], ds[ds["ano"] == ano]
        if treino.empty or teste.empty:
            continue
        for nome in nomes:
            pred = np.maximum(prever(nome, treino, teste), 0)
            for real, previsto in zip(teste["ticket_real"], pred):
                rows.append({"ano":ano,"modelo":nome,"real":real,"previsto":previsto,
                             "erro_absoluto":abs(real-previsto)})
    v = pd.DataFrame(rows)
    comp = v.groupby("modelo")["erro_absoluto"].agg(MAE="mean", RMSE=lambda x: np.sqrt(np.mean(x**2))).sort_values("MAE")
    v.to_csv(out / "validacao_modelos.csv", index=False)
    comp.to_csv(out / "comparacao_modelos.csv")
    futuro = painel[painel["ano"] == 2026].rename(columns={
        "ticket_real":"ticket_anterior","publico_medio":"publico_anterior"}).copy()
    futuro["ticket_2027_real"] = np.maximum(prever(comp.index[0], ds, futuro), 0)
    for coluna, fator in [("cenario_3_pct",1.03),("cenario_4_5_pct",1.045),("cenario_6_pct",1.06)]:
        futuro[coluna] = futuro["ticket_2027_real"] * fator
    futuro["temporada_2027_estimada"] = futuro["cenario_4_5_pct"] * 19
    futuro["variacao_real_pct"] = (futuro["ticket_2027_real"] / futuro["ticket_anterior"] - 1) * 100
    futuro.sort_values("temporada_2027_estimada", ascending=False)[["mandante","ticket_anterior","ticket_2027_real",
        "cenario_3_pct","cenario_4_5_pct","cenario_6_pct","temporada_2027_estimada","variacao_real_pct"]].to_csv(out / "previsao_2027.csv", index=False)
    print(anual.round(2), comp.round(2), "Modelo:", comp.index[0], sep="\n")

if __name__ == "__main__":
    main()
