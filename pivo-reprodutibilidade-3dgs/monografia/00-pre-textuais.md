# CAPA

UNIVERSIDADE FEDERAL DO CEARÁ

[CONFIRMAR: CENTRO OU CAMPUS AO QUAL O CURSO ESTÁ VINCULADO]

[CONFIRMAR: DEPARTAMENTO, SE HOUVER]

CURSO DE GRADUAÇÃO EM ENGENHARIA DE COMPUTAÇÃO

[CONFIRMAR: NOME COMPLETO DO AUTOR]

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E A COMPARABILIDADE DE RESULTADOS PUBLICADOS

[CONFIRMAR: título provisório, a validar com o orientador]

FORTALEZA [CONFIRMAR: cidade]

2026

# FOLHA DE ROSTO

[CONFIRMAR: NOME COMPLETO DO AUTOR]

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E A COMPARABILIDADE DE RESULTADOS PUBLICADOS

> Trabalho de conclusão de curso apresentado ao Curso de Graduação em Engenharia de Computação do [CONFIRMAR: centro ou campus] da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de Bacharel em Engenharia de Computação.
>
> Orientador: Prof. [CONFIRMAR: titulação e nome completo] Gilvan [CONFIRMAR: sobrenome].

FORTALEZA [CONFIRMAR: cidade]

2026

# FICHA CATALOGRÁFICA

[CONFIRMAR: ficha catalográfica (dados internacionais de catalogação na publicação). Pelo Guia de normalização de trabalhos acadêmicos da UFC, ela é gerada pelo discente no Módulo de Elaboração de Ficha Catalográfica (CATALOG!) e vai no verso da folha de rosto ou, em documento digital, na folha seguinte.]

# FOLHA DE APROVAÇÃO

[CONFIRMAR: NOME COMPLETO DO AUTOR]

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E A COMPARABILIDADE DE RESULTADOS PUBLICADOS

> Trabalho de conclusão de curso apresentado ao Curso de Graduação em Engenharia de Computação do [CONFIRMAR: centro ou campus] da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de Bacharel em Engenharia de Computação.

Aprovada em: [CONFIRMAR: data de aprovação].

BANCA EXAMINADORA

Prof. [CONFIRMAR: titulação e nome completo] Gilvan [CONFIRMAR: sobrenome] (Orientador)
Universidade Federal do Ceará (UFC)

[CONFIRMAR: titulação e nome do segundo membro da banca]
[CONFIRMAR: instituição]

[CONFIRMAR: titulação e nome do terceiro membro da banca]
[CONFIRMAR: instituição]

# ELEMENTOS OPCIONAIS

[CONFIRMAR: dedicatória, agradecimentos e epígrafe são opcionais e ficam a cargo do autor; não foram incluídos nesta versão.]

# RESUMO

O treino de 3D Gaussian Splatting (3DGS) acumula os gradientes de cada gaussiana com adições atômicas em ponto flutuante, cuja ordem de execução na unidade de processamento gráfico não é determinada; como a adição em ponto flutuante não é associativa, execuções nominalmente idênticas podem produzir modelos diferentes. Este trabalho quantifica a dispersão das métricas de qualidade entre essas execuções, atribui-a a mecanismos do código e discute o que ela implica para a comparação de resultados publicados. O experimento usa um fork do VkSplat, implementação do treino de 3DGS em Vulkan, numa placa AMD Radeon RX 9070 XT, com a cena garden do conjunto Mip-NeRF 360 e densificação adaptativa. Uma escada de ablação pré-registrada remove, em degraus cumulativos, a ordem não semeada das imagens, a escolha do kernel de retropropagação por latência medida, a reordenação periódica das gaussianas e a acumulação em ponto flutuante de 32 bits, esta substituída por acumulação inteira em ponto fixo. Foram medidos 153 treinos, e todos produziram modelos com hashes distintos. No código como distribuído, o PSNR teve mediana de 27,36 dB, intervalo interquartil de 0,053 dB e amplitude de 0,19 dB em 30 execuções, e 9,0% dos pares diferiram em pelo menos 0,10 dB, ordem de grandeza das diferenças que trabalhos da área apresentam como resultado. Com os parâmetros congelados, no degrau em que as outras fontes já haviam sido removidas, a retropropagação foi o único estágio não determinístico, com gradiente diferente em 140 de 140 repetições. A contribuição isolada das três primeiras fontes não foi estabelecida com 30 execuções por degrau. A acumulação inteira reduziu o intervalo interquartil do PSNR a cerca de um oitavo, sem eliminar a dispersão, que persiste por uma fonte rara não identificada; redimensionada a partir de uma medição densa do gradiente, recuperou a qualidade, mas um inteiro de 32 bits não cobre a faixa dinâmica do gradiente da cônica. A inversão de um único bit numa posição inicial devolveu a dispersão a um nível indistinguível do original, o que mostra que um treino repetível não é estável e entrega uma única amostra da distribuição. Conclui-se que, nesta configuração, comparações de execução única, por cena, com diferenças da ordem de um décimo de decibel não separam o efeito estudado do ruído de execução, e que resultados de treino de 3DGS devem informar o número de execuções, o que foi fixado e a dispersão observada.

