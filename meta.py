"""Busca tabu para a Coloração Seletiva de Grafos (SGCP).

Ideia geral (TabuCol de Hertz & de Werra, 1987, adaptado à seleção):
  * com c cores fixas, minimiza o número de conflitos (arestas entre representantes
    da mesma cor); um movimento troca o representante e/ou a cor de um grupo em conflito;
  * gama[v][cor] = número de representantes vizinhos de v com essa cor, o que avalia
    cada movimento em O(1);
  * o par (vértice, cor) que sai fica tabu por randint(0, a) + alfa * conflitos
    iterações (Galinier & Hao, 1999), salvo quando o movimento melhora a melhor
    configuração já vista (aspiração);
  * começa com a heurística gulosa do Trabalho 1 e, a cada coloração sem conflitos,
    retira uma cor e tenta de novo.
"""

import random
import time

from sgcp import guloso_classes

# parâmetros padrão (escolhidos com ajuste.py; ver resultados/ajuste.md)
MAX_SEM_MELHORA = 200000  # iterações seguidas sem melhora antes de desistir de c cores
A = 20                    # parte aleatória do tempo tabu: randint(0, A)
ALFA = 1.0                # parte proporcional aos conflitos: ALFA * conflitos


def vizinhos_fora(inst):
    """viz[v] = vizinhos de v fora do seu grupo (arestas internas nunca entram na solução)."""
    grupo_de, adj = inst['grupo_de'], inst['adj']
    return [[u for u in adj[v] if grupo_de[u] != grupo_de[v]] for v in range(inst['n'] + 1)]


def conflitos(inst, viz, reps, cores):
    """Número de arestas que ligam dois representantes com a mesma cor."""
    cor_de = {reps[g]: cores[g] for g in range(1, inst['k'] + 1)}
    return sum(cor_de.get(u) == cor for v, cor in cor_de.items() for u in viz[v]) // 2


def tabucol(inst, viz, reps, cores, c, rng, max_sem_melhora, prazo, a, alfa):
    """Busca tabu com c cores fixas, minimizando os conflitos.

    Para quando não há conflitos, após max_sem_melhora iterações seguidas sem melhorar
    a melhor configuração ou quando o relógio passa de prazo.
    Devolve (reps, cores, conflitos, iterações) da melhor configuração encontrada.
    """
    k, n, grupos = inst['k'], inst['n'], inst['grupos']
    reps, cores = list(reps), list(cores)
    gama = [[0] * (c + 1) for _ in range(n + 1)]
    for g in range(1, k + 1):
        for u in viz[reps[g]]:
            gama[u][cores[g]] += 1
    f = sum(gama[reps[g]][cores[g]] for g in range(1, k + 1)) // 2
    tabu = [[0] * (c + 1) for _ in range(n + 1)]   # tabu[v][cor] = iteração em que libera
    melhor_f, melhor = f, (list(reps), list(cores))
    it = sem_melhora = 0
    while f > 0 and sem_melhora < max_sem_melhora:
        it += 1
        sem_melhora += 1
        if it % 100 == 0 and time.perf_counter() > prazo:
            break
        # melhor movimento: (grupo em conflito, novo representante, nova cor)
        melhor_delta, movimentos = None, []
        for g in range(1, k + 1):
            v0, c0 = reps[g], cores[g]
            atual = gama[v0][c0]
            if atual == 0:
                continue
            for v in grupos[g]:
                gv, tv = gama[v], tabu[v]
                for cor in range(1, c + 1):
                    delta = gv[cor] - atual
                    if melhor_delta is not None and delta > melhor_delta:
                        continue
                    if (tv[cor] > it and f + delta >= melhor_f) or (v == v0 and cor == c0):
                        continue           # tabu sem aspiração, ou o próprio par atual
                    if melhor_delta is None or delta < melhor_delta:
                        melhor_delta, movimentos = delta, [(g, v, cor)]
                    else:
                        movimentos.append((g, v, cor))
        if not movimentos:
            continue
        g, v, cor = rng.choice(movimentos)
        v0, c0 = reps[g], cores[g]
        for u in viz[v0]:
            gama[u][c0] -= 1
        for u in viz[v]:
            gama[u][cor] += 1
        reps[g], cores[g] = v, cor
        f += melhor_delta
        tabu[v0][c0] = it + rng.randint(0, a) + int(alfa * f)
        if f < melhor_f:
            melhor_f, melhor, sem_melhora = f, (list(reps), list(cores)), 0
    return melhor[0], melhor[1], melhor_f, it


def compactar(cores):
    """Renumera as cores usadas para 1, 2, ..., sem buracos."""
    nova = {cor: i for i, cor in enumerate(sorted(set(cores[1:])), 1)}
    return [0] + [nova[x] for x in cores[1:]]


def busca_tabu(inst, semente=0, limite_s=60, max_sem_melhora=MAX_SEM_MELHORA, a=A, alfa=ALFA,
               verboso=False):
    """Resolve a SGCP com busca tabu.

    Começa com o guloso do Trabalho 1. Enquanto houver tempo: retira a cor com menos
    grupos, dá aos grupos dela uma cor aleatória entre as que ficam e roda o tabucol;
    se ele zerar os conflitos, a solução vira a melhor e o processo se repete; senão, para.

    Devolve um dict com: representantes, cores (k+1 posições, cores a partir de 1),
    n_cores, cores_inicial, tempo_ms, tempo_melhor_ms, iteracoes.
    """
    inicio = time.perf_counter()
    prazo = inicio + limite_s
    rng = random.Random(semente)
    viz = vizinhos_fora(inst)
    reps, cores = guloso_classes(inst)
    cores = compactar(cores)
    c = cores_inicial = max(cores[1:])
    melhor, tempo_melhor = (reps, cores), time.perf_counter() - inicio
    iteracoes = 0
    if verboso:
        print(f'  solução inicial (guloso do T1): {c} cores')
    while c > 1 and time.perf_counter() < prazo:
        sai = min(range(1, c + 1), key=cores[1:].count)
        c -= 1
        cores = [0] + [rng.randint(1, c) if x == sai else x - (x > sai) for x in cores[1:]]
        reps, cores, f, it = tabucol(inst, viz, reps, cores, c, rng, max_sem_melhora,
                                     prazo, a, alfa)
        iteracoes += it
        if f > 0:
            break
        cores = compactar(cores)
        c = max(cores[1:])
        melhor, tempo_melhor = (reps, cores), time.perf_counter() - inicio
        if verboso:
            print(f'  {c} cores em {tempo_melhor:.2f} s ({iteracoes} iterações)')
    reps, cores = melhor
    return {
        'representantes': reps,
        'cores': cores,
        'n_cores': max(cores[1:]),
        'cores_inicial': cores_inicial,
        'tempo_ms': (time.perf_counter() - inicio) * 1000,
        'tempo_melhor_ms': tempo_melhor * 1000,
        'iteracoes': iteracoes,
    }
