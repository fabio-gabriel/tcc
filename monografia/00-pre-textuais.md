# CAPA

UNIVERSIDADE FEDERAL DO CEARÁ

CENTRO DE TECNOLOGIA

DEPARTAMENTO DE ENGENHARIA DE TELEINFORMÁTICA

CURSO DE GRADUAÇÃO EM ENGENHARIA DE COMPUTAÇÃO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E IMPLICAÇÕES PARA A COMPARABILIDADE DE RESULTADOS PUBLICADOS

FORTALEZA

2026

# FOLHA DE ROSTO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E IMPLICAÇÕES PARA A COMPARABILIDADE DE RESULTADOS PUBLICADOS

> Trabalho de Conclusão de Curso apresentado ao Curso de Graduação em Engenharia de Computação do Centro de Tecnologia da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de bacharel em Engenharia de Computação.
>
> Orientador: Prof. José Gilvan Rodrigues Maia.

FORTALEZA

2026

# FICHA CATALOGRÁFICA

[CONFIRMAR: ficha catalográfica (dados internacionais de catalogação na publicação). Pelo Guia de normalização de trabalhos acadêmicos da UFC, ela é gerada pelo discente no Módulo de Elaboração de Ficha Catalográfica (CATALOG!) e vai no verso da folha de rosto ou, em documento digital, na folha seguinte.]

# FOLHA DE APROVAÇÃO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES, ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA E IMPLICAÇÕES PARA A COMPARABILIDADE DE RESULTADOS PUBLICADOS

> Trabalho de Conclusão de Curso apresentado ao Curso de Graduação em Engenharia de Computação do Centro de Tecnologia da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de bacharel em Engenharia de Computação.

Aprovada em: ___/___/______.

BANCA EXAMINADORA

Prof. José Gilvan Rodrigues Maia (Orientador)
Universidade Federal do Ceará (UFC)

(membro da banca a definir)

(membro da banca a definir)

# DEDICATÓRIA

[CONFIRMAR: texto da dedicatória, a escrever pelo autor]

# AGRADECIMENTOS

[CONFIRMAR: texto dos agradecimentos, a escrever pelo autor]

# EPÍGRAFE

[CONFIRMAR: epígrafe, com a autoria; se for citação de obra, a obra entra nas referências]

# RESUMO

O treino de 3D Gaussian Splatting (3DGS) acumula gradientes com adições atômicas em ponto flutuante, cuja ordem não é determinada na unidade de processamento gráfico; como essa adição não é associativa, execuções nominalmente idênticas podem produzir modelos diferentes. Este trabalho mede a dispersão das métricas de qualidade entre essas execuções, atribui-a a mecanismos do código e discute o que ela implica para a comparação de resultados publicados. Uma escada de ablação pré-registrada, num fork do VkSplat, com a cena garden do Mip-NeRF 360 e uma AMD Radeon RX 9070 XT, remove em degraus cumulativos a ordem não semeada das imagens, a escolha do kernel por latência, a reordenação das gaussianas e a acumulação em ponto flutuante, substituída por inteiros em ponto fixo. Os 153 treinos medidos produziram modelos com hashes distintos, inclusive com a ordem das imagens semeada. No código como distribuído, que não semeia essa ordem, o PSNR teve mediana de 27,36 dB e intervalo interquartil de 0,053 dB em 30 execuções, e 9,0% dos pares diferiram em pelo menos 0,10 dB, tamanho comparável ao de ganhos relatados na área. Quando só restavam os atômicos, nenhum par chegou a 0,10 dB, e 13,3% chegaram a 0,05 dB; nesse degrau, com os parâmetros congelados, dos estágios testados só o backward (retropropagação) variou, em 140 de 140 repetições. A contribuição das três primeiras fontes não foi estabelecida. A acumulação inteira reduziu o intervalo interquartil a cerca de um oitavo, sem eliminar a dispersão, e manteve a qualidade quando redimensionada, mas 32 bits não cobrem a faixa dinâmica do gradiente da cônica. Nessa variante, a inversão de um bit numa posição inicial elevou a dispersão a um nível sem diferença detectada em relação ao do código original, com intervalo largo, o que indica um treino instável. Assim, uma comparação com uma execução por cena não distingue do ruído uma diferença de um décimo de decibel no código como distribuído, nem de algumas centésimas quando só restam os atômicos. Resultados de treino de 3DGS devem informar o número de execuções, o que foi fixado e a dispersão.

Palavras-chave: 3D Gaussian Splatting; reprodutibilidade; não-determinismo; aritmética de ponto flutuante; operações atômicas.

# ABSTRACT

Training 3D Gaussian Splatting (3DGS) accumulates gradients through floating-point atomic additions whose order on the graphics processing unit is not determined; because this addition is not associative, nominally identical runs can produce different models. This work measures the dispersion of quality metrics across such runs, attributes it to mechanisms in the code, and discusses its implications for comparing published results. A pre-registered ablation ladder, on a fork of VkSplat, with the garden scene from Mip-NeRF 360 and an AMD Radeon RX 9070 XT, removes in cumulative steps the unseeded image order, the latency-based kernel selection, the reordering of Gaussians, and floating-point accumulation, replaced by fixed-point integers. All 153 measured training runs produced models with distinct hashes, including those with a seeded image order. In the code as distributed, which does not seed that order, PSNR had a median of 27.36 dB and an interquartile range of 0.053 dB over 30 runs, and 9.0% of pairs differed by at least 0.10 dB, comparable in size to gains reported in the field. When only the atomics remained, no pair reached 0.10 dB, and 13.3% reached 0.05 dB; in that step, with parameters frozen, only the backward pass varied among the stages tested, in 140 of 140 repetitions. The contribution of the first three sources was not established. Integer accumulation reduced the interquartile range to about one eighth without eliminating dispersion, and kept quality when rescaled, but 32 bits do not cover the dynamic range of the conic gradient. In this variant, flipping one bit in an initial position raised dispersion to a level with no detected difference from that of the original code, with a wide interval, which indicates unstable training. A single run per scene therefore cannot distinguish a difference of a tenth of a decibel from noise in the code as distributed, nor of a few hundredths when only the atomics remain. 3DGS training results should report the number of runs, what was held fixed, and the dispersion.

