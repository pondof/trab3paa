"""Testes (unittest).

A busca tabu é comparada com uma força bruta em instâncias pequenas: a força bruta
enumera todas as seleções e, para cada uma, testa c = 1, 2, ... cores por enumeração de
colorações. Também conferimos que os dados dos trabalhos anteriores (resultados/anteriores/)
cobrem todas as instâncias e que a solução inicial da busca tabu é a heurística do Trabalho 1.
"""

import itertools
import random
import unittest
from pathlib import Path

import dados
from sgcp import ler_instancia, validar, guloso_classes
from meta import busca_tabu, tabucol, conflitos, vizinhos_fora

PASTA = Path(__file__).parent


def gerar(n_grupos, tam_max, p, semente):
    """Instância aleatória: grupos com 1..tam_max vértices, cada aresta com probabilidade p."""
    rng = random.Random(semente)
    grupos, grupo_de = [[]], [0]
    v = 0
    for g in range(1, n_grupos + 1):
        tam = rng.randint(1, tam_max)
        grupos.append(list(range(v + 1, v + tam + 1)))
        grupo_de += [g] * tam
        v += tam
    n = v
    adj = [set() for _ in range(n + 1)]
    m = 0
    for a in range(1, n + 1):
        for b in range(a + 1, n + 1):
            if rng.random() < p:
                adj[a].add(b)
                adj[b].add(a)
                m += 1
    return {'nome': f'teste{semente}', 'n': n, 'm': m, 'k': n_grupos,
            'grupos': grupos, 'grupo_de': grupo_de, 'adj': adj}


def cromatico(vs, adj):
    """Número cromático por enumeração (só para grafos minúsculos)."""
    for c in range(1, len(vs) + 1):
        for cores in itertools.product(range(c), repeat=len(vs)):
            if all(cores[i] != cores[j] for i in range(len(vs)) for j in range(i + 1, len(vs))
                   if vs[j] in adj[vs[i]]):
                return c
    return 0


def forca_bruta(inst):
    """Valor ótimo: menor número cromático entre todas as seleções."""
    return min(cromatico(list(sel), inst['adj'])
               for sel in itertools.product(*inst['grupos'][1:]))


class TestaTabu(unittest.TestCase):
    def test_toy(self):
        inst = ler_instancia(PASTA / 'instancias' / 'exemplo' / 'toy.txt')
        self.assertEqual(forca_bruta(inst), 2)
        r = busca_tabu(inst, semente=1)
        self.assertEqual(r['n_cores'], 2)
        self.assertEqual(validar(inst, r['representantes'], r['cores']), [])

    def test_conflitos_incrementais(self):
        """Com poucas cores (muitos conflitos), o número de conflitos que o tabucol
        mantém de forma incremental bate com o recalculado do zero."""
        inst = ler_instancia(PASTA / 'instancias' / 'random' / 'n90p5t2s1.txt')
        viz = vizinhos_fora(inst)
        reps, cores = guloso_classes(inst)
        for c in (2, 4, 6):
            inicial = [0] + [min(x, c) for x in cores[1:]]
            for semente in range(3):
                r, cs, f, _ = tabucol(inst, viz, reps, inicial, c, random.Random(semente),
                                      2000, float('inf'), 10, 0.6)
                with self.subTest(c=c, semente=semente):
                    self.assertGreater(f, 0)
                    self.assertEqual(f, conflitos(inst, viz, r, cs))
                    self.assertLessEqual(max(cs[1:]), c)

    def test_contra_forca_bruta(self):
        """Em 200 instâncias pequenas (até 7 grupos de até 3 vértices): solução sempre
        válida, nunca abaixo do ótimo e quase sempre igual a ele."""
        acertos = 0
        for semente in range(200):
            rng = random.Random(semente)
            inst = gerar(rng.randint(1, 7), rng.randint(1, 3), rng.choice([0.2, 0.4, 0.6, 0.8]), semente)
            otimo = forca_bruta(inst)
            r = busca_tabu(inst, semente=semente, max_sem_melhora=1000)
            with self.subTest(semente=semente):
                self.assertEqual(validar(inst, r['representantes'], r['cores']), [])
                self.assertEqual(max(r['cores'][1:]), r['n_cores'])
                self.assertGreaterEqual(r['n_cores'], otimo)
            acertos += r['n_cores'] == otimo
        self.assertGreaterEqual(acertos, 196)

    def test_reprodutivel(self):
        inst = ler_instancia(PASTA / 'instancias' / 'random' / 'n60p5t2s1.txt')
        r1 = busca_tabu(inst, semente=7, max_sem_melhora=2000)
        r2 = busca_tabu(inst, semente=7, max_sem_melhora=2000)
        self.assertEqual((r1['representantes'], r1['cores']), (r2['representantes'], r2['cores']))


class TestaDadosAnteriores(unittest.TestCase):
    def test_dados_anteriores(self):
        """Os dados dos relatórios do T1 e do T2 cobrem as 280 instâncias, e a heurística
        usada como solução inicial reproduz as cores publicadas no relatório do T1."""
        t1, t2 = dados.trabalho1(), dados.trabalho2()
        arquivos = {a.stem: a for c in ('random', 'nsfnet', 'ring')
                    for a in (PASTA / 'instancias' / c).glob('*.txt')}
        self.assertEqual(len(arquivos), 280)
        self.assertEqual(set(t1), set(arquivos))
        self.assertEqual(set(t2), set(arquivos))
        for nome, caminho in sorted(arquivos.items()):
            inst = ler_instancia(caminho)
            _, cores = guloso_classes(inst)
            with self.subTest(instancia=nome):
                self.assertEqual(max(cores[1:]), int(t1[nome]['cores_guloso']))
                self.assertEqual(t2[nome]['cores_t1'], t1[nome]['cores_guloso'])


if __name__ == '__main__':
    unittest.main()
