# Dados dos trabalhos anteriores e da literatura

Os resultados com que a busca tabu é comparada não são recalculados aqui. Eles são
os dados publicados nos relatórios dos Trabalhos 1 e 2 e na tese de Fritz (2013).

| Arquivo | O que é | Origem |
|---|---|---|
| `t1.csv` | Heurística gulosa do Trabalho 1 (`cores_guloso`) e o método de duas fases (`cores_baseline`), uma linha por instância | `resultados/tabela.csv` do repositório do T1 (<https://github.com/pondof/trab1PAA>, commit `72d0c28`, "versão final para envio"). É a tabela completa citada no relatório do T1 (Seção 8.2). |
| `t2.csv` | *Branch and bound* do Trabalho 2, com 60 s por instância (`cores_bb`, `lb`, `ub_inicial`, `ótimo`, `tempo_s`, ...) | `resultados/bb.csv` do repositório do T2 (<https://github.com/Cabetoln/trab2paa>). São os dados das Tabelas 2 a 4 do relatório do T2. |
| `fritz2013.csv` | Médias por grupo de cinco instâncias random publicadas por Fritz (2013) | Transcrição das Tabelas 6.1, 6.39 e 6.40 de G. Fritz, *A Hybrid Algorithm for the Partition Coloring Problem*, Diplomarbeit, TU Wien, 2013 (<https://www.ac.tuwien.ac.at/files/pub/fritz_14.pdf>, pp. 35 e 59). |

## Plataformas

- T1: Intel Core i7-1365U, 32 GB, Windows 11, CPython 3.13, uma *thread*.
- T2: Apple M2 Pro, 16 GB, macOS 26, CPython 3.14.3, seis instâncias em paralelo,
  60 s por instância.
- Fritz (2013): Java (OpenJDK 1.7), Pentium i5 DualCore 2,5 GHz, 8 GB, Linux Mint 14.
- Busca tabu (T3): Apple M2 Pro, 16 GB, macOS 26, CPython 3.15.2.

## Observações

- **T1.** As cores e os gaps de `t1.csv` batem com as Tabelas 2 e 3 do relatório do T1.
  Os tempos por instância vêm de outra rodada e diferem dos da Tabela 2 na segunda casa
  decimal; por isso o relatório do T3 cita os tempos agregados do relatório do T1
  (0,18, 0,13 e 0,67 ms em média; no máximo 3,4 ms). O guloso é determinístico: o T2
  e o T3 obtêm as mesmas cores (o teste `test_dados_anteriores` confere isso).
- **T2.** As colunas `cores_t1` e `t1_ms` de `t2.csv` são o guloso do T1 executado de
  novo na rodada do T2 (na máquina do T2).
- **Fritz (2013).** `serie` indica a tabela de origem: `tamanho` (Tabelas 6.1 e 6.39,
  densidade 0,5) e `densidade` (Tabelas 6.1 e 6.40, n = 90). O grupo n = 90, p = 0,5
  aparece nas duas séries com o mesmo número de cores para os métodos construtivos e o
  MA2, mas com valores diferentes para o Hybrid-PCP: 7,95 na Tabela 6.39 e 7,00 na
  Tabela 6.40. As colunas são:
  - `onestep`, `danger`, `hibrida_constr`: heurísticas construtivas (média de cores e
    tempo em ms; para o DANGER, o tempo é por execução);
  - `bc_lb`, `bc_ub`: limites do *branch-and-cut* de Frota et al. (2010);
  - `hybrid_pcp`, `hybrid_sd`, `hybrid_s`: meta-heurística Hybrid-PCP de Fritz (média,
    desvio padrão e tempo em s);
  - `ma2`, `ma2_sd`, `ma2_s`: algoritmo memético MA2 de Pop, Hu & Raidl (2013), como
    reportado por Fritz.

  Os tempos vêm de outras máquinas e implementações; só o número de cores é comparado.
