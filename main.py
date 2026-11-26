"""Interface: escolhe uma instância, roda a heurística do Trabalho 1 e a busca tabu
(várias execuções, cada uma com uma semente), mostra o relatório na tela e o salva em
resultados/.

Uso:
  python main.py                                   # menu: conjunto e depois instância
  python main.py instancias/exemplo/toy.txt        # roda direto a instância indicada
  python main.py <arquivo> --execucoes 10          # número de execuções da busca tabu
  python main.py <arquivo> --semente 1 --limite 60 # primeira semente e limite (s) por execução
"""

import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

from sgcp import ler_instancia, guloso_classes, validar
from meta import busca_tabu, MAX_SEM_MELHORA, A, ALFA

CONJUNTOS = ['exemplo', 'random', 'nsfnet', 'ring']


def escolher(titulo, opcoes):
    """Mostra as opções numeradas e devolve a escolhida."""
    print(f'\n{titulo}')
    for i, opcao in enumerate(opcoes, 1):
        print(f'  {i:3}. {opcao}')
    while True:
        resposta = input('Número: ').strip()
        if resposta.isdigit() and 1 <= int(resposta) <= len(opcoes):
            return opcoes[int(resposta) - 1]
        print(f'Digite um número de 1 a {len(opcoes)}.')


def menu():
    """Menu em dois níveis: conjunto e depois instância. Devolve o caminho do arquivo."""
    conjunto = escolher('Conjunto de instâncias:', CONJUNTOS)
    arquivos = sorted(Path('instancias', conjunto).glob('*.txt'))
    nome = escolher(f'Instâncias de {conjunto}:', [a.stem for a in arquivos])
    return Path('instancias', conjunto, nome + '.txt')


def densidade(inst):
    """Densidade do grafo: 2m / (n(n-1))."""
    n, m = inst['n'], inst['m']
    return 2 * m / (n * (n - 1)) if n > 1 else 0


def referencia(nome):
    """(valor, é_ótimo) de instancias/referencias.csv, ou None se a instância não estiver lá."""
    caminho = Path('instancias', 'referencias.csv')
    if caminho.is_file():
        with open(caminho, encoding='utf-8', newline='') as f:
            for linha in csv.DictReader(f):
                if linha['instancia'] == nome:
                    return int(linha['valor']), linha['otimo'] == 'sim'
    return None


def executar(inst, execucoes, semente, limite_s):
    """Roda a heurística do Trabalho 1 uma vez e a busca tabu várias vezes."""
    inicio = time.perf_counter()
    reps_h, cores_h = guloso_classes(inst)
    ms_h = (time.perf_counter() - inicio) * 1000
    rodadas = []
    for i in range(execucoes):
        print(f'Execução {i + 1}/{execucoes} (semente {semente + i}):')
        r = busca_tabu(inst, semente + i, limite_s, verboso=True)
        r['erros'] = validar(inst, r['representantes'], r['cores'])
        rodadas.append(r)
    return (reps_h, cores_h, ms_h, validar(inst, reps_h, cores_h)), rodadas


