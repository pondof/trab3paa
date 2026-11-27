"""Tabelas a partir dos resultados, sem executar nenhum algoritmo.

Lê resultados/tabu.csv e resultados/tabu_info.json (gerados por experimentos.py) e os dados
dos trabalhos anteriores e da literatura (resultados/anteriores/, via dados.py). Gera:
  - resultados/tabela_tabu.md: resumos e tabela completa, instância por instância;
  - relatorio/tabelas/apendice.tex: tabela por instância do apêndice do relatório;
  - relatorio/tabelas/fritz.tex: comparação com as meta-heurísticas publicadas por Fritz (2013).

Uso (na pasta do projeto):
  python tabelas.py
"""

import argparse
import json
import re
from datetime import datetime
from math import comb
from pathlib import Path

import csv

import dados

PASTA = Path(__file__).parent
PASTA_TEX = PASTA / 'relatorio' / 'tabelas'
COLUNAS = ['conjunto', 'instância', 'n', 'm', 'k', 'cores_t1', 'cores_bb', 'bb_ótimo', 'tempo_bb_s',
           'literatura', 'lit_ótimo', 'bks', 'bks_tipo', 'tabu_melhor', 'tabu_média', 'tabu_pior',
           'acertos', 'acertos_bks', 'gap_melhor', 'gap_média', 'tempo_médio_s', 'tempo_até_melhor_s',
           'válido']
ORDEM_CONJUNTOS = ['random', 'nsfnet', 'ring']
AVISO_RING = ('Em ring, os arquivos ring_n{10,15,20}p1.0s{1..5} são cinco cópias idênticas de três '
              'instâncias (como notam Furini, Malaguti & Santini, 2018); as médias de ring contam '
              'cada uma dessas três instâncias cinco vezes.')
COPIA = re.compile(r'ring_n\d+p1\.0s[2-5]$')   # cópias de ring_n{10,15,20}p1.0s1


# ---------------------------------------------------------------------------
# leitura e formatação

def ler_resultados(pasta):
    """(linhas de tabu.csv, informações do experimento)."""
    with open(Path(pasta, 'tabu.csv'), encoding='utf-8', newline='') as f:
        linhas = list(csv.DictReader(f))
    info_arq = Path(pasta, 'tabu_info.json')
    info = json.loads(info_arq.read_text(encoding='utf-8')) if info_arq.is_file() else {}
    return linhas, info


def num(x, casas=2):
    return f'{x:.{casas}f}'.replace('.', ',')


def media(ls, coluna, casas=2):
    return num(sum(float(l[coluna]) for l in ls) / len(ls), casas) if ls else ''


def chave(l):
    """Ordem natural das instâncias: conjunto e depois os números do nome."""
    numeros = tuple(float(x) for x in re.findall(r'\d+(?:\.\d+)?', l['instância'].replace('_s', '_')))
    return ORDEM_CONJUNTOS.index(l['conjunto']), numeros


def grupo_random(nome):
    """(n, p) de uma instância random, como n90p5t2s1 -> (90, 0.5)."""
    m = re.match(r'n(\d+)p(\d)t2s\d+$', nome)
    return int(m.group(1)), int(m.group(2)) / 10


def teste_sinal(vitorias, derrotas):
    """p-valor bilateral do teste do sinal (binomial exato, empates descartados)."""
    n = vitorias + derrotas
    if n == 0:
        return 1.0
    cauda = sum(comb(n, i) for i in range(min(vitorias, derrotas) + 1)) / 2 ** n
    return min(1.0, 2 * cauda)


def contar(linhas, a, b):
    """(a < b, a = b, a > b) sobre as linhas, com as colunas a e b inteiras."""
    pares = [(int(l[a]), int(l[b])) for l in linhas]
    return (sum(x < y for x, y in pares), sum(x == y for x, y in pares), sum(x > y for x, y in pares))


def tabela_md(tabela):
    texto = ['| ' + ' | '.join(str(c) for c in linha) + ' |' for linha in tabela]
    texto.insert(1, '|' + '---|' * len(tabela[0]))
    return texto


