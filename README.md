# Coloração Seletiva de Grafos (SGCP): busca tabu

Trabalho 3 de Projeto e Análise de Algoritmos (BCC 2026.2): meta-heurística do tipo
*busca tabu* para a Coloração Seletiva de Grafos, também conhecida como *Partition
Coloring Problem* (PCP). Os resultados são comparados com a heurística gulosa do
Trabalho 1, com o *branch and bound* do Trabalho 2 e com os valores publicados na
literatura.

**Problema.** Dado um grafo G = (V, E) com os vértices divididos em k grupos,
escolher exatamente um vértice (representante) de cada grupo e colorir os
escolhidos com o menor número de cores, sem que dois vizinhos tenham a mesma cor.
Na metáfora do enunciado, os vértices são tarefas, os grupos são categorias, as
arestas ligam tarefas no mesmo horário e as cores são trabalhadores.

## Requisitos

Python 3.9 ou mais recente. Só a biblioteca padrão é usada: não há nada para
instalar. Os comandos abaixo são executados na pasta do projeto. No Windows, use
`python` (ou `py`) no lugar de `python3`.

## Como executar

```bash
python3 main.py                                   # menu: escolhe o conjunto e depois a instância
python3 main.py instancias/exemplo/toy.txt        # roda direto a instância indicada
python3 main.py instancias/random/n90p5t2s1.txt --execucoes 10 --semente 1 --limite 60
python3 ajuste.py --processos 6                   # ajuste de parâmetros
python3 experimentos.py --execucoes 10 --processos 6   # todas as instâncias + tabelas
python3 -m unittest testes                        # testes
```

`main.py` roda a heurística do Trabalho 1 uma vez e a busca tabu `--execucoes` vezes
(padrão 5), com as sementes `--semente`, `--semente`+1, … Durante cada execução, ele
mostra na tela o número de cores sempre que encontra uma solução melhor. No fim, mostra
um relatório com:

- os dados da instância;
- as cores e o tempo de cada método;
- o melhor valor, a média e o pior valor das execuções;
- quantas execuções chegaram ao melhor valor;
- o afastamento em relação à literatura;
- a validação;
- a melhor solução, com o representante e a cor de cada grupo e as tarefas de cada trabalhador, e o seu valor.

O mesmo relatório é salvo em `resultados/<instancia>_<AAAAMMDD-HHMMSS>.txt`.

`ajuste.py` roda uma grade pequena de parâmetros em 12 instâncias difíceis e grava
`resultados/ajuste.md`. Os valores escolhidos são os padrões em `meta.py`.

`experimentos.py` roda a heurística do Trabalho 1 e a busca tabu (10 execuções por
padrão) em todas as instâncias. Ele junta os resultados com os do *branch and bound*
do Trabalho 2 (`resultados/bb_t2.csv`, 60 s por instância) e com
`instancias/referencias.csv`. Grava `resultados/tabu.csv` e
`resultados/tabela_tabu.md`.

## Algoritmo

Implementado em `meta.py` (`busca_tabu`), no estilo do TabuCol de Hertz & de Werra
(1987), adaptado à seleção.

1. **Solução inicial.** Heurística gulosa do Trabalho 1 (`guloso_classes`).
2. **Redução de cores.** Depois de cada solução sem conflitos, a cor com menos grupos
   é retirada. Os grupos dessa cor recebem uma cor aleatória entre as que ficam, e a
   busca tabu tenta eliminar os conflitos com uma cor a menos.
3. **Busca tabu com c cores fixas** (`tabucol`).
   - **Objetivo:** minimizar o número de conflitos, isto é, de arestas entre representantes da mesma cor.
   - **Movimento:** escolhe um grupo em conflito e troca o seu representante e/ou a sua cor.
   - **Avaliação:** a matriz `gama[v][cor]` (representantes vizinhos de v com essa cor) avalia cada movimento em O(1) e é atualizada em O(grau).
   - **Lista tabu:** o par (vértice, cor) que sai fica tabu por `randint(0, a) + alfa·conflitos` iterações.
   - **Aspiração:** um movimento tabu é aceito se melhorar a melhor configuração.
4. **Parada.** O algoritmo para quando `max_sem_melhora` iterações seguidas não reduzem
   os conflitos com c cores, ou quando o limite de tempo (60 s) acaba. Devolve a última
   solução sem conflitos.

Toda solução passa pelo validador (`validar`, em `sgcp.py`) antes de ser mostrada ou
salva. As execuções são reprodutíveis: cada uma usa `random.Random(semente)`.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `meta.py` | busca tabu (Trabalho 3) |
| `sgcp.py` | leitura de instância, heurística gulosa do Trabalho 1 e validador |
| `exato.py` | *branch and bound* do Trabalho 2 (usado nos testes) |
| `main.py` | interface: escolha da instância e relatório |
| `ajuste.py` | ajuste de parâmetros |
| `experimentos.py` | execução em lote e tabelas |
| `testes.py` | testes (`unittest`) do B&B e da busca tabu |
| `instancias/` | casos de teste: `exemplo/` (toy), `random/` (80), `nsfnet/` (50), `ring/` (150) |
| `resultados/` | `bb_t2.csv` (B&B do Trabalho 2), relatórios e tabelas gerados |
| `relatorio/` | relatório em LaTeX (modelo da SBC): `relatorio.tex` e `referencias.bib` |

## Instâncias

As mesmas dos Trabalhos 1 e 2, vindas do repositório de A. Santini
(<https://github.com/alberto-santini/selective-graph-colouring>, licença GPL-3.0),
que acompanha Furini, Malaguti & Santini (2018). Origem, formato e observações
estão em [`instancias/README.md`](instancias/README.md). Os valores ótimos ou
melhores conhecidos estão em `instancias/referencias.csv`. Formato dos arquivos:

```text
# comentários / metadados
p edge <n> <m> <k>
c <id_grupo> <v1> <v2> ...     # um grupo por linha ("c" é grupo, não comentário)
e <u> <v>                      # uma aresta por linha
```

Vértices e grupos são numerados a partir de 1. Para testar outra instância, basta
criar um arquivo nesse formato e passar o caminho para `main.py`.