def relatorio(caminho, inst, heuristica, rodadas, ref, semente, limite_s):
    """Monta o texto do relatório."""
    k = inst['k']
    _, cores_h, ms_h, erros_h = heuristica
    valores = [r['n_cores'] for r in rodadas]
    melhor_valor = min(valores)
    melhor = next(r for r in rodadas if r['n_cores'] == melhor_valor)
    media = sum(valores) / len(valores)
    tempo_medio = sum(r['tempo_ms'] for r in rodadas) / len(rodadas) / 1000
    invalidas = sum(1 for r in rodadas if r['erros'])

    def status(e):
        return 'válida' if not e else f'INVÁLIDA ({len(e)} erros; 1º: {e[0]})'

    linhas = [
        'Coloração Seletiva de Grafos (SGCP) - busca tabu',
        f'Data: {datetime.now():%Y-%m-%d %H:%M:%S}',
        '',
        f'Instância: {inst["nome"]} ({caminho})',
        f'n = {inst["n"]} vértices, m = {inst["m"]} arestas, k = {k} grupos, '
        f'densidade = {densidade(inst):.4f}',
        f'Busca tabu: {len(rodadas)} execuções (sementes {semente} a {semente + len(rodadas) - 1}), '
        f'limite de {limite_s:g} s por execução',
        f'Parâmetros: max_sem_melhora = {MAX_SEM_MELHORA}, a = {A}, alfa = {ALFA}',
        'Referência da literatura: ' + ('não há' if ref is None else
                                       f'{ref[0]} ({"ótimo" if ref[1] else "melhor conhecido"})'),
        '',
        f'{"Método":<28}{"Cores":>6}{"Tempo (ms)":>14}  Validação',
        f'{"Heurística (Trabalho 1)":<28}{max(cores_h[1:]):>6}{ms_h:>14.3f}  {status(erros_h)}',
        f'{"Busca tabu (melhor)":<28}{melhor_valor:>6}{melhor["tempo_ms"]:>14.3f}  {status(melhor["erros"])}',
        '',
        f'Busca tabu ({len(rodadas)} execuções):',
        f'  melhor valor: {melhor_valor}   média: {media:.2f}   pior: {max(valores)}',
        f'  execuções que chegaram ao melhor valor: {valores.count(melhor_valor)} de {len(rodadas)}',
        f'  tempo médio: {tempo_medio:.3f} s   cores da solução inicial (guloso): {melhor["cores_inicial"]}',
        f'  soluções inválidas: {invalidas}',
    ]
    if ref is not None:
        linhas.append(f'  afastamento da referência ({ref[0]}): melhor {100 * (melhor_valor - ref[0]) / ref[0]:.2f}%, '
                      f'média {100 * (media - ref[0]) / ref[0]:.2f}%')
    linhas += ['', f'  {"Execução":>8}{"Semente":>9}{"Cores":>7}{"Tempo (s)":>11}{"Até a melhor (s)":>18}']
    for i, r in enumerate(rodadas):
        linhas.append(f'  {i + 1:>8}{semente + i:>9}{r["n_cores"]:>7}{r["tempo_ms"] / 1000:>11.3f}'
                      f'{r["tempo_melhor_ms"] / 1000:>18.3f}')

    if melhor['erros']:
        linhas += ['', 'A melhor solução da busca tabu não passou pelo validador.']
        return '\n'.join(linhas)

    representantes, cores = melhor['representantes'], melhor['cores']
    linhas += ['', 'Melhor solução (busca tabu)',
               f'Valor (número de cores = trabalhadores): {len(set(cores[1:]))}',
               '', f'{"Grupo":>6}{"Representante":>15}{"Cor":>6}']
    for g in range(1, k + 1):
        linhas.append(f'{g:>6}{representantes[g]:>15}{cores[g]:>6}')
    linhas += ['', 'Tarefas (vértices) de cada trabalhador (cor):']
    tarefas = {}
    for g in range(1, k + 1):
        tarefas.setdefault(cores[g], []).append(representantes[g])
    for cor in sorted(tarefas):
        qtd = len(tarefas[cor])
        lista = ', '.join(str(v) for v in tarefas[cor])
        linhas.append(f'  Trabalhador {cor} ({qtd} {"tarefa" if qtd == 1 else "tarefas"}): {lista}')
    return '\n'.join(linhas)


def main():
    parser = argparse.ArgumentParser(description='SGCP: busca tabu.')
    parser.add_argument('instancia', nargs='?', help='arquivo da instância (sem ele, abre o menu)')
    parser.add_argument('--execucoes', type=int, default=5, help='execuções da busca tabu (padrão 5)')
    parser.add_argument('--semente', type=int, default=1, help='semente da primeira execução (padrão 1)')
    parser.add_argument('--limite', type=float, default=60,
                        help='limite de tempo por execução, em segundos (padrão 60)')
    args = parser.parse_args()

    if args.instancia:
        caminho = Path(args.instancia)
        if not caminho.is_file():
            sys.exit(f'Arquivo não encontrado: {caminho}')
    else:
        caminho = menu()

    inst = ler_instancia(caminho)
    print(f'\nResolvendo {inst["nome"]} com busca tabu ({args.execucoes} execuções)...')
    heuristica, rodadas = executar(inst, args.execucoes, args.semente, args.limite)
    texto = relatorio(caminho, inst, heuristica, rodadas, referencia(inst['nome']),
                      args.semente, args.limite)
    print('\n' + texto)

    Path('resultados').mkdir(exist_ok=True)
    saida = Path('resultados', f'{inst["nome"]}_{datetime.now():%Y%m%d-%H%M%S}.txt')
    saida.write_text(texto + '\n', encoding='utf-8')
    print(f'\nRelatório salvo em {saida}')


if __name__ == '__main__':
    main()