Keywords: 3D Gaussian Splatting; reproducibility; nondeterminism; floating-point arithmetic; atomic operations.

# LISTA DE FIGURAS

[A paginação das listas e do sumário será gerada na versão em LaTeX.]

Figura 1 – Delineamento experimental: degraus da escada de ablação, séries derivadas de D4b e testes complementares

Figura 2 – PSNR final de cada execução, por série

Figura 3 – IQR de PSNR por bloco de 10 execuções e com as 30 execuções, de D0 a D3

Figura 4 – Amplitude do número de gaussianas entre execuções após cada evento de densificação

Figura 5 – Distribuição do gradiente acumulado de `conic_0` por gaussiana, entre os passos 5.000 e 30.000, e os limites das escalas de D4 e D4b

Figura B.1 – Gráficos Q-Q do PSNR contra a distribuição normal

# LISTA DE QUADROS

Quadro 1 – Termos e o sentido adotado neste trabalho

Quadro 2 – Trabalhos de 3DGS que reportam dispersão entre execuções e este trabalho

Quadro 3 – Estratos de ambiente por série

Quadro 4 – Escada de ablação

Quadro 5 – Hipóteses, critérios de decisão e estatuto

Quadro A.1 – Desvios declarados no pré-registro

Quadro A.2 – Correções datadas, registros fora de ordem e desvios identificados na redação

# LISTA DE TABELAS

Tabela 1 – Cronologia do pré-registro e das séries medidas

Tabela 2 – Ambiente de execução

Tabela 3 – Escalas de ponto fixo por componente em D4 e D4b

Tabela 4 – Descritivas de PSNR por série (dB)

Tabela 5 – Comparações de dispersão de PSNR pelo critério conjuntivo (seção 4.8.2)

Tabela 6 – Qualidade, número de gaussianas e densificação em D3, D4 e D4b

Tabela 7 – Efeito das escalas de D4 e D4b sobre o gradiente acumulado de `conic_0`, por faixa de passos

Tabela 8 – Hashes distintos por *buffer* em repetições de forward, perda e backward com parâmetros congelados

Tabela 9 – Diagnóstico pareado dos `splat.ply`: referência contra as outras nove execuções

Tabela 10 – Tempo de treino e tempo por estágio, por série (segundos)

Tabela B.1 – Teste de Shapiro-Wilk sobre o PSNR de cada série

# LISTA DE ABREVIATURAS E SIGLAS

| Sigla | Significado |
|---|---|
| 3DGS | *3D Gaussian Splatting* |
| 4DGS | *Gaussian Splatting* dinâmico (quatro dimensões) |
| ACO | compilador de *shaders* padrão do driver RADV |
| ADC | controle adaptativo de densidade (*adaptive density control*) |
| API | interface de programação de aplicações (*application programming interface*) |
| CPU | unidade central de processamento (*central processing unit*) |
| CUDA | plataforma de computação paralela da NVIDIA (*Compute Unified Device Architecture*) |
| ECC | código de correção de erros (*error-correcting code*) |
| GPU | unidade de processamento gráfico (*graphics processing unit*) |
| HIP | interface de programação de GPUs da AMD (*Heterogeneous-compute Interface for Portability*) |
| HWE | linha de kernels de habilitação de *hardware* do Ubuntu (*hardware enablement*) |
| IC | intervalo de confiança |
| IEEE | Institute of Electrical and Electronics Engineers |
| IQR | intervalo interquartil (*interquartile range*) |
| JPEG | formato de compressão de imagens com perdas (*Joint Photographic Experts Group*) |
| LPIPS | similaridade perceptual aprendida entre recortes de imagem (*learned perceptual image patch similarity*) |
| MAD | desvio absoluto mediano (*median absolute deviation*) |
| MCMC | Monte Carlo via cadeias de Markov (*Markov chain Monte Carlo*) |
| NeRF | campos de radiância neurais (*neural radiance fields*) |
| PNG | formato de imagem sem perdas (*Portable Network Graphics*) |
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

3.4 Posicionamento deste trabalho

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

6 DISCUSSÃO

6.1 Quão reprodutíveis são as métricas nesta configuração

6.2 O que a dispersão implica para a comparabilidade de resultados publicados

6.3 Repetibilidade e estabilidade

6.4 Atribuição: o que a escada mostra e o que não mostra

6.5 Custo do determinismo e limites do ponto fixo de 32 bits

6.6 Limitações e ameaças à validade

6.6.1 Validade interna

6.6.2 Validade de construto

6.6.3 Validade externa

6.6.4 Verificabilidade

7 CONCLUSÃO

7.1 Trabalhos futuros

REFERÊNCIAS

APÊNDICE A – DESVIOS DO PRÉ-REGISTRO

APÊNDICE B – DIAGNÓSTICO DE NORMALIDADE
