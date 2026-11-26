"""Execução em lote: roda a heurística do Trabalho 1 e a busca tabu (várias execuções,
uma por semente) em todas as instâncias da literatura e compara com o branch and bound
do Trabalho 2 e com os valores publicados.

Uso (na pasta do projeto):
  python experimentos.py                          # 10 execuções por instância, 1 processo
  python experimentos.py --execucoes 10 --processos 6
  python experimentos.py --conjuntos random nsfnet

Lê resultados/bb_t2.csv (B&B do Trabalho 2, 60 s por instância) e
instancias/referencias.csv. Gera resultados/tabu.csv (uma linha por instância, gravada
assim que ela termina) e resultados/tabela_tabu.md (resumo por conjunto e tabela completa).
"""

import argparse
import csv
import platform
import time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from sgcp import ler_instancia, guloso_classes, validar
from meta import busca_tabu, MAX_SEM_MELHORA, A, ALFA

REFERENCIAS = Path('instancias', 'referencias.csv')
BB_T2 = Path('resultados', 'bb_t2.csv')
CSV_SAIDA = Path('resultados', 'tabu.csv')
MD_SAIDA = Path('resultados', 'tabela_tabu.md')
COLUNAS = ['conjunto', 'instância', 'n', 'm', 'k', 'cores_t1', 'cores_bb', 'bb_ótimo', 'tempo_bb_s',
           'literatura', 'lit_ótimo', 'bks', 'bks_tipo', 'tabu_melhor', 'tabu_média', 'tabu_pior',
           'acertos', 'acertos_bks', 'gap_melhor', 'gap_média', 'tempo_médio_s', 'tempo_até_melhor_s',
           'válido']
AVISO_RING = ('Em ring, os arquivos ring_n{10,15,20}p1.0s{1..5} são cinco cópias idênticas de três '
              'instâncias (como notam Furini, Malaguti & Santini, 2018); as médias de ring contam '
              'cada uma dessas três instâncias cinco vezes.')


def ler_tabela(caminho, chave):
    """{linha[chave]: linha} de um CSV, ou {} se o arquivo não existir."""
    if not caminho.is_file():
        return {}
    with open(caminho, encoding='utf-8', newline='') as f:
        return {linha[chave]: linha for linha in csv.DictReader(f)}


