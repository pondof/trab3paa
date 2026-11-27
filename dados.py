"""Dados de comparação: valores da literatura e resultados publicados nos relatórios dos
Trabalhos 1 e 2 e por Fritz (2013). Nada aqui executa os algoritmos dos trabalhos
anteriores; a origem de cada arquivo está em resultados/anteriores/README.md.
"""

import csv
from pathlib import Path

PASTA = Path(__file__).parent
REFERENCIAS = PASTA / 'instancias' / 'referencias.csv'
ANTERIORES = PASTA / 'resultados' / 'anteriores'
T1 = ANTERIORES / 't1.csv'
T2 = ANTERIORES / 't2.csv'
FRITZ = ANTERIORES / 'fritz2013.csv'


def ler_csv(caminho, chave):
    """{linha[chave]: linha} de um CSV, ou {} se o arquivo não existir."""
    caminho = Path(caminho)
    if not caminho.is_file():
        return {}
    with open(caminho, encoding='utf-8', newline='') as f:
        return {linha[chave]: linha for linha in csv.DictReader(f)}


def referencias():
    """Valores de referência da literatura (Furini et al., 2018), por instância."""
    return ler_csv(REFERENCIAS, 'instancia')


def trabalho1():
    """Heurística gulosa do Trabalho 1 (coluna cores_guloso), por instância."""
    return ler_csv(T1, 'instância')


def trabalho2():
    """Branch and bound do Trabalho 2 (cores_bb, lb, ub_inicial, ótimo, tempo_s), por instância."""
    return ler_csv(T2, 'instância')


def fritz():
    """Médias por grupo random publicadas por Fritz (2013), na ordem das tabelas."""
    if not FRITZ.is_file():
        return []
    with open(FRITZ, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def melhor_conhecida(valor_tabu, ref=None, t2=None):
    """Melhor solução conhecida (BKS): o menor valor entre a literatura, o B&B do T2 e a
    busca tabu. Devolve (bks, exata), onde exata indica que há ótimo provado (na
    literatura ou pelo B&B) com esse valor."""
    candidatos = [valor_tabu]
    if ref:
        candidatos.append(int(ref['valor']))
    if t2:
        candidatos.append(int(t2['cores_bb']))
    bks = min(candidatos)
    exata = bool((ref and ref['otimo'] == 'sim' and int(ref['valor']) == bks) or
                 (t2 and t2['ótimo'] == 'sim' and int(t2['cores_bb']) == bks))
    return bks, exata