# ---------------------------------------------------------------------------
# tabelas

def resumo(linhas, execucoes):
    """Médias por conjunto (a primeira linha é o cabeçalho)."""
    tabela = [['Conjunto', 'Inst.', 'BKS exata', 'Cores T1', 'Cores B&B', 'Tabu melhor', 'Tabu média',
               'Tabu x B&B (melhor/igual/pior)', 'Tabu = BKS', 'Gap melhor (%)', 'Gap média (%)',
               f'Acertos (de {execucoes})', 'Com lit.', 'Tabu = lit.', 'Tempo tabu (s)', 'Tempo B&B (s)']]
    conjuntos = sorted({l['conjunto'] for l in linhas})   # mesma ordem das tabelas do relatório
    for conjunto in conjuntos + ['total']:
        ls = [l for l in linhas if conjunto in ('total', l['conjunto'])]
        com_bb = [l for l in ls if l['cores_bb'] != '']
        com_lit = [l for l in ls if l['literatura'] != '']
        tabela.append([
            '**total**' if conjunto == 'total' else conjunto, str(len(ls)),
            str(sum(l['bks_tipo'] == 'exata' for l in ls)),
            media(ls, 'cores_t1'), media(com_bb, 'cores_bb'),
            media(ls, 'tabu_melhor'), media(ls, 'tabu_média'),
            '/'.join(str(x) for x in contar(com_bb, 'tabu_melhor', 'cores_bb')),
            str(sum(int(l['tabu_melhor']) == int(l['bks']) for l in ls)),
            media(ls, 'gap_melhor'), media(ls, 'gap_média'), media(ls, 'acertos', 1),
            str(len(com_lit)), str(sum(int(l['tabu_melhor']) == int(l['literatura']) for l in com_lit)),
            media(ls, 'tempo_médio_s', 3), media(com_bb, 'tempo_bb_s', 3)])
    return tabela


def comparacao_t2(linhas, t2):
    """Busca tabu contra o limite superior inicial (guloso iterado) e contra o resultado final
    do B&B do Trabalho 2, por conjunto, com o teste do sinal contra o B&B."""
    for l in linhas:
        l['_ub0'] = t2[l['instância']]['ub_inicial']
    tabela = [['Conjunto', 'Inst.', 'Tabu x UB0 do T2 (melhor/igual/pior)', 'Tabu x B&B (melhor/igual/pior)',
               'Teste do sinal x B&B (p)']]
    conjuntos = sorted({l['conjunto'] for l in linhas})   # mesma ordem das tabelas do relatório
    for conjunto in conjuntos + ['total']:
        ls = [l for l in linhas if conjunto in ('total', l['conjunto'])]
        ub0 = contar(ls, 'tabu_melhor', '_ub0')
        bb = contar(ls, 'tabu_melhor', 'cores_bb')
        tabela.append(['**total**' if conjunto == 'total' else conjunto, str(len(ls)),
                       '/'.join(map(str, ub0)), '/'.join(map(str, bb)), f'{teste_sinal(bb[0], bb[2]):.1e}'])
    return tabela


def comparacao_fritz(linhas, fritz):
    """Por grupo random de Fritz (2013): os valores publicados e as médias dos três trabalhos.
    O grupo n=90, p=0,5 aparece nas duas séries de Fritz e é mostrado uma vez, com os dois
    valores do Hybrid-PCP."""
    por_grupo = {}
    for l in linhas:
        if l['conjunto'] == 'random':
            por_grupo.setdefault(grupo_random(l['instância']), []).append(l)
    vistos, saida = {}, []
    for f in fritz:
        g = (int(f['n']), float(f['p']))
        if g in vistos:                      # segunda aparição de n=90, p=0,5
            vistos[g]['hybrid'].append(float(f['hybrid_pcp']))
            continue
        ls = por_grupo.get(g, [])
        linha = {'n': g[0], 'p': g[1], 'bc_lb': f['bc_lb'], 'bc_ub': f['bc_ub'],
                 'onestep': float(f['onestep']), 'hibrida_constr': float(f['hibrida_constr']),
                 'ma2': float(f['ma2']), 'hybrid': [float(f['hybrid_pcp'])], 'inst': len(ls)}
        for coluna, nome in [('cores_t1', 't1'), ('cores_bb', 'bb'), ('tabu_melhor', 'tabu_melhor'),
                             ('tabu_média', 'tabu_media'), ('bks', 'bks')]:
            linha[nome] = sum(float(l[coluna]) for l in ls) / len(ls) if ls else None
        vistos[g] = linha
        saida.append(linha)
    return saida