def rodar(tarefa):
    """Roda uma instância (em um processo separado quando --processos > 1)."""
    conjunto, caminho, execucoes, ref, bb = tarefa
    inst = ler_instancia(caminho)
    inicio = time.perf_counter()
    reps_h, cores_h = guloso_classes(inst)
    valido = not validar(inst, reps_h, cores_h)
    valores, tempos, ate_melhor = [], [], []
    for semente in range(1, execucoes + 1):
        r = busca_tabu(inst, semente)
        valido = valido and not validar(inst, r['representantes'], r['cores'])
        valores.append(r['n_cores'])
        tempos.append(r['tempo_ms'] / 1000)
        ate_melhor.append(r['tempo_melhor_ms'] / 1000)
    melhor, media = min(valores), sum(valores) / execucoes

    # melhor solução conhecida (BKS): menor valor entre literatura, B&B do T2 e busca tabu;
    # é "exata" quando há ótimo provado (na literatura ou pelo B&B)
    candidatos, exata = [melhor], False
    if ref:
        candidatos.append(int(ref['valor']))
    if bb:
        candidatos.append(int(bb['cores_bb']))
    bks = min(candidatos)
    if ref and ref['otimo'] == 'sim' and int(ref['valor']) == bks:
        exata = True
    if bb and bb['ótimo'] == 'sim' and int(bb['cores_bb']) == bks:
        exata = True

    return {'conjunto': conjunto, 'instância': inst['nome'], 'n': inst['n'], 'm': inst['m'],
            'k': inst['k'], 'cores_t1': max(cores_h[1:]),
            'cores_bb': bb['cores_bb'] if bb else '', 'bb_ótimo': bb['ótimo'] if bb else '',
            'tempo_bb_s': bb['tempo_s'] if bb else '',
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


def num(x, casas=2):
    return f'{x:.{casas}f}'.replace('.', ',')


def media(ls, coluna, casas=2):
    return num(sum(float(l[coluna]) for l in ls) / len(ls), casas) if ls else ''


def resumo(linhas, execucoes):
    """Médias por conjunto (a primeira linha é o cabeçalho)."""
    tabela = [['Conjunto', 'Inst.', 'BKS exata', 'Cores T1', 'Cores B&B', 'Tabu melhor', 'Tabu média',
               'Tabu x B&B (melhor/igual/pior)', 'Tabu = BKS', 'Gap melhor (%)', 'Gap média (%)',
               f'Acertos (de {execucoes})', 'Com lit.', 'Tabu = lit.', 'Tempo tabu (s)', 'Tempo B&B (s)']]
    conjuntos = list(dict.fromkeys(l['conjunto'] for l in linhas))
    for conjunto in conjuntos + ['total']:
        ls = [l for l in linhas if conjunto in ('total', l['conjunto'])]
        com_bb = [l for l in ls if l['cores_bb'] != '']
        com_lit = [l for l in ls if l['literatura'] != '']
        tabela.append([
            '**total**' if conjunto == 'total' else conjunto, str(len(ls)),
            str(sum(l['bks_tipo'] == 'exata' for l in ls)),
            media(ls, 'cores_t1'), media(com_bb, 'cores_bb'),
            media(ls, 'tabu_melhor'), media(ls, 'tabu_média'),
            '/'.join(str(sum(cmp(int(l['tabu_melhor']), int(l['cores_bb'])) for l in com_bb))
                     for cmp in (int.__lt__, int.__eq__, int.__gt__)),
            str(sum(int(l['tabu_melhor']) == int(l['bks']) for l in ls)),
            media(ls, 'gap_melhor'), media(ls, 'gap_média'), media(ls, 'acertos', 1),
            str(len(com_lit)), str(sum(int(l['tabu_melhor']) == int(l['literatura']) for l in com_lit)),
            media(ls, 'tempo_médio_s', 3), media(com_bb, 'tempo_bb_s', 3)])
    return tabela


def tabela_md(tabela):
    texto = ['| ' + ' | '.join(str(c) for c in linha) + ' |' for linha in tabela]
    texto.insert(1, '|' + '---|' * len(tabela[0]))
    return texto


def salvar_md(linhas, args):
    linhas = sorted(linhas, key=lambda l: (l['conjunto'], l['instância']))
    texto = [
        '# Resultados da busca tabu', '',
        f'Gerado por `python experimentos.py` em {datetime.now():%Y-%m-%d %H:%M}.', '',
        f'- Busca tabu: {args.execucoes} execuções por instância (sementes 1 a {args.execucoes}), '
        f'limite de 60 s por execução; max_sem_melhora = {MAX_SEM_MELHORA}, a = {A}, alfa = {ALFA}; '
        f'processos em paralelo: {args.processos}.',
        f'- Plataforma: Python {platform.python_version()}, {platform.system()} {platform.release()}, '
        f'{platform.processor() or platform.machine()}.',
        '- T1 = heurística gulosa do Trabalho 1; B&B = branch and bound do Trabalho 2 '
        '(60 s por instância, lido de `resultados/bb_t2.csv`).',
        '- literatura = valor de `instancias/referencias.csv` (Furini et al., 2018; lit_ótimo = `não` '
        'quando é só o melhor conhecido).',
        '- bks = melhor solução conhecida = menor valor entre literatura, B&B e busca tabu; bks_tipo = '
        '`exata` quando há ótimo provado (na literatura ou pelo B&B).',
        '- tabu_melhor / tabu_média / tabu_pior = melhor, média e pior valor das execuções; acertos = '
        'execuções que chegaram a tabu_melhor; acertos_bks = execuções que chegaram à bks.',
        '- gap = 100 · (valor − bks) / bks; tempo_médio_s = tempo médio por execução; '
        'tempo_até_melhor_s = tempo médio até encontrar a solução final.',
        '', '## Resumo por conjunto', ''] + tabela_md(resumo(linhas, args.execucoes))
    if any(l['conjunto'] == 'ring' for l in linhas):
        texto += ['', AVISO_RING]
    texto += ['', '## Todas as instâncias', '']
    texto += tabela_md([COLUNAS] + [[l[c] for c in COLUNAS] for l in linhas])
    MD_SAIDA.write_text('\n'.join(texto) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Experimentos da busca tabu para a SGCP.')
    parser.add_argument('--execucoes', type=int, default=10, help='execuções por instância (padrão 10)')
    parser.add_argument('--processos', type=int, default=1, help='instâncias em paralelo (padrão 1)')
    parser.add_argument('--conjuntos', nargs='+', default=['random', 'nsfnet', 'ring'])
    args = parser.parse_args()

    referencias = ler_tabela(REFERENCIAS, 'instancia')
    bb = ler_tabela(BB_T2, 'instância')
    tarefas = []
    for conjunto in args.conjuntos:
        for caminho in sorted(Path('instancias', conjunto).glob('*.txt')):
            tarefas.append((conjunto, str(caminho), args.execucoes,
                            referencias.get(caminho.stem), bb.get(caminho.stem)))
    # as maiores primeiro, para o paralelismo não terminar com uma instância longa sozinha
    tarefas.sort(key=lambda t: -Path(t[1]).stat().st_size)

    Path('resultados').mkdir(exist_ok=True)
    resultados = []
    with open(CSV_SAIDA, 'w', encoding='utf-8', newline='') as f, Pool(args.processos) as pool:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS)
        escritor.writeheader()
        print(f'{len(tarefas)} instâncias, {args.execucoes} execuções cada ({args.processos} processo(s)).')
        for i, linha in enumerate(pool.imap_unordered(rodar, tarefas), 1):
            escritor.writerow(linha)
            f.flush()
            resultados.append(linha)
            print(f'[{i:3}/{len(tarefas)}] {linha["instância"]:20} T1={linha["cores_t1"]:>3} '
                  f'B&B={linha["cores_bb"]:>3} tabu={linha["tabu_melhor"]:>3} ({linha["tabu_média"]}) '
                  f'bks={linha["bks"]:>3} {linha["tempo_médio_s"]:>8}s', flush=True)

    salvar_md(resultados, args)
    print('\n' + '\n'.join(tabela_md(resumo(resultados, args.execucoes))))
    print(f'\nTabelas salvas em {CSV_SAIDA} e {MD_SAIDA}')


if __name__ == '__main__':
    main()