Palavras-chave: 3D Gaussian Splatting; reprodutibilidade; não-determinismo; aritmética de ponto flutuante; operações atômicas.

# ABSTRACT

Training 3D Gaussian Splatting (3DGS) accumulates the gradients of each Gaussian through floating-point atomic additions whose execution order on the graphics processing unit is not determined; because floating-point addition is not associative, nominally identical runs can produce different models. This work quantifies the dispersion of quality metrics across such runs, attributes it to mechanisms in the code, and discusses its implications for comparing published results. The experiment uses a fork of VkSplat, a Vulkan implementation of 3DGS training, on an AMD Radeon RX 9070 XT, with the garden scene from the Mip-NeRF 360 dataset and adaptive densification. A pre-registered ablation ladder removes, in cumulative steps, the unseeded image order, the latency-based selection of the backward kernel, the periodic reordering of Gaussians, and 32-bit floating-point accumulation, the latter replaced by fixed-point integer accumulation. A total of 153 training runs were measured, and all of them produced models with distinct hashes. In the code as distributed, PSNR had a median of 27.36 dB, an interquartile range of 0.053 dB, and a range of 0.19 dB over 30 runs, and 9.0% of pairs differed by at least 0.10 dB, the order of magnitude of differences that work in the field presents as results. With parameters frozen, in the step where the other sources had already been removed, the backward pass was the only nondeterministic stage, producing a different gradient in 140 of 140 repetitions. The isolated contribution of the first three sources was not established with 30 runs per step. Integer accumulation reduced the interquartile range of PSNR to about one eighth without eliminating dispersion, which persists through a rare, unidentified source; rescaled from a dense measurement of the gradient, it recovered quality, but a 32-bit integer does not cover the dynamic range of the conic gradient. Flipping a single bit in one initial position brought dispersion back to a level indistinguishable from the original, which shows that a repeatable training run is not stable and delivers a single sample of the distribution. In this configuration, single-run, per-scene comparisons with differences of about a tenth of a decibel do not separate the studied effect from execution noise, and 3DGS training results should report the number of runs, what was held fixed, and the observed dispersion.

Keywords: 3D Gaussian Splatting; reproducibility; nondeterminism; floating-point arithmetic; atomic operations.

# LISTA DE FIGURAS

[A paginação das listas e do sumário será gerada na versão em LaTeX.]

Figura 1 – PSNR final de cada execução, por série

Figura 2 – Diferença absoluta de PSNR entre os 435 pares de execuções de D0

Figura 3 – IQR de PSNR por bloco de 10 execuções e com as 30 execuções, de D0 a D3

Figura 4 – Razões de IQR de PSNR, com intervalo de 95% bootstrap, para todas as comparações

Figura 5 – Amplitude do número de gaussianas entre execuções após cada evento de densificação

Figura 6 – Distribuição do gradiente acumulado de `conic_0` por gaussiana, entre os passos 5.000 e 30.000, e os limites das escalas de D4 e D4b

Figura C.1 – Gráficos Q-Q do PSNR contra a distribuição normal

# LISTA DE QUADROS

