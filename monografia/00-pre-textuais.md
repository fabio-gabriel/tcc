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

O 3D Gaussian Splatting (3DGS) é uma técnica que reconstrói uma cena a partir de fotografias e permite gerar, em tempo real, imagens dela de pontos de vista que não foram fotografados. Muitos trabalhos que vieram depois dele são avaliados nos mesmos conjuntos de cenas, com métricas de qualidade de imagem como a razão sinal-ruído de pico (PSNR). Em parte deles, o ganho apresentado é de centésimos a poucos décimos de decibel. Essas diferenças só têm valor se o mesmo treino, quando repetido, der resultados bem mais próximos entre si. No treino, a unidade de processamento gráfico (GPU) soma em paralelo as contribuições de vários pixels para o gradiente de cada gaussiana, e a ordem dessas somas pode mudar de uma execução para outra. Em ponto flutuante, mudar a ordem de uma soma pode mudar o resultado. Este trabalho mede quanto o resultado do treino varia entre execuções nominalmente idênticas e procura no código o que causa essa variação. Para isso, foi usado um fork do VkSplat, uma implementação do 3DGS em Vulkan, no qual as fontes de variação encontradas no código foram removidas uma de cada vez, numa escada de ablação pré-registrada. No último degrau, a soma em ponto flutuante foi trocada por uma soma de inteiros, que dá o mesmo resultado em qualquer ordem. Cada degrau teve de 10 a 30 treinos da cena garden, do Mip-NeRF 360, numa AMD Radeon RX 9070 XT. Nenhum dos 153 treinos repetiu o modelo de outro. No código como distribuído, quase um em cada dez pares de execuções diferiu em 0,10 dB ou mais, o mesmo tamanho de vários ganhos publicados. Depois de removidas as fontes mais simples, a variação que sobra vem do cálculo dos gradientes, mas, com 30 treinos por degrau, não foi possível medir quanto cada uma dessas fontes contribuía. A soma de inteiros reduziu a variação para cerca de um oitavo, sem eliminá-la. Para manter a qualidade, foi preciso ajustar a escala dos inteiros, porque um dos gradientes varia numa faixa maior do que um inteiro de 32 bits consegue cobrir. Nessa versão, mudar um único bit da condição inicial fez a dispersão subir até um nível que, com dez execuções, não se distinguiu do código original, o que indica que o treino é instável. Na configuração estudada, com o código como distribuído, uma execução de cada variante não basta para distinguir do ruído uma diferença de 0,10 dB. A instabilidade também sugere que mesmo um treino determinístico precisaria ser repetido, porque cada resultado seria só uma amostra entre muitas possíveis. Resultados de treino de 3DGS deveriam, por isso, informar o número de execuções, o que foi fixado e a dispersão obtida.

Palavras-chave: 3D Gaussian Splatting; reprodutibilidade; não-determinismo; aritmética de ponto flutuante; operações atômicas.

# ABSTRACT

3D Gaussian Splatting (3DGS) is a technique that reconstructs a scene from photographs and renders, in real time, images of it from viewpoints that were not photographed. Many later works are evaluated on the same sets of scenes, with image quality metrics such as the peak signal-to-noise ratio (PSNR). In some of them, the reported gain is a few hundredths to a few tenths of a decibel. Such differences only matter if the same training, when repeated, gives results much closer to each other. During training, the graphics processing unit (GPU) adds up in parallel the contributions of many pixels to the gradient of each Gaussian, and the order of these additions can change from one run to the next. In floating point, changing the order of a sum can change its result. This work measures how much the training result varies across nominally identical runs and looks in the code for what causes this variation. To do so, it uses a fork of VkSplat, a Vulkan implementation of 3DGS, in which the sources of variation found in the code were removed one at a time, in a pre-registered ablation ladder. In the last step, the floating-point sum was replaced by an integer sum, which gives the same result in any order. Each step had 10 to 30 training runs of the garden scene, from Mip-NeRF 360, on an AMD Radeon RX 9070 XT. None of the 153 runs reproduced the model of another. In the code as distributed, almost one in ten pairs of runs differed by 0.10 dB or more, the same size as several published gains. After the simpler sources were removed, the remaining variation comes from the gradient computation, but with 30 runs per step it was not possible to measure how much each of those sources contributed. The integer sum reduced the variation to about one eighth, without eliminating it. To keep quality, the integer scale had to be adjusted, because one of the gradients spans a wider range than a 32-bit integer can cover. In that version, changing a single bit of the initial condition raised the dispersion to a level that, with ten runs, could not be distinguished from the original code, which indicates that training is unstable. In the configuration studied, with the code as distributed, one run of each variant is not enough to tell a 0.10 dB difference from noise. The instability also suggests that even deterministic training would need to be repeated, because each result would be just one sample among many possible ones. 3DGS training results should therefore report the number of runs, what was held fixed, and the dispersion obtained.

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
