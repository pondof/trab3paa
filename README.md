# Coloração Seletiva de Grafos (SGCP): busca tabu

Trabalho 3 de Projeto e Análise de Algoritmos (BCC 2026.2): uma meta-heurística de busca
tabu para a Coloração Seletiva de Grafos, também conhecida como *Partition Coloring Problem*
(PCP). O trabalho continua os dois anteriores. A busca tabu parte da heurística gulosa do
Trabalho 1, e os resultados são comparados com os publicados nos relatórios do Trabalho 1
(heurística) e do Trabalho 2 (*branch and bound*), com os valores ótimos da literatura e
com duas meta-heurísticas publicadas.

Dado um grafo G = (V, E) com os vértices divididos em k grupos, o problema pede um vértice
(representante) de cada grupo e uma coloração dos escolhidos com o menor número de cores,
sem que dois vizinhos tenham a mesma cor. Na metáfora do enunciado, os vértices são
tarefas, os grupos são categorias, as arestas ligam tarefas no mesmo horário e as cores são
trabalhadores.

## Requisitos

Python 3.9 ou mais recente, só com a biblioteca padrão: não há nada para instalar. Os
comandos abaixo são executados na pasta do projeto. No Windows, use `python` (ou `py`) no
lugar de `python3`.

## Como executar

```bash
python3 main.py                                   # menu: escolhe o conjunto e depois a instância
python3 main.py instancias/exemplo/toy.txt        # roda direto a instância indicada
python3 main.py instancias/random/n90p9t2s4.txt --execucoes 10 --semente 1 --limite 60
python3 main.py instancias/random/n90p9t2s4.txt --execucoes 3 --max-sem-melhora 20000   # demonstração rápida
python3 ajuste.py --processos 6                   # ajuste de parâmetros
python3 experimentos.py --execucoes 10 --processos 6   # todas as instâncias + tabelas (~30 min)
python3 tabelas.py                                # só refaz as tabelas a partir de resultados/tabu.csv
python3 -m unittest testes                        # testes (~10 s)
```

`main.py` roda a busca tabu `--execucoes` vezes (padrão 5), com as sementes `--semente`,
`--semente`+1, … Durante cada execução, mostra na tela o número de cores sempre que encontra
uma solução melhor. No fim, mostra um relatório com:

- os dados da instância;
- as cores da heurística do T1 e do *branch and bound* do T2, tiradas dos relatórios desses
  trabalhos (com o limite inferior do B&B e se ele provou o ótimo);
- o melhor valor, a média e o pior valor das execuções, e quantas chegaram ao melhor valor;
- o tempo médio por execução;
- a melhor solução conhecida (BKS) e o afastamento da melhor execução e da média para ela
  e para a literatura;
- a melhor solução, com o representante e a cor de cada grupo e as tarefas de cada
  trabalhador, e o seu valor, depois de conferida pelo validador.

O mesmo relatório é salvo em `resultados/<instancia>_<AAAAMMDD-HHMMSS>.txt`.

`ajuste.py` roda uma grade pequena de parâmetros em 12 instâncias difíceis e grava
`resultados/ajuste.md`. Os valores escolhidos são os padrões de `meta.py`.

`experimentos.py` roda a busca tabu (10 execuções por padrão) em todas as instâncias e grava
`resultados/tabu.csv` e `resultados/tabu_info.json` (data, parâmetros e plataforma). As
opções `--instancias` e `--saida` rodam só algumas instâncias e gravam em outra pasta, o que
serve para conferir a reprodução sem apagar os resultados. No fim, ele chama `tabelas.py`,
que junta esses resultados com os dos trabalhos anteriores e gera `resultados/tabela_tabu.md`
e as tabelas do apêndice do relatório (`relatorio/tabelas/`).

## Algoritmo

Implementado em `meta.py` (`busca_tabu`), no estilo do TabuCol de Hertz & de Werra (1987),
adaptado à seleção. A camada externa segue o esquema de Noronha & Ribeiro (2006).