Quadro 1 – Termos e o sentido adotado neste trabalho

Quadro 2 – Trabalhos de 3DGS que reportam dispersão entre execuções e este trabalho

Quadro 3 – Escada de ablação

Quadro 4 – Hipóteses, critérios de decisão e estatuto

Quadro 5 – Testes complementares e estatuto

Quadro 6 – O que os resultados sustentam e com que força

Quadro A.1 – Desvios declarados no pré-registro

Quadro A.2 – Correções datadas, registros fora de ordem e desvios identificados na redação

Quadro D.1 – Commits do repositório original e do fork

Quadro D.2 – Verificações antes das séries D4 e D4b

Quadro E.1 – Estratos de ambiente por série

# LISTA DE TABELAS

Tabela 1 – Cronologia do pré-registro e das séries medidas

Tabela 2 – Ambiente de execução

Tabela 3 – Escalas de ponto fixo por componente em D4 e D4b

Tabela 4 – Descritivas de PSNR por série (dB)

Tabela 5 – Comparações de dispersão de PSNR pelo procedimento do §5.2

Tabela 6 – Qualidade, número de gaussianas e densificação em D3, D4 e D4b

Tabela 7 – Efeito das escalas de D4 e D4b sobre o gradiente acumulado de `conic_0`, por faixa de passos

Tabela 8 – Hashes distintos por *buffer* em repetições de forward, perda e backward com parâmetros congelados

Tabela 9 – Diagnóstico pareado dos `splat.ply`: referência contra as outras nove execuções

Tabela 10 – Descritivas de H3b, do placebo e das séries de referência

Tabela 11 – Tempo de treino e tempo por estágio, por série (segundos)

Tabela B.1 a B.8 – Resultados por execução das séries D0, D1, D2, D3, D4, D4b, H3b e Placebo

Tabela C.1 – Teste de Shapiro-Wilk sobre o PSNR de cada série

Tabela E.1 – Versões de pacotes registradas no `ambiente.json` (estratos C, D e E)

Tabela F.1 – Fração de valores diferentes entre execuções, por tipo de parâmetro, na comparação por índice (mediana entre pares)

Tabela F.2 – Calibração do pareamento por deslocamento isotrópico

# LISTA DE ABREVIATURAS E SIGLAS

| Sigla | Significado |
|---|---|
| 3DGS | *3D Gaussian Splatting* |
| 4DGS | *Gaussian Splatting* dinâmico (quatro dimensões) |
| ABNT | Associação Brasileira de Normas Técnicas |
| ACO | compilador de *shaders* padrão do driver RADV |
| ADC | controle adaptativo de densidade (*adaptive density control*) |
| API | interface de programação de aplicações (*application programming interface*) |
| CPU | unidade central de processamento (*central processing unit*) |
| ECC | código de correção de erros (*error-correcting code*) |
| GPU | unidade de processamento gráfico (*graphics processing unit*) |
| HIP | interface de programação de GPUs da AMD (*Heterogeneous-compute Interface for Portability*) |
| HWE | linha de kernels de habilitação de *hardware* do Ubuntu (*hardware enablement*) |
| IC | intervalo de confiança |
| IEEE | Institute of Electrical and Electronics Engineers |
| IQR | intervalo interquartil (*interquartile range*) |
| LPIPS | similaridade perceptual aprendida entre recortes de imagem (*learned perceptual image patch similarity*) |
| MAD | desvio absoluto mediano (*median absolute deviation*) |
| MCMC | Monte Carlo via cadeias de Markov (*Markov chain Monte Carlo*) |
| NeRF | campos de radiância neurais (*neural radiance fields*) |
| PSNR | razão sinal-ruído de pico (*peak signal-to-noise ratio*) |
| RADV | driver Vulkan de código aberto para GPUs AMD, do projeto Mesa |
| RAM | memória de acesso aleatório (*random access memory*) |
| RDNA | família de arquiteturas de GPU da AMD |
| ROCm | plataforma de computação em GPU da AMD |
| SHA | família de funções de hash criptográfico (*secure hash algorithm*) |
| SPIR-V | representação intermediária de *shaders* do Khronos Group, usada pelo Vulkan |
| SSIM | índice de similaridade estrutural (*structural similarity index measure*) |
| UFC | Universidade Federal do Ceará |
| ULP | unidade na última casa (*unit in the last place*) |

