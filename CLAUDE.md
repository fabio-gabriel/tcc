# CLAUDE.md — TCC: reprodutibilidade em treino de 3DGS

Guia para o assistente neste repositório.

> **Reorganização de 2026-10-30.** O material do tema anterior (benchmarking de renderização neural em hardware não-CUDA) foi removido e continua no histórico do Git, no commit `4f2a61d` (por exemplo, `git show 4f2a61d:PLANO.md`). O conteúdo de `pivo-reprodutibilidade-3dgs/` passou para a raiz. Documentos anteriores a essa data, em especial o `pre-registro.md` e o caderno de campo, citam caminhos com o prefixo `pivo-reprodutibilidade-3dgs/` ou com `../`: leia-os como relativos ao arranjo antigo e **não os edite para atualizar caminhos**. O pré-registro é travado em commit, e o caderno é registro datado.

## Ordem de leitura para retomar o trabalho

1. **`experimentos/caderno-de-campo.md`**: a última seção "Estado em …" diz o que foi feito e o que está pendente.
2. **`pre-registro.md`**: o documento mais importante. Hipóteses, critérios e adendos datados, travados em commit. Nada muda nele sem adendo datado e declarado como desvio.
3. **`monografia/`**: o texto. O Markdown é a fonte de verdade; `monografia/latex/gerado/` é produzido pelo conversor e não se edita à mão.
4. **`PLANO.md`**: enquadramento científico. Em divergência com este arquivo, o `PLANO.md` prevalece.
5. **`bibliografia/`**: fichamento e verificação de fatos técnicos sobre Vulkan, RADV e RDNA 4.

## Papel esperado

Atuar como **professor orientador**: questionar escopo, premissas e fontes antes de produzir texto; propor estrutura quando o pedido for vago; apontar lacunas de argumento; nunca inventar referências, dados ou citações. Idioma: **português (PT-BR)**, exceto ao citar literalmente fontes em inglês.

## Tema

**Título de trabalho:** Reprodutibilidade em treino de 3D Gaussian Splatting: dispersão entre execuções, acumulação atômica não-associativa e a comparabilidade de resultados publicados.

**Pergunta.** Quão reprodutíveis são as métricas de qualidade no treino de 3DGS, e o que a dispersão entre execuções nominalmente idênticas implica para a comparabilidade dos resultados publicados?

**Mecanismo.** O backward do 3DGS acumula gradientes por adição atômica em `float32`. A adição em ponto flutuante não é associativa, e a ordem entre invocações da GPU não é determinada; por isso execuções com o mesmo código e a mesma configuração não produzem o mesmo modelo. A questão empírica é o tamanho do efeito; a metodológica é se ele é da ordem das diferenças que a literatura apresenta como ganho.

**Método.** Escada de ablação pré-registrada sobre um fork do VkSplat (`github.com/fabio-gabriel/vksplatTCC`, branch `tcc-base`): D0 (código como distribuído, com a ordem das imagens não semeada), D1 a D3 (ordem semeada, *kernel* fixo, reordenação Morton desligada), D4 e D4b (acumulação inteira em ponto fixo no backward `per_splat`), H3b (perturbação de um bit sobre D4b) e um controle placebo. A comparação com os valores publicados do VkSplat (H4) foi declarada não executada (pré-registro, adendo §11.14).

**O que este TCC não é.** Não é *benchmarking* entre fornecedores ou implementações; não compara com gsplat/CUDA (não há hardware NVIDIA); não implementa rasterizador nem MLP. O custo de tempo medido é o de uma intervenção própria.

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| `pre-registro.md` | Protocolo travado em commit, com adendos datados |
| `PLANO.md` | Enquadramento científico |
| `monografia/` | Capítulos e apêndices em Markdown; `figuras/gerar_figuras.py` (figuras e números a partir de `dados/`); `latex/` (conversor `md2abntex.py`, `tcc.tex`, PDF); `suplementar/` |
| `dados/` | Dados de pesquisa versionados: séries D0–D4b, H3b, placebo, medições de gradiente e de cônica, teste de estágios, diagnóstico pareado, *toolchain* |
| `experimentos/` | Scripts de medição, compilação e análise; patches; `00-inventario/` (inventários de ambiente); `caderno-de-campo.md` |
| `run_degree.sh`, `run_h3b.sh`, `coleta_serie.sh` | Orquestradores das séries. Rodam na máquina Ubuntu, com o fork em `~/code/vksplatTCC` e este repositório em `~/code/tcc` |
| `analise_dispersao.py` | Análise inicial de dispersão de uma série (setembro), citada no caderno |
| `apresentacao/` | Apresentação ao orientador (2026-10-23) e o gerador dela |
| `bibliografia/` | Fichamento e verificação de fatos técnicos |