1. **Solução inicial.** Heurística gulosa do Trabalho 1 (`guloso_classes`, em `sgcp.py`).
2. **Redução de cores.** Depois de cada solução sem conflitos, a cor com menos grupos é
   retirada. Os grupos dessa cor recebem uma cor aleatória entre as que ficam, e a busca tabu
   tenta eliminar os conflitos com uma cor a menos.
3. **Busca tabu com c cores fixas** (`tabucol`).
   - Objetivo: minimizar o número de conflitos, isto é, de arestas entre representantes da mesma cor.
   - Movimento: escolhe um grupo em conflito e troca o seu representante, a sua cor ou os dois.
   - Avaliação: a matriz `gama[v][cor]` (representantes vizinhos de v com essa cor) avalia cada
     movimento em O(1) e é atualizada em O(grau).
   - Lista tabu: o par (vértice, cor) que sai fica tabu por `randint(0, a) + alfa·conflitos`
     iterações, uma variante da regra de Galinier & Hao (1999).
   - Aspiração: um movimento tabu é aceito se melhorar a melhor configuração.
4. **Parada.** O algoritmo para quando `max_sem_melhora` iterações seguidas não reduzem os
   conflitos com c cores, ou quando o limite de tempo (60 s) acaba. Devolve a última solução
   sem conflitos.

Toda solução passa pelo validador (`validar`, em `sgcp.py`) antes de ser mostrada ou salva.
As execuções são reprodutíveis: cada uma usa `random.Random(semente)`.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `meta.py` | busca tabu |
| `sgcp.py` | leitura de instância, heurística gulosa do Trabalho 1 (solução inicial) e validador |
| `dados.py` | leitura dos dados de comparação: literatura e resultados dos Trabalhos 1 e 2 |
| `main.py` | interface: escolha da instância e relatório |
| `ajuste.py` | ajuste de parâmetros |
| `experimentos.py` | execução em lote |
| `tabelas.py` | tabelas em Markdown e LaTeX a partir dos resultados |
| `testes.py` | testes (`unittest`): busca tabu contra força bruta e dados dos trabalhos anteriores |
| `instancias/` | casos de teste: `exemplo/` (toy), `random/` (80), `nsfnet/` (50), `ring/` (150) |
| `resultados/` | `tabu.csv`, `tabela_tabu.md`, `ajuste.md` e relatórios gerados pela interface |
| `resultados/anteriores/` | resultados publicados dos Trabalhos 1 e 2 e de Fritz (2013), com a origem de cada arquivo |
| `relatorio/` | relatório em LaTeX (modelo da SBC): `relatorio.tex`, `referencias.bib` e `tabelas/` |

## Trabalhos anteriores

O código da heurística e do *branch and bound* não está neste repositório. Os resultados
usados nas comparações são os publicados nos relatórios, guardados em
`resultados/anteriores/` (a origem de cada arquivo está no `README.md` dessa pasta):

- Trabalho 1 (heurística gulosa): <https://github.com/pondof/trab1PAA>
- Trabalho 2 (*branch and bound*): <https://github.com/Cabetoln/trab2paa>

## Instâncias

As mesmas dos Trabalhos 1 e 2, vindas do repositório de A. Santini
(<https://github.com/alberto-santini/selective-graph-colouring>, licença GPL-3.0), que
acompanha Furini, Malaguti & Santini (2018). Origem, formato e observações estão em
[`instancias/README.md`](instancias/README.md). Os valores ótimos ou melhores conhecidos
estão em `instancias/referencias.csv`. Formato dos arquivos:

```text
# comentários / metadados
p edge <n> <m> <k>
c <id_grupo> <v1> <v2> ...     # um grupo por linha ("c" é grupo, não comentário)
e <u> <v>                      # uma aresta por linha
```

Vértices e grupos são numerados a partir de 1. Para testar outra instância, basta criar um
arquivo nesse formato e passar o caminho para `main.py`.
