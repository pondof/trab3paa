"""Execução em lote: roda a busca tabu (várias execuções, uma por semente) em todas as
instâncias da literatura e compara com os resultados publicados nos relatórios dos
Trabalhos 1 e 2 e com os valores da literatura.

Uso (na pasta do projeto):
  python experimentos.py                          # 10 execuções por instância, 1 processo
  python experimentos.py --execucoes 10 --processos 6
  python experimentos.py --conjuntos random nsfnet
  python experimentos.py --instancias n90p9t2s4 nsf_p0.6_s1 --saida /tmp/teste

Os algoritmos dos trabalhos anteriores não são executados: a heurística do T1 e o branch
and bound do T2 vêm de resultados/anteriores/ (ver dados.py). Gera, na pasta de saída
(padrão: resultados/), tabu.csv (uma linha por instância, gravada assim que ela termina) e
tabu_info.json (parâmetros e plataforma), e depois chama tabelas.py para gerar
tabela_tabu.md e, na pasta padrão, os fragmentos LaTeX do relatório.
"""

import argparse
import csv
import json
import platform
import time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import dados
import tabelas
from sgcp import ler_instancia, validar
from meta import busca_tabu, MAX_SEM_MELHORA, A, ALFA

SAIDA_PADRAO = Path('resultados')


def rodar(tarefa):
    """Roda uma instância (em um processo separado quando --processos > 1).

    Devolve (linha do CSV, cores da solução inicial da busca tabu)."""
    conjunto, caminho, execucoes, ref, t1, t2 = tarefa
    inst = ler_instancia(caminho)
    valido = True
    valores, tempos, ate_melhor, iniciais = [], [], [], set()
    for semente in range(1, execucoes + 1):
        r = busca_tabu(inst, semente)
        valido = valido and not validar(inst, r['representantes'], r['cores'])
        valores.append(r['n_cores'])
        tempos.append(r['tempo_ms'] / 1000)
        ate_melhor.append(r['tempo_melhor_ms'] / 1000)
        iniciais.add(r['cores_inicial'])
    inicial = iniciais.pop()        # o guloso é determinístico: o mesmo em todas as execuções
    melhor, media = min(valores), sum(valores) / execucoes
    bks, exata = dados.melhor_conhecida(melhor, ref, t2)

    linha = {'conjunto': conjunto, 'instância': inst['nome'], 'n': inst['n'], 'm': inst['m'],
             'k': inst['k'], 'cores_t1': t1['cores_guloso'] if t1 else inicial,
             'cores_bb': t2['cores_bb'] if t2 else '', 'bb_ótimo': t2['ótimo'] if t2 else '',
             'tempo_bb_s': t2['tempo_s'] if t2 else '',
             'literatura': ref['valor'] if ref else '',
             'lit_ótimo': ('sim' if ref['otimo'] == 'sim' else 'não') if ref else '',
             'bks': bks, 'bks_tipo': 'exata' if exata else 'heurística',
             'tabu_melhor': melhor, 'tabu_média': f'{media:.2f}', 'tabu_pior': max(valores),
             'acertos': valores.count(melhor), 'acertos_bks': valores.count(bks),
             'gap_melhor': f'{100 * (melhor - bks) / bks:.2f}',
             'gap_média': f'{100 * (media - bks) / bks:.2f}',
             'tempo_médio_s': f'{sum(tempos) / execucoes:.3f}',
             'tempo_até_melhor_s': f'{sum(ate_melhor) / execucoes:.3f}',
             'válido': 'sim' if valido else 'não'}
    return linha, inicial


def main():
    parser = argparse.ArgumentParser(description='Experimentos da busca tabu para a SGCP.')
    parser.add_argument('--execucoes', type=int, default=10, help='execuções por instância (padrão 10)')
    parser.add_argument('--processos', type=int, default=1, help='instâncias em paralelo (padrão 1)')
    parser.add_argument('--conjuntos', nargs='+', default=['random', 'nsfnet', 'ring'])
    parser.add_argument('--instancias', nargs='+', help='só estas instâncias (nomes sem .txt)')
    parser.add_argument('--saida', default=str(SAIDA_PADRAO), help='pasta de saída (padrão: resultados)')
    args = parser.parse_args()

    referencias, t1, t2 = dados.referencias(), dados.trabalho1(), dados.trabalho2()
    tarefas = []
    for conjunto in args.conjuntos:
        for caminho in sorted(Path('instancias', conjunto).glob('*.txt')):
            if args.instancias and caminho.stem not in args.instancias:
                continue
            tarefas.append((conjunto, str(caminho), args.execucoes, referencias.get(caminho.stem),
                            t1.get(caminho.stem), t2.get(caminho.stem)))
    # as maiores primeiro, para o paralelismo não terminar com uma instância longa sozinha
    tarefas.sort(key=lambda t: -Path(t[1]).stat().st_size)

    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)
    info = {'data': f'{datetime.now():%Y-%m-%d %H:%M}', 'execucoes': args.execucoes,
            'processos': args.processos, 'limite_s': 60, 'max_sem_melhora': MAX_SEM_MELHORA,
            'a': A, 'alfa': ALFA,
            'plataforma': f'Python {platform.python_version()}, {platform.system()} {platform.release()}, '
                          f'{platform.processor() or platform.machine()}'}
    (saida / 'tabu_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n',
                                          encoding='utf-8')
    with open(saida / 'tabu.csv', 'w', encoding='utf-8', newline='') as f, Pool(args.processos) as pool:
        escritor = csv.DictWriter(f, fieldnames=tabelas.COLUNAS)
        escritor.writeheader()
        print(f'{len(tarefas)} instâncias, {args.execucoes} execuções cada ({args.processos} processo(s)).')
        for i, (linha, inicial) in enumerate(pool.imap_unordered(rodar, tarefas), 1):
            escritor.writerow(linha)
            f.flush()
            print(f'[{i:3}/{len(tarefas)}] {linha["instância"]:20} T1={linha["cores_t1"]:>3} '
                  f'B&B={linha["cores_bb"]:>3} tabu={linha["tabu_melhor"]:>3} ({linha["tabu_média"]}) '
                  f'bks={linha["bks"]:>3} {linha["tempo_médio_s"]:>8}s', flush=True)
            if str(inicial) != str(linha['cores_t1']):
                print(f'  AVISO: a solução inicial ({inicial} cores) difere do valor do T1 '
                      f'({linha["cores_t1"]}).', flush=True)

    tabelas.gerar(saida, tex=saida.resolve() == SAIDA_PADRAO.resolve())
    print(f'\nResultados salvos em {saida / "tabu.csv"} e {saida / "tabela_tabu.md"}')


if __name__ == '__main__':
    main()