def resumo_fritz(grupos):
    """Quantos grupos a média da busca tabu empata ou supera cada método publicado."""
    ok = [g for g in grupos if g['tabu_media'] is not None]
    return {
        'grupos': len(ok),
        'hybrid': sum(g['tabu_media'] <= min(g['hybrid']) + 1e-9 for g in ok),
        'ma2': sum(g['tabu_media'] <= g['ma2'] + 1e-9 for g in ok),
        'onestep': sum(g['tabu_media'] <= g['onestep'] + 1e-9 for g in ok),
    }


def fritz_md(grupos):
    tabela = [['n', 'p', 'B&C LB', 'B&C UB', 'Onestep-CD', 'Híbrida (constr.)', 'MA2', 'Hybrid-PCP',
               'T1', 'B&B (T2)', 'Tabu melhor', 'Tabu média', 'BKS']]
    for g in grupos:
        if g['tabu_media'] is None:
            continue
        tabela.append([g['n'], num(g['p'], 1), g['bc_lb'], g['bc_ub'], num(g['onestep']),
                       num(g['hibrida_constr']), num(g['ma2']), ' / '.join(num(h) for h in g['hybrid']),
                       num(g['t1']), num(g['bb']), num(g['tabu_melhor']), num(g['tabu_media']),
                       num(g['bks'])])
    return tabela_md(tabela)


def fritz_tex(grupos):
    linhas = [
        '% Gerado por tabelas.py a partir de resultados/tabu.csv e resultados/anteriores/. Não editar.',
        '\\begin{tabular}{rrrrrrrrrrr}',
        '  \\toprule',
        '  & & \\multicolumn{2}{c}{B\\&C} & \\multicolumn{3}{c}{Publicados \\cite{fritz2013}} '
        '& \\multicolumn{3}{c}{Nossos trabalhos} & \\\\',
        '  \\cmidrule(lr){3-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}',
        '  $n$ & $p$ & LB & UB & Onestep-CD & MA2 & Hybrid-PCP & T1 & B\\&B & Tabu & $\\BKS$ \\\\',
        '  \\midrule',
    ]
    for g in grupos:
        if g['tabu_media'] is None:
            continue
        hybrid = '\\,/\\,'.join(num(h) for h in g['hybrid'])
        linhas.append(f"  {g['n']} & {num(g['p'], 1)} & {g['bc_lb']} & {g['bc_ub']} & {num(g['onestep'])} & "
                      f"{num(g['ma2'])} & {hybrid} & {num(g['t1'])} & {num(g['bb'])} & "
                      f"{num(g['tabu_media'])} & {num(g['bks'])} \\\\")
    linhas += ['  \\bottomrule', '\\end{tabular}']
    return '\n'.join(linhas) + '\n'


def distintas_com_otimo(linhas):
    """Instâncias distintas (sem as cópias de ring_n*p1.0) com ótimo publicado, e em quantas
    a melhor execução da busca tabu chegou a ele."""
    ls = [l for l in linhas if l['lit_ótimo'] == 'sim' and not COPIA.match(l['instância'])]
    return len(ls), sum(int(l['tabu_melhor']) == int(l['literatura']) for l in ls)


