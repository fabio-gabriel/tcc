# TCC: reprodutibilidade em treino de 3D Gaussian Splatting

Trabalho de conclusão de curso em Engenharia de Computação na Universidade Federal do Ceará. A monografia mede quanto as métricas de qualidade variam entre treinos de 3D Gaussian Splatting feitos com o mesmo código e a mesma configuração, procura de onde vem essa variação e discute o que ela significa para a comparação de resultados publicados. Os experimentos usam um fork do VkSplat (`github.com/fabio-gabriel/vksplatTCC`, branch `tcc-base`) numa AMD Radeon RX 9070 XT, com a cena `garden` do Mip-NeRF 360.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `pre-registro.md` | Protocolo: hipóteses, estatísticas, critérios de decisão e adendos datados |
| `PLANO.md` | Enquadramento científico do trabalho |
| `monografia/` | Texto em Markdown, um arquivo por capítulo ou apêndice, mais figuras, material suplementar e a versão em LaTeX |
| `dados/` | Resultados de todas as execuções e das medições complementares |
| `experimentos/` | Scripts de medição, compilação e análise, patches, inventários de ambiente e o caderno de campo |
| `run_degree.sh`, `run_h3b.sh`, `coleta_serie.sh` | Orquestradores das séries de treino |
| `analise_dispersao.py` | Primeira análise de dispersão de uma série, de setembro |
| `apresentacao/` | Apresentação ao orientador e o script que a gera |
| `bibliografia/` | Fichamento e verificação de fatos técnicos sobre Vulkan, RADV e RDNA 4 |

## Por onde começar

O protocolo está em `pre-registro.md`. Ele foi registrado em commits, por estágios, e o histórico do Git mostra a ordem entre cada registro e as séries que ele governa. Mudanças posteriores entram como adendos datados, e os casos em que a ordem não foi a prevista estão declarados como desvios no Apêndice A da monografia.

O texto da monografia está em `monografia/`, e o PDF compilado em `monografia/latex/tcc.pdf`. O caderno de campo (`experimentos/caderno-de-campo.md`) registra em entradas datadas o que foi feito, o que deu errado e por que cada decisão foi tomada.

## Gerar o PDF

São necessários Python 3, o [Tectonic](https://tectonic-typesetting.github.io/) e a fonte Times New Roman instalada no sistema.

```
cd monografia/latex
python3 md2abntex.py
tectonic -X compile tcc.tex --keep-intermediates --keep-logs
python3 md2abntex.py --verificar
```

O primeiro comando converte os capítulos para abnTeX2 em `monografia/latex/gerado/`. Esses arquivos são sobrescritos a cada conversão, então qualquer mudança de texto se faz no Markdown. O último comando compara a numeração de seções, figuras, quadros e tabelas do PDF com a que está escrita no texto e falha se encontrar diferença. As remissões no texto, como "Tabela 4", são literais, e uma divergência ali seria uma remissão errada.

## Figuras e números

`monografia/figuras/gerar_figuras.py` recalcula a partir de `dados/` as estatísticas citadas na monografia e gera as figuras. Precisa de NumPy, SciPy e Matplotlib. Os scripts de análise de cada degrau estão em `experimentos/`, por exemplo `analisar_d4b.py` e `analisar_h3b.py`, e só leem os dados.

## Dados

`dados/` tem uma pasta por série (D0 a D4b, H3b e o placebo de H3b). Dentro dela, cada execução tem a sua subpasta, com `eval.json`, `train.json`, `env.json`, `config.json` e o log do treino. As outras pastas guardam as medições complementares: gradientes, cônica, teste de estágios, diagnóstico pareado e *toolchain* dos *shaders*.

Os datasets, os *checkpoints* e os arquivos `.ply` dos modelos treinados não estão no repositório. O `manifest.tsv` de cada série registra o tamanho e o SHA-256 de cada `splat.ply`.

## Como as séries foram executadas

As séries rodaram numa máquina Ubuntu com o fork em `~/code/vksplatTCC` e este repositório em `~/code/tcc`. `run_degree.sh` treina uma janela de execuções de um degrau e recusa árvore suja ou índice já usado. `run_h3b.sh` faz o mesmo para H3b e, com `PLACEBO=1`, para o controle placebo. `coleta_serie.sh` copia os JSONs e os logs de uma série para `dados/` e registra os hashes dos artefatos grandes.

## Caminhos em documentos anteriores a 2026-10-30

Até 2026-10-30, o conteúdo deste repositório ficava na pasta `pivo-reprodutibilidade-3dgs/`, e a raiz guardava o material de um tema anterior, sobre desempenho de renderização neural em hardware sem CUDA. Esse material saiu do repositório e continua no histórico, no commit `4f2a61d`. O pré-registro e o caderno de campo são registros datados e não foram editados. Por isso ainda citam caminhos como `pivo-reprodutibilidade-3dgs/dados/` e `../experimentos/`, que hoje são `dados/` e `experimentos/`.
