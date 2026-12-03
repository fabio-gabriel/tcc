# CAPA

UNIVERSIDADE FEDERAL DO CEARÁ

CENTRO DE TECNOLOGIA

DEPARTAMENTO DE ENGENHARIA DE TELEINFORMÁTICA

CURSO DE GRADUAÇÃO EM ENGENHARIA DE COMPUTAÇÃO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES E ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA

FORTALEZA

2026

# FOLHA DE ROSTO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES E ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA

> Trabalho de Conclusão de Curso apresentado ao Curso de Graduação em Engenharia de Computação do Centro de Tecnologia da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de bacharel em Engenharia de Computação.
>
> Orientador: Prof. José Gilvan Rodrigues Maia.

FORTALEZA

2026

# FICHA CATALOGRÁFICA

[TO DO: ficha catalográfica]

# FOLHA DE APROVAÇÃO

FÁBIO GABRIEL ESTEVES IVO GOMES

REPRODUTIBILIDADE EM TREINO DE 3D GAUSSIAN SPLATTING: DISPERSÃO ENTRE EXECUÇÕES E ACUMULAÇÃO ATÔMICA NÃO-ASSOCIATIVA

> Trabalho de Conclusão de Curso apresentado ao Curso de Graduação em Engenharia de Computação do Centro de Tecnologia da Universidade Federal do Ceará, como requisito parcial à obtenção do grau de bacharel em Engenharia de Computação.

Aprovada em: ___/___/______.

BANCA EXAMINADORA

Prof. José Gilvan Rodrigues Maia (Orientador)
Universidade Federal do Ceará (UFC)

(membro da banca a definir)

(membro da banca a definir)

# EPÍGRAFE

"Every decision is made in darkness. Only by making a choice can we learn whether it was right or not."

(OUTER WILDS, 2019)

# RESUMO

O treino de 3D Gaussian Splatting (3DGS) acumula gradientes com adições atômicas em ponto flutuante, que a unidade de processamento gráfico executa em ordem não determinada. Como essa adição não é associativa, execuções nominalmente idênticas podem produzir modelos diferentes. Este trabalho mede a dispersão das métricas de qualidade entre essas execuções, atribui-a a mecanismos do código e discute o que ela implica para a comparação de resultados publicados. O método é uma escada de ablação pré-registrada, executada num fork do VkSplat com a cena garden do Mip-NeRF 360 e uma AMD Radeon RX 9070 XT. Em degraus cumulativos, a escada remove a ordem não semeada das imagens, a escolha do *kernel* por latência, a reordenação das gaussianas e, por último, a acumulação em ponto flutuante, que passa a ser feita com inteiros em ponto fixo. Os 153 treinos medidos produziram 153 modelos diferentes, conferidos por hash, inclusive com a ordem das imagens semeada. No código como distribuído, que não semeia essa ordem, a razão sinal-ruído de pico (PSNR) teve mediana de 27,36 dB e intervalo interquartil de 0,053 dB em 30 execuções, e 9,0% dos pares diferiram em pelo menos 0,10 dB, tamanho comparável ao de ganhos relatados na área. No degrau em que só restavam as adições atômicas, nenhum par chegou a 0,10 dB, mas 13,3% chegaram a 0,05 dB. Nesse degrau, com os parâmetros congelados, o backward (retropropagação) produziu um gradiente diferente em cada uma de 140 repetições, enquanto a renderização e a perda não variaram. Com 30 execuções por degrau, não foi possível estabelecer a contribuição das três primeiras fontes, isoladas ou somadas. A acumulação inteira reduziu o intervalo interquartil a cerca de um oitavo do degrau anterior, sem eliminar a dispersão, e só manteve a qualidade depois de refeita a escala do gradiente da cônica, cuja faixa dinâmica um inteiro de 32 bits não cobre. Na variante com a escala refeita, as dez execuções tomam as mesmas decisões de densificação. Mesmo assim, inverter o bit menos significativo de uma coordenada de uma gaussiana inicial multiplicou por 7,4 o intervalo interquartil dessa variante, até um nível que o teste, com dez execuções, não distinguiu do código original, o que indica um treino instável. Nesta configuração, uma execução de cada variante por cena não basta para separar do ruído uma diferença de um décimo de decibel no código como distribuído, nem uma de poucas centésimas quando só restam as adições atômicas. A instabilidade sugere que nem um treino determinístico dispensaria repetir execuções, porque cada resultado seria só uma amostra de uma distribuição. Recomenda-se, por isso, que resultados de treino de 3DGS informem o número de execuções, o que foi fixado e a dispersão obtida.

Palavras-chave: 3D Gaussian Splatting; reprodutibilidade; não-determinismo; aritmética de ponto flutuante; operações atômicas.

# ABSTRACT

