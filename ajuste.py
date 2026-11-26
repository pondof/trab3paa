"""Ajuste de parâmetros da busca tabu em um subconjunto de instâncias difíceis.

Etapa 1: grade de a (parte aleatória do tempo tabu) e alfa (parte proporcional aos
conflitos), com max_sem_melhora fixo. Etapa 2: com o melhor par (a, alfa), compara
valores de max_sem_melhora. Critério: menor média de cores; no empate, menor tempo.

Uso (na pasta do projeto):
  python ajuste.py --processos 6

Gera resultados/ajuste.md. Os valores escolhidos são os padrões de meta.py.
"""

import argparse
import platform
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from sgcp import ler_instancia, validar
from meta import busca_tabu

INSTANCIAS = ['random/n120p5t2s1', 'random/n90p7t2s2', 'random/n90p8t2s3', 'random/n90p9t2s4',
              'nsfnet/nsf_p0.8_s1', 'nsfnet/nsf_p0.9_s2', 'nsfnet/nsf_p1.0_s3',
              'ring/ring_n15p1.0s1', 'ring/ring_n20p0.7s1', 'ring/ring_n20p0.8s2',
              'ring/ring_n20p0.9s3', 'ring/ring_n20p1.0s1']
SEMENTES = [1, 2, 3]
GRADE_A = [5, 10, 20]
GRADE_ALFA = [0.3, 0.6, 1.0]
GRADE_MAX_SEM_MELHORA = [10000, 50000, 200000]
MAX_SEM_MELHORA_ETAPA1 = 50000


def rodar(tarefa):
    """Uma execução da busca tabu; devolve (cores, tempo em s)."""
    nome, a, alfa, max_sem_melhora, semente = tarefa
    inst = ler_instancia(Path('instancias', nome + '.txt'))
    r = busca_tabu(inst, semente, max_sem_melhora=max_sem_melhora, a=a, alfa=alfa)
    assert not validar(inst, r['representantes'], r['cores']), f'solução inválida em {nome}'
    return r['n_cores'], r['tempo_ms'] / 1000


def avaliar(pool, configuracoes):
    """Para cada (a, alfa, max_sem_melhora), devolve (a, alfa, max_sem_melhora, média de
    cores, tempo médio) sobre todas as instâncias e sementes."""
    tarefas = [(nome, a, alfa, msm, s) for a, alfa, msm in configuracoes
               for nome in INSTANCIAS for s in SEMENTES]
    resultados = pool.map(rodar, tarefas)
    por = len(INSTANCIAS) * len(SEMENTES)
    linhas = []
    for i, (a, alfa, msm) in enumerate(configuracoes):
        bloco = resultados[i * por:(i + 1) * por]
        linha = (a, alfa, msm, sum(c for c, _ in bloco) / por, sum(t for _, t in bloco) / por)
        print(f'a={a:<3} alfa={alfa:<4} max_sem_melhora={msm:<7} cores={linha[3]:.3f} tempo={linha[4]:.2f}s',
              flush=True)
        linhas.append(linha)
    return linhas


def melhor(linhas):
    return min(linhas, key=lambda l: (round(l[3], 6), l[4]))


def tabela(linhas, escolhida):
    texto = ['| a | alfa | max_sem_melhora | Cores (média) | Tempo médio (s) |', '|---|---|---|---|---|']
    for l in linhas:
        marca = ' **(escolhida)**' if l == escolhida else ''
        texto.append(f'| {l[0]} | {l[1]} | {l[2]} | {l[3]:.3f}{marca} | {l[4]:.2f} |')
    return texto


def main():
    parser = argparse.ArgumentParser(description='Ajuste de parâmetros da busca tabu.')
    parser.add_argument('--processos', type=int, default=1, help='execuções em paralelo (padrão 1)')
    args = parser.parse_args()

    with Pool(args.processos) as pool:
        print('Etapa 1: a e alfa')
        etapa1 = avaliar(pool, [(a, alfa, MAX_SEM_MELHORA_ETAPA1) for a in GRADE_A for alfa in GRADE_ALFA])
        a, alfa = melhor(etapa1)[:2]
        print(f'\nEtapa 2: max_sem_melhora (a = {a}, alfa = {alfa})')
        etapa2 = avaliar(pool, [(a, alfa, msm) for msm in GRADE_MAX_SEM_MELHORA])
    escolhida = melhor(etapa2)

    texto = [
        '# Ajuste de parâmetros da busca tabu', '',
        f'Gerado por `python ajuste.py` em {datetime.now():%Y-%m-%d %H:%M}.', '',
        f'- Instâncias ({len(INSTANCIAS)}): ' + ', '.join(f'`{n}`' for n in INSTANCIAS) + '.',
        f'- Sementes por configuração e instância: {SEMENTES}; limite de 60 s por execução; '
        f'processos em paralelo: {args.processos}.',
        f'- Plataforma: Python {platform.python_version()}, {platform.system()} {platform.release()}, '
        f'{platform.processor() or platform.machine()}.',
        '- Médias sobre todas as execuções (instâncias × sementes). Critério: menor média de cores; '
        'no empate, menor tempo.',
        '', f'## Etapa 1: a e alfa (max_sem_melhora = {MAX_SEM_MELHORA_ETAPA1})', '',
    ] + tabela(etapa1, melhor(etapa1)) + [
        '', f'## Etapa 2: max_sem_melhora (a = {a}, alfa = {alfa})', '',
    ] + tabela(etapa2, escolhida) + [
        '', f'Parâmetros escolhidos: a = {escolhida[0]}, alfa = {escolhida[1]}, '
        f'max_sem_melhora = {escolhida[2]}.',
    ]
    Path('resultados').mkdir(exist_ok=True)
    Path('resultados', 'ajuste.md').write_text('\n'.join(texto) + '\n', encoding='utf-8')
    print('\n' + texto[-1])
    print('Tabela salva em resultados/ajuste.md')


if __name__ == '__main__':
    main()