## Gerar o PDF da monografia

```
cd monografia/latex
python3 md2abntex.py
tectonic -X compile tcc.tex --keep-intermediates --keep-logs
python3 md2abntex.py --verificar
```

O último comando confere se a numeração de capítulos, seções, figuras, quadros e tabelas no PDF é a mesma escrita no Markdown. As remissões no texto ("Tabela 4", "seção 4.8.2") são literais, então uma divergência ali é uma remissão errada.

## Ambiente experimental

| Item | Estado |
|---|---|
| SO | Ubuntu 24.04.4 LTS, kernels `7.0.0-30-generic` e `7.0.0-31-generic` (HWE) |
| GPU | AMD Radeon RX 9070 XT, RDNA 4, `gfx1201`, 16 GB |
| Driver Vulkan | RADV, Mesa 25.2.8 |
| CPU / RAM | Ryzen 7 5700X · **15 GiB** (restrição real) |
| *Shaders* de D4/D4b | `slangc` 2026.2.1 |
| ROCm | fora do escopo |

Detalhes e cronologia dos estratos de ambiente: monografia (seção 4.4 e material suplementar), caderno de campo e `experimentos/00-inventario/saidas/`.

## Armadilhas técnicas

Detalhamento e fontes em `bibliografia/verificacao-vulkan-rdna4.md`.

1. **`llvmpipe` é enumerado como segundo dispositivo Vulkan.** Sem fixar o dispositivo, uma execução pode cair na CPU. Registrar `deviceName` em toda saída de medição.
2. **O RADV pode forçar wave64** em *compute shaders*; se o *wave size* importar, fixar e reportar.
3. **O VkSplat exige `VK_EXT_shader_atomic_float`**, que é o mecanismo estudado. Confirmar que o caminho não cai em emulação (`USE_EMULATED_F32_ATOMIC`), porque a emulação muda o objeto de estudo.
4. **O VkSplat só lê COLMAP.** Dataset primário: Mip-NeRF 360, cena `garden`, `images_4`.
5. **`image_cache_device` é `'cpu'` por padrão**, e com 15 GiB de RAM é o candidato mais provável a OOM.
6. **Recompilar *shaders*** exige a *toolchain* Slang na versão registrada.

## Disciplina de método — não negociável

Vem de erros cometidos neste projeto, documentados no caderno de campo e, para os do tema anterior, em `git show 4f2a61d:bibliografia/verificacao-experimento-rdna4.md` §1.1.

1. **Verificar se a fonte foi substituída antes de citá-la.** Uma reinstalação de SO desnecessária resultou de citar página marcada "This page has moved!".
2. **Não converter inconveniência de ambiente em evidência.**
3. **Exigir a saída literal antes de afirmar causa.**
4. **Separar erro do operador de defeito da plataforma.**
5. **Escrutínio maior para achados que favorecem a tese**, não menor.
6. **Nunca reportar média nua.** Neste TCC isso é o objeto de estudo: reportar distribuição, dispersão e intervalo.
7. **Pré-registrar antes de medir.** N, semente, cena, critério de parada e limiares ficam em commit antes da primeira execução medida; mudanças posteriores entram como adendo datado e desvio declarado.
8. **Não afirmar que uma tarefa foi executada sem tê-la executado.** Aconteceu com uma pesquisa anunciada e não disparada e com entradas de caderno declaradas e não escritas.

## Convenções de trabalho

- **Não criar arquivos `.md` de planejamento, decisões ou resumos** sem pedido explícito.
- A monografia é escrita em Markdown, um arquivo por capítulo ou apêndice, e convertida para abnTeX2 pelo `monografia/latex/md2abntex.py`.
- ABNT: NBR 6023 (referências), NBR 10520 (citações, autor-data), NBR 14724 (estrutura); Guia de normalização da UFC.
- **Não commitar nem dar *push* por conta própria.** O usuário decide quando versionar.
- Métricas (CSV/JSON), logs de execução e inventários são **dados de pesquisa** e são versionados. Datasets, *checkpoints* e `.ply` não são (ver `.gitignore`).
- Fontes: preferir especificações da Khronos, documentação de fornecedor, arXiv e repositórios oficiais a blogs e material de *marketing*.

## Escopo institucional

- **Instituição/curso:** Engenharia de Computação, Universidade Federal do Ceará (UFC).
- **Orientador:** Prof. Gilvan.
- **Depósito:** 06/nov/2026.
- **Tipo:** monografia com experimento próprio e intervenção de código de escopo limitado.