Training 3D Gaussian Splatting (3DGS) accumulates gradients through floating-point atomic additions, which the graphics processing unit executes in an undetermined order. Because this addition is not associative, nominally identical runs can produce different models. This work measures the dispersion of quality metrics across such runs, attributes it to mechanisms in the code, and discusses its implications for comparing published results. The method is a pre-registered ablation ladder, run on a fork of VkSplat with the garden scene from Mip-NeRF 360 and an AMD Radeon RX 9070 XT. In cumulative steps, the ladder removes the unseeded image order, the latency-based kernel selection, the reordering of Gaussians and, last, floating-point accumulation, which is replaced by fixed-point integers. The 153 measured training runs produced 153 different models, checked by hash, including those with a seeded image order. In the code as distributed, which does not seed that order, the peak signal-to-noise ratio (PSNR) had a median of 27.36 dB and an interquartile range of 0.053 dB over 30 runs, and 9.0% of pairs differed by at least 0.10 dB, comparable in size to gains reported in the field. In the step where only the atomic additions remained, no pair reached 0.10 dB, but 13.3% reached 0.05 dB. In that step, with parameters frozen, the backward pass produced a different gradient in each of 140 repetitions, while rendering and the loss did not vary. With 30 runs per step, the contribution of the first three sources, individually or combined, could not be established. Integer accumulation reduced the interquartile range to about one eighth of that of the previous step, without eliminating dispersion, and kept quality only after the scale of the conic gradient was redone, since a 32-bit integer does not cover its dynamic range. In the rescaled variant, the ten runs make the same densification decisions. Even so, flipping the least significant bit of one coordinate of one initial Gaussian multiplied the interquartile range of that variant by 7.4, to a level that the test, with ten runs, did not distinguish from the original code, which indicates unstable training. In this configuration, one run of each variant per scene is not enough to separate from noise a difference of a tenth of a decibel in the code as distributed, nor one of a few hundredths when only the atomic additions remain. The instability suggests that not even deterministic training would make repeated runs unnecessary, because each result would be only one sample from a distribution. 3DGS training results should therefore report the number of runs, what was held fixed, and the dispersion obtained.

Keywords: 3D Gaussian Splatting; reproducibility; nondeterminism; floating-point arithmetic; atomic operations.

# LISTA DE FIGURAS

[A paginação das listas e do sumário será gerada na versão em LaTeX.]

Figura 1 – Fotografia de validação da cena `garden` e desvio-padrão de cada pixel entre as imagens geradas pelas 30 execuções de D0

Figura 2 – Efeito da ordem das parcelas numa soma em ponto flutuante: (a) três números em `float32`; (b) mil parcelas somadas em 20 ordens, em `float32` e como inteiros em ponto fixo

Figura 3 – Delineamento experimental: degraus da escada de ablação, séries derivadas de D4b e testes complementares

Figura 4 – PSNR final de cada execução, por série

Figura 5 – IQR de PSNR por bloco de 10 execuções e com as 30 execuções, de D0 a D3

Figura 6 – Amplitude do número de gaussianas entre execuções após cada evento de densificação

Figura 7 – Distribuição do gradiente acumulado de `conic_0` por gaussiana, entre os passos 5.000 e 30.000, e os limites das escalas de D4 e D4b

Figura B.1 – Gráficos Q-Q do PSNR contra a distribuição normal

# LISTA DE QUADROS

Quadro 1 – Termos e o sentido adotado neste trabalho

Quadro 2 – Trabalhos de 3DGS que reportam dispersão entre execuções e este trabalho

Quadro 3 – Estratos de ambiente por série

Quadro 4 – Escada de ablação

Quadro 5 – Hipóteses, critérios de decisão e origem do critério

Quadro A.1 – Desvios do pré-registro que afetam afirmações

# LISTA DE TABELAS

Tabela 1 – Estágios do pré-registro e sua relação com as séries medidas

Tabela 2 – Ambiente de execução

Tabela 3 – Escalas de ponto fixo por componente em D4 e D4b

Tabela 4 – Descritivas de PSNR por série (dB)

Tabela 5 – Descritivas de SSIM e LPIPS por série

Tabela 6 – Comparações de dispersão de PSNR pelo critério conjuntivo (seção 4.9.2)

Tabela 7 – Qualidade, número de gaussianas e densificação em D3, D4 e D4b

Tabela 8 – Efeito das escalas de D4 e D4b sobre o gradiente acumulado de `conic_0`, por faixa de passos

Tabela 9 – Hashes distintos por *buffer* em repetições de forward, perda e backward com parâmetros congelados

Tabela 10 – Diagnóstico pareado dos `splat.ply`: referência contra as outras nove execuções

Tabela 11 – Tempo de treino e tempo por estágio, por série (segundos)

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
| MSE | erro quadrático médio (*mean squared error*) |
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

2.6 PSNR e estatísticas de dispersão

3 TRABALHOS RELACIONADOS

3.1 Reconhecimento do fenômeno em repositórios públicos

3.2 Trabalhos de 3DGS que reportam dispersão entre execuções

3.3 Determinismo e variância em aprendizado de máquina

3.4 Posicionamento deste trabalho

4 METODOLOGIA

4.1 Visão geral do método e tipos de afirmação

4.2 Pré-registro em estágios

4.3 Objeto experimental

4.4 Ambiente de execução

4.5 Escada de ablação

4.5.1 Degraus D0 a D3

4.5.2 Degrau D4: acumulação em ponto fixo com atômicos inteiros

4.5.3 Degrau D4b: escala da cônica pelo regime, com limite por termo

4.6 Procedimento de execução e critérios de invalidação

4.7 Grandezas medidas

4.8 Hipóteses e critérios de refutação

4.9 Plano estatístico

4.9.1 Descritivas e intervalo da mediana

4.9.2 Comparação de dispersão entre degraus

4.9.3 Estatística de H2 e limiar de relevância

4.9.4 Regra de parada

4.10 Testes complementares

4.10.1 Medição de gradientes e medição densa da cônica

4.10.2 Rastreamento da divergência em D4

4.10.3 Teste de estágios em estado fixo

4.10.4 Diagnóstico pareado dos modelos

4.10.5 H3b e controle placebo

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