def apendice_tex(linhas, t2):
    """longtable com uma linha por instância."""
    nomes = {'random': 'random', 'nsfnet': 'nsfnet', 'ring': 'ring'}
    cab = ('  Instância & $n$ & $k$ & $\\BKS$ & T1 & B\\&B & $\\LB$ & Melhor & Média & Pior & Ac. & '
           'Gap M. & Gap m. & Tempo (s) \\\\')
    texto = [
        '% Gerado por tabelas.py a partir de resultados/tabu.csv e resultados/anteriores/. Não editar.',
        '{\\scriptsize\\setlength{\\tabcolsep}{2.6pt}',
        '\\begin{longtable}{lrrrrrrrrrrrrr}',
        '  \\caption{Resultados por instância. $\\BKS$: melhor solução conhecida (com * quando não há ótimo '
        'provado); T1: heurística do Trabalho 1; B\\&B e $\\LB$: solução e limite inferior do Trabalho 2 '
        '(60~s); Melhor, Média e Pior: das 10 execuções da busca tabu; Ac.: execuções que chegaram ao '
        'melhor valor; Gap M. e Gap m.: afastamento (\\%) do melhor valor e da média para a $\\BKS$; '
        'Tempo: tempo médio por execução da busca tabu.}\\label{tab:apendice}\\\\',
        '  \\toprule', cab, '  \\midrule', '  \\endfirsthead',
        '  \\toprule', cab, '  \\midrule', '  \\endhead',
        '  \\bottomrule', '  \\endfoot',
    ]
    atual = None
    for l in sorted(linhas, key=chave):
        if l['conjunto'] != atual:
            atual = l['conjunto']
            texto.append(f'  \\multicolumn{{14}}{{l}}{{\\textbf{{{nomes[atual]}}}}} \\\\')
        b = t2.get(l['instância'], {})
        bks = l['bks'] + ('*' if l['bks_tipo'] != 'exata' else '')
        nome = l['instância'].replace('_', '\\_')
        texto.append(
            f"  \\texttt{{{nome}}} & {l['n']} & {l['k']} & {bks} & {l['cores_t1']} & {l['cores_bb']} & "
            f"{b.get('lb', '')} & {l['tabu_melhor']} & {num(float(l['tabu_média']))} & {l['tabu_pior']} & "
            f"{l['acertos']} & {num(float(l['gap_melhor']))} & {num(float(l['gap_média']))} & "
            f"{num(float(l['tempo_médio_s']))} \\\\")
    texto += ['\\end{longtable}}']
    return '\n'.join(texto) + '\n'


# ---------------------------------------------------------------------------
# saída

