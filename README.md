# Otimização de Geração Distribuída no Alimentador IEEE 34 Barras

Trabalho de Conclusão de Curso: estudo da inserção de geração distribuída (GD) em redes de distribuição, usando o **OpenDSS** controlado por Python e, como próximo passo, técnicas de **otimização** (clássica e metaheurística) para escolher local e potência da GD.

## Conteúdo

```
.
├── ieee34_demo.ipynb   # notebook principal (OpenDSS + Python, simulador de GD)
├── artigos/            # referências bibliográficas
├── requirements.txt
└── README.md
```

### `ieee34_demo.ipynb`

Aplica três bibliotecas Python ao mesmo circuito (`ieee34Mod1.dss`):

| Biblioteca | Import | Estilo |
|---|---|---|
| [py-dss-interface](https://github.com/PauloRadatz/py_dss_interface) | `import py_dss_interface` | módulos em snake_case (`dss.circuit.num_buses`) |
| [OpenDSSDirect.py](https://github.com/dss-extensions/OpenDSSDirect.py) | `import opendssdirect as odd` | funções, retorna pandas/numpy |
| [dss-python](https://github.com/dss-extensions/dss_python) | `from dss import DSS` | API COM-like (`DSS.ActiveCircuit.NumBuses`) |

Seções:

1. Compilar e resolver o fluxo de potência (snapshot)
2. Tensões, potência e perdas
3. Elementos: linhas, cargas, transformadores, capacitores
4. Edição do circuito e cenários (carga pesada, capacitores desligados, GD de 500 kW)
5. Comparação de desempenho entre as bibliotecas
6. Gráficos: topologia, perfil de tensão × distância, mapa da rede, perdas por linha
7. **Simulador interativo de GD** (ipywidgets): até 2 geradores, varredura de potência (capacidade de hospedagem), busca do melhor local e perfil diário de 24 h

## Como executar

### 1. Pré-requisitos

- Python 3.10+ (desenvolvido com 3.14)
- [OpenDSS](https://sourceforge.net/projects/electricdss/) instalado, pois o notebook usa os casos de teste que acompanham a instalação:
  ```
  C:\Program Files\OpenDSS\IEEETestCases\34Bus\ieee34Mod1.dss
  C:\Program Files\OpenDSS\IEEETestCases\34Bus\IEEE34_BusXY.csv
  ```
  Se estiverem em outro lugar, ajuste `DSS_FILE` na segunda célula do notebook.

### 2. Ambiente

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
```

### 3. Notebook

Abra `ieee34_demo.ipynb` no VS Code ou no Jupyter e execute as células em ordem. A seção 7 depende de variáveis criadas nas seções 1.1, 4 e 6.1.

## Próximos passos

- [ ] Capacidade de hospedagem (hosting capacity) com mais critérios
- [ ] Dados de irradiância (NASA POWER, all-sky) e painéis bifaciais (albedo)
- [ ] Otimização clássica do local e da potência da GD (Gurobi, AMPL)
- [ ] Metaheurísticas (DEAP, PySwarms), começando por um problema simples
- [ ] Comparação com o HOMER
- [ ] Revisão bibliográfica em [`artigos/`](artigos/)
