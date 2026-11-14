# Dados de entrada: curvas de carga e de geração FV (Bahia)

Usados no estudo diário (perfil de 24 h) do notebook `ieee34_demo.ipynb`. O IEEE 34 barras é um alimentador rural real do Arizona (24,9 kV, longo, carga leve); aqui ele recebe o **formato** horário de carga de um alimentador rural real do interior da Bahia e a geração FV medida por satélite no mesmo local. As potências das cargas continuam sendo as do IEEE 34; só os multiplicadores horários vêm daqui.

## Curva de carga: `curva_carga_coelba_rural.csv`

- **Fonte:** BDGD 2025 da Neoenergia Coelba (ANEEL, Portal de Dados Abertos; arquivo `Neoenergia_Coelba_47_2025-12-31_V11_20260824-0935.gdb`, publicado em 24/08/2026). Tabelas usadas: `CRVCRG` (curvas típicas), `CTMT` (alimentadores), `UCBT_tab` e `UCMT_tab` (consumidores).
- **Alimentador escolhido:** IGP09V2, Igaporã (Centro-Sul Baiano, semiárido), 34,5 kV, 3243 consumidores, potência média de 526 kW. Energia: 59 % residencial, 28 % rural, 6 % comercial e 5 % serviço público.
- **Critérios de seleção** (9 de 165 alimentadores de 34,5 kV passam):
  - pelo menos 80 % da energia em área não urbana (`ARE_LOC = NU`);
  - fora da Região Metropolitana de Salvador;
  - potência média de 0,5 a 2,5 MW;
  - 1000 consumidores ou mais;
  - menos de 50 % da energia em média tensão;
  - energia dos consumidores entre 0,7 e 1,3 vez a energia medida no alimentador.
  
  Entre os 9, o IGP09V2 é o segundo mais próximo da curva mediana do grupo e o mais rural de todos. O mais próximo, PDM09X5 em Nova Viçosa, é litorâneo.
- **Construção:** cada consumidor contribui com a curva típica do seu `TIP_CC`, ponderada pelo seu consumo anual. Os níveis de sábado e domingo são relativos ao dia útil, e tudo está em pu do pico do dia útil. Os 96 pontos de 15 min foram agregados em 24 médias horárias.
- **Defeito tratado:** na BDGD da Coelba 2025, o ponto `POT_96` (23h45 a 24h00) vem zerado em todas as 312 curvas, inclusive na de iluminação pública, que é constante. Ele foi interpolado entre `POT_95` e `POT_01`.
- **Colunas:**
  - `rep_DU`, `rep_SA`, `rep_DO`: alimentador IGP09V2 em dia útil, sábado e domingo;
  - `mediana_*`, `p10_*`, `p90_*`: distribuição entre os 9 alimentadores candidatos.
- **Reprodução:** `selecionar_alimentador.py <pasta> IGP09V2`. O script requer `pyogrio` e a BDGD extraída em `<pasta>/coelba/coelba.gdb`.

## Curva FV: `curva_fv_igapora.csv`

- **Fonte:** PVGIS 5.3 (JRC/Comissão Europeia), base de radiação PVGIS-SARAH3, série horária de 2020 a 2023. Arquivo bruto: `pvgis_igapora_2020_2023.json`.
- **Configuração:**
  - local: Igaporã-BA (−13,77°; −42,72°);
  - sistema de 1 kWp, montagem livre;
  - inclinação de 14° (igual à latitude), voltado para o norte;
  - perdas do sistema de 14 %.
- **Horário:** convertido de UTC para o horário local (UTC−3).
- **Colunas (kW por kWp instalado):**
  - `fv_medio`: média de todos os dias;
  - `fv_claro`: média dos 10 % de dias com mais energia;
  - `fv_nublado`: média dos 10 % de dias com menos energia.
- **Indicadores:** 4,66 kWh/kWp/dia em média, fator de capacidade de 19,4 % e pico de 0,79 kW/kWp em dia claro.

## Outros arquivos

- `crvcrg_coelba_2025.csv`: tabela `CRVCRG` completa da Coelba, com 104 tipos × 3 dias × 96 pontos.
- `alimentadores_candidatos.csv`: os 9 alimentadores que passaram nos critérios, com as métricas de seleção.
- `curvas_bahia.png`: gráfico comparativo de carga e FV.