def salvar_md(linhas, info, t2, fritz, destino):
    linhas = sorted(linhas, key=chave)
    execucoes = info.get('execucoes', 10)
    grupos = comparacao_fritz(linhas, fritz)
    rf = resumo_fritz(grupos)
    distintas, iguais = distintas_com_otimo(linhas)
    texto = [
        '# Resultados da busca tabu', '',
        f'Gerado por `python tabelas.py` em {datetime.now():%Y-%m-%d %H:%M}, a partir de '
        f'`resultados/tabu.csv` (experimento de {info.get("data", "?")}).', '',
        f'- Busca tabu: {execucoes} execuções por instância (sementes 1 a {execucoes}), limite de '
        f'{info.get("limite_s", 60):g} s por execução; max_sem_melhora = {info.get("max_sem_melhora", "?")}, '
        f'a = {info.get("a", "?")}, alfa = {info.get("alfa", "?")}; processos em paralelo: '
        f'{info.get("processos", "?")}.',
        f'- Plataforma: {info.get("plataforma", "?")}.',
        '- T1 = heurística gulosa do Trabalho 1 e B&B = branch and bound do Trabalho 2 (60 s por '
        'instância): dados publicados nos relatórios desses trabalhos, em `resultados/anteriores/` '
        '(origem em `resultados/anteriores/README.md`).',
        '- literatura = valor de `instancias/referencias.csv` (Furini et al., 2018; lit_ótimo = `não` '
        'quando é só o melhor conhecido).',
        '- bks = melhor solução conhecida = menor valor entre literatura, B&B e busca tabu; bks_tipo = '
        '`exata` quando há ótimo provado (na literatura ou pelo B&B).',
        '- tabu_melhor / tabu_média / tabu_pior = melhor, média e pior valor das execuções; acertos = '
        'execuções que chegaram a tabu_melhor; acertos_bks = execuções que chegaram à bks.',
        '- gap = 100 · (valor − bks) / bks; tempo_médio_s = tempo médio por execução; '
        'tempo_até_melhor_s = tempo médio até encontrar a solução final.',
        '', '## Resumo por conjunto', ''] + tabela_md(resumo(linhas, execucoes))
    if any(l['conjunto'] == 'ring' for l in linhas):
        texto += ['', AVISO_RING]
    texto += ['', '## Comparação com o Trabalho 2', '',
              'UB0 = limite superior inicial do B&B (heurística do T1 seguida do guloso iterado). '
              'O teste do sinal é bilateral e descarta os empates.', '']
    texto += tabela_md(comparacao_t2(linhas, t2))
    if grupos and rf['grupos']:
        texto += ['', '## Meta-heurísticas publicadas (Fritz, 2013), instâncias random', '',
                  'Médias por grupo de cinco instâncias. B&C = branch-and-cut de Frota et al. (2010); '
                  'MA2 = algoritmo memético de Pop, Hu & Raidl (2013); Hybrid-PCP = Fritz (2013). Os '
                  'valores publicados vêm das Tabelas 6.1, 6.39 e 6.40 de Fritz; em n = 90, p = 0,5 o '
                  'Hybrid-PCP tem um valor em cada tabela.', '']
        texto += fritz_md(grupos)
        texto += ['', f'A média da busca tabu empata ou supera o Hybrid-PCP em {rf["hybrid"]} de '
                  f'{rf["grupos"]} grupos, o MA2 em {rf["ma2"]} e o Onestep-CD em {rf["onestep"]}.']
    texto += ['', '## Instâncias distintas com ótimo publicado', '',
              f'Sem as cópias de `ring_n*p1.0`, {distintas} instâncias têm ótimo publicado; a melhor '
              f'execução da busca tabu chega a ele em {iguais}.']
    texto += ['', '## Todas as instâncias', '']
    texto += tabela_md([COLUNAS] + [[l[c] for c in COLUNAS] for l in linhas])
    Path(destino).write_text('\n'.join(texto) + '\n', encoding='utf-8')


def gerar(pasta='resultados', tex=True):
    """Gera o Markdown em <pasta> e, se tex, os fragmentos LaTeX do relatório."""
    linhas, info = ler_resultados(pasta)
    t2, fritz = dados.trabalho2(), dados.fritz()
    salvar_md(linhas, info, t2, fritz, Path(pasta, 'tabela_tabu.md'))
    if tex:
        PASTA_TEX.mkdir(parents=True, exist_ok=True)
        (PASTA_TEX / 'apendice.tex').write_text(apendice_tex(linhas, t2), encoding='utf-8')
        (PASTA_TEX / 'fritz.tex').write_text(fritz_tex(comparacao_fritz(linhas, fritz)), encoding='utf-8')
    return linhas


def main():
    parser = argparse.ArgumentParser(description='Gera as tabelas a partir de resultados/tabu.csv.')
    parser.add_argument('--entrada', default='resultados', help='pasta com tabu.csv (padrão: resultados)')
    parser.add_argument('--sem-tex', action='store_true', help='não gera os fragmentos LaTeX')
    args = parser.parse_args()
    linhas = gerar(args.entrada, tex=not args.sem_tex)
    print('\n'.join(tabela_md(resumo(linhas, ler_resultados(args.entrada)[1].get('execucoes', 10)))))
    print(f'\nTabelas salvas em {Path(args.entrada, "tabela_tabu.md")}'
          + ('' if args.sem_tex else f' e {PASTA_TEX.relative_to(PASTA)}/'))


if __name__ == '__main__':
    main()