Fonte: elaborado pelo autor (2026).

# SUMÁRIO

1 INTRODUÇÃO

1.1 Problema e pergunta de pesquisa

1.2 Objetivos

1.3 Abordagem e contribuições

1.4 Organização do trabalho

2 FUNDAMENTAÇÃO TEÓRICA

2.1 3D Gaussian Splatting e treino diferenciável

2.2 Rasterização por *tiles* e acumulação de gradientes

2.3 Ponto flutuante, operações atômicas e não-associatividade

2.4 Acumulação em ponto fixo e aritmética modular

2.5 Determinismo, repetibilidade, reprodutibilidade e estabilidade

2.6 Estatísticas de dispersão

3 TRABALHOS RELACIONADOS

3.1 Reconhecimento do fenômeno em repositórios públicos

3.2 Trabalhos de 3DGS que reportam dispersão entre execuções

3.3 Determinismo e variância em aprendizado de máquina

3.4 Somatório reprodutível

3.5 Posicionamento deste trabalho

4 METODOLOGIA

4.1 Delineamento e estatuto das afirmações

4.2 Pré-registro em estágios

4.3 Objeto experimental

4.4 Ambiente de execução

4.5 Escada de ablação

4.5.1 Degraus D0 a D3

4.5.2 Degrau D4: acumulação em ponto fixo com atômicos inteiros

4.5.3 Degrau D4b: escala da cônica pelo regime, com limite por termo

4.6 Procedimento de execução e critérios de invalidação

4.7 Grandezas medidas

4.8 Plano estatístico

4.8.1 Descritivas e intervalo da mediana

4.8.2 Comparação de dispersão entre degraus

4.8.3 Estatística de H2 e limiar de relevância

4.8.4 Regra de parada

4.9 Hipóteses e critérios de refutação

4.10 Testes complementares

4.10.1 Medição de gradientes e medição densa da cônica

4.10.2 Rastreamento da divergência em D4

4.10.3 Teste de estágios em estado fixo

4.10.4 Diagnóstico pareado dos modelos

4.10.5 H3b e controle placebo

4.11 Desvios do pré-registro

5 RESULTADOS

5.1 Integridade das séries

5.2 H1: identidade bit a bit

5.3 H2: relevância da dispersão em D0

5.4 H3.1 a H3.3: atribuição passo a passo

5.5 D4: H3.4 e redução de dispersão

5.6 Medição densa da cônica e o confundidor de D4

5.7 D4b: H3.4b, dispersão e qualidade

5.8 Onde a divergência nasce

5.8.1 Rastreamento de duas execuções de D4

5.8.2 Teste de estágios em estado fixo

5.9 Diagnóstico pareado dos modelos

5.10 H3b: estabilidade sob perturbação de um bit

5.11 Tempo de treino e custo das intervenções

5.12 H4

6 DISCUSSÃO

6.1 Quão reprodutíveis são as métricas nesta configuração

6.2 O que a dispersão implica para a comparabilidade de resultados publicados

6.3 Repetibilidade não implica estabilidade

6.4 Atribuição: o que a escada mostra e o que não mostra

6.5 Custo do determinismo e limites do ponto fixo de 32 bits

6.6 Ameaças à validade

6.6.1 Validade interna

6.6.2 Validade de construto

6.6.3 Validade externa

6.6.4 Verificabilidade

6.7 Limitações

7 CONCLUSÃO

7.1 Trabalhos futuros

REFERÊNCIAS

APÊNDICE A – DESVIOS DO PRÉ-REGISTRO

APÊNDICE B – RESULTADOS POR EXECUÇÃO

APÊNDICE C – DIAGNÓSTICO DE NORMALIDADE

APÊNDICE D – TOOLCHAIN, COMMITS E VERIFICAÇÕES

APÊNDICE E – AMBIENTE DE EXECUÇÃO

APÊNDICE F – DIAGNÓSTICO PAREADO DOS MODELOS
