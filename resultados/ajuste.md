# Ajuste de parâmetros da busca tabu

Gerado por `python ajuste.py` em 2026-11-26 11:19.

- Instâncias (12): `random/n120p5t2s1`, `random/n90p7t2s2`, `random/n90p8t2s3`, `random/n90p9t2s4`, `nsfnet/nsf_p0.8_s1`, `nsfnet/nsf_p0.9_s2`, `nsfnet/nsf_p1.0_s3`, `ring/ring_n15p1.0s1`, `ring/ring_n20p0.7s1`, `ring/ring_n20p0.8s2`, `ring/ring_n20p0.9s3`, `ring/ring_n20p1.0s1`.
- Sementes por configuração e instância: [1, 2, 3]; limite de 60 s por execução; processos em paralelo: 6.
- Plataforma: Python 3.15.2, Darwin 25.6.0, arm.
- Médias sobre todas as execuções (instâncias × sementes). Critério: menor média de cores; no empate, menor tempo.

## Etapa 1: a e alfa (max_sem_melhora = 50000)

| a | alfa | max_sem_melhora | Cores (média) | Tempo médio (s) |
|---|---|---|---|---|
| 5 | 0.3 | 50000 | 24.944 | 1.61 |
| 5 | 0.6 | 50000 | 24.917 | 1.63 |
| 5 | 1.0 | 50000 | 24.833 | 1.72 |
| 10 | 0.3 | 50000 | 24.778 | 1.79 |
| 10 | 0.6 | 50000 | 24.806 | 1.89 |
| 10 | 1.0 | 50000 | 24.778 | 1.67 |
| 20 | 0.3 | 50000 | 24.806 | 1.59 |
| 20 | 0.6 | 50000 | 24.778 | 1.75 |
| 20 | 1.0 | 50000 | 24.750 **(escolhida)** | 1.67 |

## Etapa 2: max_sem_melhora (a = 20, alfa = 1.0)

| a | alfa | max_sem_melhora | Cores (média) | Tempo médio (s) |
|---|---|---|---|---|
| 20 | 1.0 | 10000 | 24.944 | 0.44 |
| 20 | 1.0 | 50000 | 24.750 | 1.70 |
| 20 | 1.0 | 200000 | 24.722 **(escolhida)** | 5.69 |

Parâmetros escolhidos: a = 20, alfa = 1.0, max_sem_melhora = 200000.
