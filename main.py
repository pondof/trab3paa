"""Interface: escolhe uma instância, roda a busca tabu (várias execuções, cada uma com uma
semente), mostra o relatório na tela e o salva em resultados/. O relatório compara a busca
tabu com a heurística do Trabalho 1 e com o branch and bound do Trabalho 2, usando os
valores publicados nos relatórios desses trabalhos (resultados/anteriores/).

Uso:
  python main.py                                   # menu: conjunto e depois instância
  python main.py instancias/exemplo/toy.txt        # roda direto a instância indicada
  python main.py <arquivo> --execucoes 10          # número de execuções da busca tabu
  python main.py <arquivo> --semente 1 --limite 60 # primeira semente e limite (s) por execução
  python main.py <arquivo> --max-sem-melhora 20000 # critério de parada mais curto (demonstração)
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import dados
from sgcp import ler_instancia, validar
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


def executar(inst, execucoes, semente, limite_s, max_sem_melhora):
    """Roda a busca tabu várias vezes e valida cada solução."""
    rodadas = []
    for i in range(execucoes):
        print(f'Execução {i + 1}/{execucoes} (semente {semente + i}):')
        r = busca_tabu(inst, semente + i, limite_s, max_sem_melhora=max_sem_melhora, verboso=True)
        r['erros'] = validar(inst, r['representantes'], r['cores'])
        rodadas.append(r)
    return rodadas


def relatorio(caminho, inst, rodadas, ref, t1, t2, semente, limite_s, max_sem_melhora):
    """Monta o texto do relatório."""
    k = inst['k']
    valores = [r['n_cores'] for r in rodadas]
    melhor_valor = min(valores)
    melhor = next(r for r in rodadas if r['n_cores'] == melhor_valor)
    media = sum(valores) / len(valores)
    tempo_medio = sum(r['tempo_ms'] for r in rodadas) / len(rodadas) / 1000
    invalidas = sum(1 for r in rodadas if r['erros'])
    bks, exata = dados.melhor_conhecida(melhor_valor, ref, t2)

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
        f'Parâmetros: max_sem_melhora = {max_sem_melhora}, a = {A}, alfa = {ALFA}',
        'Referência da literatura: ' + ('não há' if ref is None else
                                       f'{ref["valor"]} ({"ótimo" if ref["otimo"] == "sim" else "melhor conhecido"})'),
        '',
        f'{"Método":<40}{"Cores":>6}{"Tempo (s)":>12}  Observação',
    ]
    if t1:
        linhas.append(f'{"Heurística gulosa (relatório do T1)":<40}{t1["cores_guloso"]:>6}'
                      f'{float(t1["tempo_ms"]) / 1000:>12.4f}  outra máquina (ver relatório do T1)')
    if t2:
        obs = 'ótimo provado' if t2['ótimo'] == 'sim' else f'sem prova; limite inferior = {t2["lb"]}'
        linhas.append(f'{"Branch and bound (relatório do T2)":<40}{t2["cores_bb"]:>6}'
                      f'{float(t2["tempo_s"]):>12.3f}  {obs}')
    linhas += [
        f'{"Busca tabu (melhor execução)":<40}{melhor_valor:>6}{melhor["tempo_ms"] / 1000:>12.3f}  '
        f'{status(melhor["erros"])}',
        '',
        f'Busca tabu ({len(rodadas)} execuções):',
        f'  solução inicial (guloso do T1): {melhor["cores_inicial"]} cores'
        + ('' if not t1 or int(t1['cores_guloso']) == melhor['cores_inicial'] else
           f'  (ATENÇÃO: o relatório do T1 traz {t1["cores_guloso"]})'),
        f'  melhor valor: {melhor_valor}   média: {media:.2f}   pior: {max(valores)}',
        f'  execuções que chegaram ao melhor valor: {valores.count(melhor_valor)} de {len(rodadas)}',
        f'  tempo médio por execução: {tempo_medio:.3f} s',
        f'  soluções inválidas: {invalidas}',
        f'  melhor solução conhecida (BKS): {bks} ({"exata" if exata else "heurística"}; menor valor '
        'entre literatura, B&B do T2 e busca tabu)',
        f'  afastamento para a BKS: melhor {100 * (melhor_valor - bks) / bks:.2f}%, '
        f'média {100 * (media - bks) / bks:.2f}%',
    ]
    if ref is not None:
        v = int(ref['valor'])
        linhas.append(f'  afastamento para a literatura ({v}): melhor {100 * (melhor_valor - v) / v:.2f}%, '
                      f'média {100 * (media - v) / v:.2f}%')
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
    parser.add_argument('--max-sem-melhora', type=int, default=MAX_SEM_MELHORA,
                        help=f'iterações sem melhora antes de desistir de c cores (padrão {MAX_SEM_MELHORA})')
    args = parser.parse_args()

    if args.instancia:
        caminho = Path(args.instancia)
        if not caminho.is_file():
            sys.exit(f'Arquivo não encontrado: {caminho}')
    else:
        caminho = menu()

    inst = ler_instancia(caminho)
    nome = inst['nome']
    print(f'\nResolvendo {nome} com busca tabu ({args.execucoes} execuções)...')
    rodadas = executar(inst, args.execucoes, args.semente, args.limite, args.max_sem_melhora)
    texto = relatorio(caminho, inst, rodadas, dados.referencias().get(nome), dados.trabalho1().get(nome),
                      dados.trabalho2().get(nome), args.semente, args.limite, args.max_sem_melhora)
    print('\n' + texto)

    Path('resultados').mkdir(exist_ok=True)
    saida = Path('resultados', f'{nome}_{datetime.now():%Y%m%d-%H%M%S}.txt')
    saida.write_text(texto + '\n', encoding='utf-8')
    print(f'\nRelatório salvo em {saida}')


if __name__ == '__main__':
    main()
