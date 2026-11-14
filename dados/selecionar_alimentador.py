"""Seleciona alimentadores rurais de 34,5 kV do interior (Coelba, BDGD 2025) e monta a curva de carga agregada."""
import re, sys, json
import numpy as np, pandas as pd, pyogrio

S = sys.argv[1]
G = S + "/coelba/coelba.gdb"
POT = [f"POT_{i:02d}" for i in range(1, 97)]
ENE = [f"ENE_{i:02d}" for i in range(1, 13)]
# Região Metropolitana de Salvador (códigos IBGE)
RMS = {"2927408", "2905701", "2919207", "2930709", "2906501", "2919926", "2921005", "2929206",
       "2910057", "2933208", "2925204", "2906907", "2928406"}


def rd(layer, cols=None):
    meta, _, _, data = pyogrio.raw.read(G, layer=layer, read_geometry=False, columns=cols)
    return pd.DataFrame(dict(zip(meta["fields"], data)))


crv = rd("CRVCRG")
# Defeito da BDGD Coelba 2025: POT_96 (23h45-24h00) vem zerado em todas as curvas -> interpola entre POT_95 e POT_01
z = crv.POT_96.astype(float) == 0
crv.loc[z, "POT_96"] = (crv.loc[z, "POT_95"].astype(float) + crv.loc[z, "POT_01"].astype(float)) / 2
print(f"POT_96 interpolado em {z.sum()} de {len(crv)} curvas")
crv24 = {(r.COD_ID, r.TIP_DIA): r[POT].to_numpy(float).reshape(24, 4).mean(1) for _, r in crv.iterrows()}

ct = rd("CTMT")
ct = ct[ct.TEN_NOM.astype(str) == "72"].copy()
ct["ene_ano"] = ct[ENE].astype(float).sum(1)               # kWh/ano injetado no alimentador
ct = ct[(ct[ENE].astype(float) > 0).all(1)]

cols = ["CTMT", "MUN", "TIP_CC", "ARE_LOC", "CLAS_SUB"] + ENE
uc = pd.concat([rd("UCBT_tab", cols).assign(GT="BT"), rd("UCMT_tab", cols).assign(GT="MT")])
uc["e"] = uc[ENE].astype(float).sum(1)
uc = uc[uc.CTMT.isin(ct.COD_ID) & (uc.e > 0)]
uc["classe"] = uc.TIP_CC.str.extract(r"^(RES|COM|IND|RUR|SP|IP|MT|AT\d)Tipo")[0].fillna("OUT")

g = uc.groupby("CTMT")
res = pd.DataFrame({
    "n_uc": g.size(),
    "e_uc": g.e.sum(),
    "frac_nu": g.apply(lambda d: d.e[d.ARE_LOC == "NU"].sum() / d.e.sum()),
    "frac_rur": g.apply(lambda d: d.e[d.classe == "RUR"].sum() / d.e.sum()),
    "frac_mt": g.apply(lambda d: d.e[d.GT == "MT"].sum() / d.e.sum()),
    "mun": g.MUN.agg(lambda m: m.value_counts().index[0]),
})
res = res.join(ct.set_index("COD_ID")[["NOME", "SUB", "ene_ano"]])
res["p_med_kw"] = res.ene_ano / 8760
res["coer"] = res.e_uc / res.ene_ano
cand = res[(res.frac_nu >= 0.8) & (~res.mun.astype(str).isin(RMS)) & res.p_med_kw.between(500, 2500)
           & (res.frac_mt < 0.5) & (res.n_uc >= 1000) & res.coer.between(0.7, 1.3)]
print(f"34,5 kV: {len(res)} alimentadores | candidatos: {len(cand)}")


def curva_alim(d, dia):
    tot = np.zeros(24)
    for (tipo), e in d.groupby("TIP_CC").e.sum().items():
        k, kdu = crv24.get((tipo, dia)), crv24.get((tipo, "DU"))
        if k is None or kdu is None or kdu.sum() <= 0:
            continue
        tot += e * k / kdu.sum()          # mantém o nível relativo de SA/DO em relação ao dia útil
    return tot


curvas = {dia: {} for dia in ("DU", "SA", "DO")}
for a in cand.index:
    d = uc[uc.CTMT == a]
    pico = curva_alim(d, "DU").max()
    for dia in curvas:
        curvas[dia][a] = curva_alim(d, dia) / pico   # tudo em pu do pico do dia útil
M = np.array([curvas["DU"][a] for a in cand.index])
mediana = np.median(M, 0)
cand = cand.assign(dist=np.sqrt(((M - mediana) ** 2).mean(1)))
rep = cand.index[cand.NOME == sys.argv[2]][0] if len(sys.argv) > 2 else cand.dist.idxmin()
print(cand.sort_values("dist").head(10).round(3).to_string())
print("Representativo:", rep, cand.loc[rep, "NOME"], "MUN", cand.loc[rep, "mun"])

mix = uc[uc.CTMT == rep].groupby("classe").e.sum(); mix = (100 * mix / mix.sum()).round(1)
print("Mix de energia do representativo (%):", mix.sort_values(ascending=False).to_dict())
out = pd.DataFrame({"hora": range(24)})
for dia in curvas:
    out[f"rep_{dia}"] = curvas[dia][rep]
    Md = np.array([curvas[dia][a] for a in cand.index])
    out[f"mediana_{dia}"] = np.median(Md, 0)
    out[f"p10_{dia}"] = np.percentile(Md, 10, 0); out[f"p90_{dia}"] = np.percentile(Md, 90, 0)
out.round(4).to_csv(S + "/curva_carga_coelba_rural.csv", index=False)
cand.to_csv(S + "/alimentadores_candidatos.csv")
json.dump({"rep": rep, "nome": cand.loc[rep, "NOME"], "mun": str(cand.loc[rep, "mun"]), "n_cand": len(cand),
           "mix": mix.to_dict()}, open(S + "/alimentador_rep.json", "w"))
