# 5 RESULTADOS

## 5.1 Integridade das séries

As 153 execuções medidas registraram o dispositivo `AMD Radeon RX 9070 XT (RADV GFX1201)`, árvore de trabalho limpa no fork e o commit esperado para a série, uniforme dentro de cada série. Nenhum log menciona caminho emulado. As contagens do escalonador confirmam o efeito do patch de D2. Em D0 e D1, cada execução escolheu a implementação `PerSplat` em 29.463 a 29.466 passos e `Tensor_0_8_8` em 534 a 537. De D2 em diante, as duas contagens são zero, e o tempo de backward aparece apenas no contador sem escalonamento. Nenhuma execução foi descartada.

## 5.2 H1: identidade bit a bit

As 30 execuções de D0 produziram 30 arquivos `splat.ply` com hashes SHA-256 distintos. Pelo critério do pré-registro, H1 está confirmada. A mesma observação vale para todas as outras séries: 30 hashes distintos em cada um de D1, D2 e D3, 10 em D4, 10 em D4b, 10 em H3b e 3 no placebo. São 153 execuções e 153 modelos com hashes distintos, sem repetição dentro de nenhuma série nem entre séries.

Em D0, esse resultado era garantido pelo desenho: como a ordem das imagens não é semeada, cada execução treina com uma sequência diferente. A parte informativa de H1 começa em D1, onde a ordem é semeada e o modelo continua diferente em toda execução. A explicação de que a diferença vem só do embaralhamento não semeado deixa, portanto, de valer. A persistência em D2 e D3 mostra que ainda resta não-determinismo com o *kernel* de backward fixo e sem reordenação Morton. A persistência em D4 e D4b é o resultado de H3.4 e H3.4b (seções 5.5 e 5.7).

H1 é imune à heterogeneidade de ambiente de D0 a D3. Execuções do mesmo estrato, no mesmo boot, já produzem hashes distintos, de modo que a mudança de kernel Linux ou de `libc6` não pode explicar a diferença.

## 5.3 H2: relevância da dispersão em D0

A Tabela 4 reúne as descritivas de PSNR de todas as séries, e a Figura 4 mostra as execuções individuais.

Tabela 4 – Descritivas de PSNR por série (dB)

| Série | N | Mediana | IQR | MAD | Mínimo | Máximo | Amplitude | IC 95% da mediana | Largura do IC |
|---|---|---|---|---|---|---|---|---|---|
| D0 | 30 | 27,3599 | 0,0530 | 0,0257 | 27,2530 | 27,4435 | 0,1905 | [27,3445; 27,3869] | 0,0423 |
| D1 | 30 | 27,3849 | 0,0384 | 0,0216 | 27,2982 | 27,4285 | 0,1303 | [27,3592; 27,3920] | 0,0328 |
| D2 | 30 | 27,3798 | 0,0423 | 0,0201 | 27,2702 | 27,4505 | 0,1803 | [27,3676; 27,4019] | 0,0343 |
| D3 | 30 | 27,3882 | 0,0334 | 0,0118 | 27,3400 | 27,4344 | 0,0944 | [27,3694; 27,3976] | 0,0282 |
| D4 | 10 | 26,9977 | 0,0038 | 0,0022 | 26,9922 | 27,0165 | 0,0243 | [26,9922; 27,0165] | 0,0243 |
| D4b | 10 | 27,3544 | 0,0040 | 0,0023 | 27,3492 | 27,3581 | 0,0090 | [27,3492; 27,3581] | 0,0090 |
| H3b | 10 | 27,3374 | 0,0296 | 0,0133 | 27,2881 | 27,3547 | 0,0665 | [27,2881; 27,3547] | 0,0665 |
| Placebo | 3 | 27,3551 | 0,0031 | 0,0021 | 27,3512 | 27,3573 | 0,0061 | [27,3512; 27,3573] | 0,0061 |

Fonte: elaborado pelo autor (2026).

Nota: com N = 10 e N = 3, os ranks da fórmula de Le Boudec cobrem toda a amostra, e o intervalo da mediana coincide com a amplitude.

Figura 4 – PSNR final de cada execução, por série

![PSNR final por série](figuras/fig01_psnr_por_serie.png)

Fonte: elaborado pelo autor (2026).

Nota: cada ponto é uma execução, com espalhamento horizontal apenas para visualização; o traço horizontal é a mediana e o retângulo vai do primeiro ao terceiro quartil. A seta indica a escala de 0,10 dB, limiar de relevância de H2. As séries são níveis categóricos e não estão ligadas por linha.

Em D0, 39 dos 435 pares de execuções diferem em pelo menos 0,10 dB de PSNR, uma fração de 9,0%. O critério pré-registrado era uma fração de pelo menos 5%, e H2 está sustentada.

O intervalo de 95% bootstrap da fração, com 10.000 reamostragens, vai de 0,9% a 18,6% e não exclui 5%. Esse intervalo não é o critério pré-registrado, que se aplica à fração observada. A fração foi de 17,8% com N = 10, 14,2% com N = 20 e 9,0% com N = 30, mas a sequência não indica tendência. Em blocos de 10 execuções, a fração de D0 é de 17,8%, 13,3% e 0,0%, e a de D2 é de 0,0%, 17,8% e 0,0%. A fração oscila, assim, do mínimo ao máximo dentro do mesmo degrau. A estimativa de N = 30 é a melhor disponível. H2 foi avaliada em N = 30, antes do ponto de parada que a regra fixava (Apêndice A).

H2 foi formulada sobre D0, o código como distribuído, em que a ordem das imagens é embaralhada sem semente (seção 4.5.1). A mesma estatística foi calculada nos degraus em que a ordem já é semeada, como descritivo fora do critério. A fração de pares com diferença de pelo menos 0,10 dB é de 2,3% em D1, 6,2% em D2 e 0,0% em D3, contra 9,0% em D0. Com pelo menos 0,05 dB, a fração é de 24,4%, 30,1% e 13,3%, contra 37,7%. A maior diferença entre pares é de 0,1303, 0,1803 e 0,0944 dB, contra 0,1905 dB. A subida de D1 para D2, com uma fonte a menos, mostra que essas frações oscilam com N = 30 como as de blocos (seções 5.4 e 6.2).

As 30 execuções de D0 têm 30 valores distintos do número final de gaussianas, de 5.680.208 a 5.826.077 (amplitude de 145.869, IQR de 41.482,75). Têm também 30 sequências distintas de densificação, que já diferem no primeiro evento, no passo 600. A dispersão aparece, portanto, também nos parâmetros do modelo.

As outras grandezas primárias de imagem, SSIM, LPIPS-Alex e LPIPS-VGG (seção 4.7), estão na Tabela 5. Nenhuma hipótese foi formulada sobre elas, e a tabela é descritiva. Em todas as séries, as N execuções têm N valores distintos de cada métrica. Em D0, o SSIM varia 0,0018 entre execuções, e o LPIPS-Alex, 0,0014. Nas três métricas, o IQR é maior em D0 que em D1, D2 e D3, entre os quais não há ordem estável; é menor em D4 e menor ainda em D4b e no placebo, e H3b volta à ordem de D1 a D3. De D0 a D3 e em H3b, o padrão é o do PSNR; já em D4 e D4b, que no PSNR têm IQR próximo, as três métricas dão a D4b o IQR menor. As diferenças de IQR entre D0 e os degraus seguintes não foram testadas e, como as de PSNR (seção 5.4), não devem ser lidas como efeito estabelecido.

Tabela 5 – Descritivas de SSIM e LPIPS por série

| Métrica | Série | N | Mediana | IQR (×10⁻⁴) | Amplitude (×10⁻⁴) |
|---|---|---|---|---|---|
| SSIM | D0 | 30 | 0,8639 | 8,60 | 18,28 |
| SSIM | D1 | 30 | 0,8638 | 3,09 | 9,36 |
| SSIM | D2 | 30 | 0,8638 | 3,31 | 18,06 |
| SSIM | D3 | 30 | 0,8637 | 3,64 | 8,12 |
| SSIM | D4 | 10 | 0,8471 | 0,38 | 0,79 |
| SSIM | D4b | 10 | 0,8638 | 0,06 | 0,15 |
| SSIM | H3b | 10 | 0,8637 | 2,78 | 6,64 |
| SSIM | Placebo | 3 | 0,8638 | 0,02 | 0,05 |
| LPIPS-Alex | D0 | 30 | 0,0764 | 6,17 | 13,98 |
| LPIPS-Alex | D1 | 30 | 0,0760 | 1,45 | 9,15 |
| LPIPS-Alex | D2 | 30 | 0,0760 | 4,74 | 16,02 |
| LPIPS-Alex | D3 | 30 | 0,0761 | 2,20 | 8,77 |
| LPIPS-Alex | D4 | 10 | 0,0998 | 0,52 | 1,17 |
| LPIPS-Alex | D4b | 10 | 0,0759 | 0,21 | 0,71 |
| LPIPS-Alex | H3b | 10 | 0,0760 | 1,32 | 5,65 |
| LPIPS-Alex | Placebo | 3 | 0,0759 | 0,33 | 0,66 |
| LPIPS-VGG | D0 | 30 | 0,1074 | 4,73 | 16,89 |
| LPIPS-VGG | D1 | 30 | 0,1073 | 2,89 | 9,27 |
| LPIPS-VGG | D2 | 30 | 0,1072 | 3,74 | 17,13 |
| LPIPS-VGG | D3 | 30 | 0,1072 | 2,68 | 8,86 |
| LPIPS-VGG | D4 | 10 | 0,1312 | 1,27 | 4,28 |
| LPIPS-VGG | D4b | 10 | 0,1071 | 0,25 | 0,55 |
| LPIPS-VGG | H3b | 10 | 0,1073 | 2,62 | 4,90 |
| LPIPS-VGG | Placebo | 3 | 0,1071 | 0,27 | 0,55 |

Fonte: elaborado pelo autor (2026).

Nota: médias sobre as 24 imagens de validação de cada execução; valores por execução no material suplementar S1. Para o SSIM, maior é melhor; para o LPIPS, menor é melhor. O LPIPS-VGG está sob a convenção de normalização herdada do pipeline do 3DGS, e o LPIPS-Alex, sob a convenção pretendida (seção 4.3); por isso as duas variantes não são comparáveis entre si.

## 5.4 H3.1 a H3.3: atribuição passo a passo

Nenhuma das três hipóteses de atribuição passo a passo foi sustentada em N = 30. A Tabela 6 traz todas as comparações de dispersão do trabalho, inclusive as das seções seguintes.

Tabela 6 – Comparações de dispersão de PSNR pelo critério conjuntivo (seção 4.9.2)

| Comparação | Razão de IQR | IC 95% bootstrap | Fligner-Killeen (p) | Critério | Resultado |
|---|---|---|---|---|---|
| H3.1: D1/D0 | 0,725 | [0,338; 1,756] | 0,310 | redução | não sustentada |
| H3.2: D2/D1 | 1,102 | [0,417; 2,514] | 0,775 | redução | não sustentada |
| H3.3: D3/D2 | 0,790 | [0,334; 2,019] | 0,255 | redução | não sustentada |
| D3/D0 (efeito cumulativo) | 0,631 | [0,276; 1,429] | 0,0548 | redução | não sustentada |
| D4/D3 | 0,115 | [0,028; 0,606] | 2,2·10⁻³ | redução | sustentada |
| D4b/D3 | 0,120 | [0,038; 0,311] | 6,1·10⁻⁴ | redução | sustentada |
| H3b/D0 (primário de H3b) | 0,560 | [0,140; 1,315] | 0,116 | "substancialmente menor" | não satisfeito: H3b sustentada |
| H3b/D4b (secundário de H3b) | 7,388 | [1,595; 22,893] | 0,0139 | aumento | sustentado |
| H3b/D3 (contexto) | 0,887 | [0,211; 2,151] | 0,845 | nenhum | sem diferença detectada |

Fonte: elaborado pelo autor (2026).

Nota: razão de IQR do degrau ou da série no numerador sobre a referência no denominador; 10.000 reamostragens; semente `20260909`. Critério de redução: p < 0,05 e limite superior do IC < 1. Critério de aumento: p < 0,05 e limite inferior do IC > 1.

O teste global de Fligner-Killeen nos quatro degraus D0 a D3 também não rejeita a homogeneidade (p = 0,302). A comparação cumulativa D0 × D3 rejeitava a homogeneidade com N = 20 (p = 0,034, razão de IQR 0,422). Com N = 30, deixou de rejeitar (p = 0,0548, razão 0,631). Aumentar N afastou o resultado do critério, como se espera de efeito inflado por ruído.

A razão de fundo da falta de poder aparece na Figura 5. Em blocos de 10 execuções do mesmo degrau, o IQR de D3 vai de 0,0131 a 0,0477 dB, um fator de 3,6. O IQR do primeiro bloco de D1 (0,0592 dB) é maior que o do primeiro bloco de D0 (0,0449 dB), invertendo a ordem que a escada pretende medir. A variabilidade da própria medida de dispersão entre blocos é da mesma ordem que a diferença de dispersão entre degraus.

Figura 5 – IQR de PSNR por bloco de 10 execuções e com as 30 execuções, de D0 a D3

![IQR por bloco](figuras/fig03_iqr_blocos.png)

Fonte: elaborado pelo autor (2026).

Uma projeção feita em 2026-09-22 contrai o intervalo bootstrap em proporção a $1/\sqrt{N}$, mantendo a razão de 0,631. Por ela, excluir 1 da comparação D0 × D3 exigiria cerca de 95 execuções por degrau, ou cerca de 90 horas de máquina. A projeção é uma inferência aproximada, e foi ela que motivou a parada em N = 30.

D3 tem três estratos de ambiente, com 10 execuções cada (seção 4.4). Separá-los não é critério pré-registrado, e restringir D3 ao estrato de menor dispersão, o que favoreceria H3.3 e a comparação D0 × D3, não foi feito. As medianas dos dois primeiros blocos de D3 diferem em 0,0033 dB (seção 6.6.1).

## 5.5 D4: H3.4 e redução de dispersão

As 10 execuções de D4 produziram 10 hashes distintos. Pelo critério do pré-registro, H3.4 está refutada: tornar inteira a acumulação do backward não eliminou a dispersão, e resta uma fonte de não-determinismo não identificada.

A redução de dispersão, porém, é grande. Pelo critério conjuntivo (seção 4.9.2), a transição D3 → D4 é a primeira da escada que satisfaz o critério (Tabela 6). A razão de IQR é de 0,115, com intervalo de 0,028 a 0,606 e p = 2,2·10⁻³. O IQR de PSNR cai de 0,0334 dB para 0,0038 dB. O critério usa D3 inteiro. Uma análise de sensibilidade restringe D3 ao estrato de ambiente de D4 e D4b (`run020` a `run029`). Ela favorece a redução por construção, porque esse é o bloco de D3 com maior IQR (0,0477 dB). Para D4, dá p = 1,5·10⁻³, razão 0,080 e intervalo [0,020; 0,473]; para D4b, p = 9,0·10⁻⁴, razão 0,084 e intervalo [0,029; 0,345].

O número de gaussianas mostra a mesma redução com mais clareza (Tabela 7). Em D3, as 30 execuções têm 30 valores distintos, com IQR de 15.693,5; em D4, seis valores distintos em 10 execuções, com IQR de 18,25 e amplitude de 104. Cinco execuções terminam com exatamente 5.940.143 gaussianas, e mesmo assim com hashes diferentes; a diferença não é uma permutação das mesmas gaussianas (seção 5.9). Pelo mesmo critério, a comparação de `num_splats` dá p = 7,2·10⁻⁵ e razão de 0,0012, com intervalo de 0 a 0,0064.

A densificação mostra onde as trajetórias se separam (Figura 6). Em D3, as execuções já diferem no primeiro evento de densificação. Em D4, as 10 execuções são idênticas nos 129 primeiros eventos, até o passo 13.400, e começam a divergir no evento seguinte, no passo 13.500; um grupo de cinco é idêntico nos 144. A coincidência das decisões de densificação não implica parâmetros exatamente iguais até ali, as cinco execuções de densificação idêntica também têm hashes distintos.

Figura 6 – Amplitude do número de gaussianas entre execuções após cada evento de densificação

![Divergência na densificação](figuras/fig05_densificacao.png)

Fonte: elaborado pelo autor (2026).

Nota: D3 restrito às execuções `run020` a `run029`, com o mesmo kernel Linux e a mesma `libc6` de D4 e D4b (seção 4.4). Escala logarítmica, com 1 somado para representar a amplitude zero. A curva de D4b é constante em zero e fica sobreposta à de D4 até o passo 13.500.

O custo em qualidade de D4 é alto (Tabela 7). A mediana de PSNR cai 0,39 dB em relação a D3, quase quatro vezes o limiar de relevância de H2. O SSIM cai de 0,8637 para 0,8471, e o LPIPS-Alex sobe de 0,0761 para 0,0998. As escalas de D4 zeravam quase todo o gradiente de cônica (seção 5.6). Isso cria um confundidor para a redução de dispersão, porque otimizar menos graus de liberdade pode, por si, tornar a trajetória menos sensível. D4b foi desenhado para separar esse efeito do da acumulação inteira.

Tabela 7 – Qualidade, número de gaussianas e densificação em D3, D4 e D4b

| Grandeza | D3 (N = 30) | D4 (N = 10) | D4b (N = 10) |
|---|---|---|---|
| PSNR, mediana (dB) | 27,3882 | 26,9977 | 27,3544 |
| PSNR, diferença de mediana em relação a D3 (dB) | — | −0,3905 | −0,0338 |
| SSIM, mediana | 0,8637 | 0,8471 | 0,8638 |
| LPIPS-Alex, mediana | 0,0761 | 0,0998 | 0,0759 |
| LPIPS-VGG, mediana | 0,1072 | 0,1312 | 0,1071 |
| Gaussianas, mediana | 5.807.205,5 | 5.940.143 | 5.830.035 |
| Gaussianas, IQR | 15.693,5 | 18,25 | 0 |
| Gaussianas, valores distintos | 30 | 6 | 1 |
| Primeiro evento de densificação divergente (ordinal, de 144) | 1º | 130º | nenhum |
| Sequências de densificação distintas | 30 | 6 | 1 |
| Hashes distintos do `splat.ply` | 30 | 10 | 10 |

Fonte: elaborado pelo autor (2026).

## 5.6 Medição densa da cônica e o confundidor de D4

A medição densa em D3 (seção 4.10.1) mostrou que o gradiente acumulado de cônica tem faixa dinâmica muito maior do que a amostragem esparsa indicava (Figura 7). Entre os passos 5.000 e 30.000, os percentis de 10%, 50%, 90% e 99% dos valores não nulos ficam em torno de $2^{-35}$, $2^{-28}$, $2^{-22}$ e $2^{-17}$. Já o máximo por passo chega a 7,7·10⁶ (cerca de $2^{23}$) entre os passos 1.000 e 3.050 e a 2,3·10⁶ (cerca de $2^{21}$) entre 15.051 e 30.000. Os picos são raros: a mediana dos máximos por passo no regime fica entre 0,1 e 2. As 16 amostras esparsas por repetição davam máximo de 3,7·10³ e o subestimaram em cerca de três ordens de grandeza. Um acumulador de 32 bits não cobre essa faixa.

Figura 7 – Distribuição do gradiente acumulado de `conic_0` por gaussiana, entre os passos 5.000 e 30.000, e os limites das escalas de D4 e D4b

![Faixa dinâmica da cônica](figuras/fig06_conica_faixa_dinamica.png)

Fonte: elaborado pelo autor (2026).

Nota: histograma do expoente em base 2 somado sobre as três repetições; eixo vertical em escala logarítmica. As linhas marcam os valores abaixo dos quais o termo vira zero e acima dos quais estoura (D4) ou satura pelo indicador aproximado (D4b). O indicador usa o gradiente acumulado; os termos individuais não foram medidos.

A Tabela 8 aplica as escalas de D4 e D4b aos histogramas medidos em trajetórias de D3. Com as escalas de D4, entre 84% e 98% dos valores não nulos de cônica viram zero a partir do passo 1.000, conforme a faixa de passos e a componente. Até o passo 3.050, entre 6% e 13% dos passos têm pelo menos uma gaussiana cujo acumulador estoura. O estouro, por aritmética modular, devolve gradiente com valor e sinal arbitrários. A opacidade também estourou em D4: o máximo denso é 0,288, contra capacidade de 0,125 com $s = 34$, em 18 dos 9.948 passos amostrados.

Tabela 8 – Efeito das escalas de D4 e D4b sobre o gradiente acumulado de `conic_0`, por faixa de passos

| Faixa de passos | D4: fração zerada | D4: passos com ≥ 1 estouro | D4b: fração zerada | D4b: fração saturada (indicador) |
|---|---|---|---|---|
| 0 a 999 | 0,58 | 0,08 | 0,02 | 2,0·10⁻² |
| 1.000 a 3.050 | 0,90 | 0,11 | 0,13 | 3,4·10⁻³ |
| 3.051 a 4.999 | 0,95 | < 0,01 | 0,17 | 1,8·10⁻³ |
| 5.000 a 15.050 | 0,97 | < 0,01 | 0,21 | 9,4·10⁻⁴ |
| 15.051 a 29.999 | 0,98 | 0,01 | 0,24 | 6,7·10⁻⁴ |

Fonte: elaborado pelo autor (2026).

Nota: valores de `conic_0`, com $s = 18$ em D4 e $s = 30$ com limite por termo em $2^{18} - 1$ em D4b. Os outros dois componentes da cônica têm comportamento semelhante; em D4, `conic_2` ($s = 20$) tem fração zerada entre 0,84 e 0,95 a partir do passo 1.000. No regime de 3.051 a 30.000, a fração zerada de D4b é de 0,227, 0,222 e 0,243 nos três componentes, e a saturada, de 8,19·10⁻⁴, 8,11·10⁻⁴ e 6,42·10⁻⁴.

Nada disso afeta o critério de H3.4, porque a soma modular continua independente da ordem. Afeta a qualidade de D4 e a sua leitura como intervenção. Em relação a D3, D4 alterou duas coisas: a acumulação e, na prática, a otimização da forma das gaussianas (seção 5.9).

## 5.7 D4b: H3.4b, dispersão e qualidade

As 10 execuções de D4b produziram 10 hashes distintos. H3.4b está refutada, como o adendo previa: a fonte residual de D4 não foi tocada.

Os dois outros critérios do adendo de D4b foram satisfeitos. A redução de dispersão D3 → D4b é sustentada pelo critério conjuntivo, com razão de IQR de 0,120, intervalo de 0,038 a 0,311 e p = 6,1·10⁻⁴ (Tabela 6). A qualidade fica dentro da margem pré-registrada. A mediana de PSNR de D4b fica 0,034 dB abaixo da de D3, dentro do limite de 0,10 dB do critério QD4b. SSIM, LPIPS-Alex e LPIPS-VGG coincidem com os de D3 na quarta casa decimal (Tabela 7). Em relação a D4, D4b ganha 0,357 dB, cerca de 91% da perda de 0,39 dB.

As 10 execuções de D4b seguem a mesma sequência nos 144 eventos de densificação e terminam com o mesmo número de gaussianas, 5.830.035. Os 10 arquivos têm o mesmo tamanho e hashes distintos. O IQR do número de gaussianas é zero, e o intervalo bootstrap da comparação com D3 fica degenerado em [0; 0] (p = 6,8·10⁻⁵). O resultado é melhor descrito como "mesmo número de gaussianas nas 10 execuções" do que como um intervalo.

Pela tabela de leitura que o adendo fixou antes da série, o desfecho é "redução sustentada e qualidade recuperada". Esse desfecho fortalece a atribuição da redução de dispersão à acumulação inteira e enfraquece o confundidor de D4, sem eliminá-lo. O mesmo resultado é evidência direta a favor da hipótese de que a perda de qualidade de D4 vinha da quantização da cônica (seção 6.5).

A comparação entre D4 e D4b tem só dois pontos de "dose". A supressão da cônica cai de cerca de 97% para cerca de 23%, e a redução de dispersão fica no mesmo nível (0,115 e 0,120, com intervalos sobrepostos). Isso é o que se esperaria se a redução viesse da acumulação. Um acumulador com resolução equivalente à do `float32` separaria os efeitos por completo, mas não foi testado, porque o repositório não tem infraestrutura de atômico de 64 bits. Opacidade, `xy` e `rgb` herdam os limites de D4. Por isso, a comparação D4 × D4b isola a cônica, mas a comparação com D3 não isola tudo.

## 5.8 Onde a divergência nasce

### 5.8.1 Rastreamento de duas execuções de D4

Na rodada com 481 passos amostrados, as duas execuções de D4 ficaram idênticas, bit a bit, nos 21 *buffers* e seis estágios até o passo 14.050. No passo 14.150, todos os *buffers* com conteúdo diferiam, a começar pela projeção. A divergência nasceu entre os passos 14.051 e 14.149, sem passo nem estágio identificados.

Na rodada densa, com todos os passos, as execuções ficaram idênticas até o passo 16.164. No passo 16.165, que não é de densificação nem de *reset* de opacidade, os cinco *buffers* diferem, primeiro no forward. Ou o forward divergiu com entradas idênticas, ou algum parâmetro não monitorado divergiu antes. Nesse segundo caso, como mudou o número de contribuições por pixel, o parâmetro teria de ser a escala ou a rotação.

Nos dois pares, o estado inteiro de D4 fica idêntico por mais de 14 mil passos. Em D3, as três execuções da medição esparsa (seção 4.10.1) já divergem no passo 0: das 137 estatísticas que ela grava por passo (máximos, percentis e mínimo não nulo de cada componente do gradiente, além de campos de geometria), só 71 coincidem. Dois pares, porém, não dão a distribuição do início da divergência. Sem a instrumentação, que altera a temporização (seção 4.10), as densificações de D4 já divergiam no passo 13.500. Isso é compatível com uma fonte rara de início variável e com interferência da instrumentação.

### 5.8.2 Teste de estágios em estado fixo

A Tabela 9 resume as três execuções do teste de estágios.

Tabela 9 – Hashes distintos por *buffer* em repetições de forward, perda e backward com parâmetros congelados

| Execução | Degrau | Passos | K por passo | Forward e perda (3 *buffers*) | Backward (3 *buffers*) | Limite superior de 95% sem eventos |
|---|---|---|---|---|---|---|
| Fase 1 | D3 | 7 pontos, de 1.050 a 29.950 | 20 | 1 hash em cada ponto | 20 hashes em cada ponto (140 em 140) | não se aplica |
| Fase 1 | D4 | os mesmos 7 | 20 | 1 hash em cada ponto | 1 hash em cada ponto | 0,139 por ponto |
| Fase 2 | D4 | 16.050 e 29.950 | 3.406 | 1 hash | 1 hash, exceto `v_rgb` no passo 16.050: 2 hashes, multiplicidades [3.405; 1] | 8,8·10⁻⁴ por ponto |
| Captura | D4 | 16.050 | 10.000 | 1 hash | 1 hash | 3,0·10⁻⁴ |

Fonte: elaborado pelo autor (2026).

Nota: forward e perda: imagem renderizada, contribuições por pixel e gradiente da perda; backward: gradientes de `xy`, da cônica com opacidade e de `rgb`.

Em D3, com entradas idênticas, forward e perda deram um único hash, e o backward deu um gradiente diferente em cada uma das 140 repetições. No estado fixo, o não-determinismo de D3 está inteiro no backward. O controle positivo é aprovado: o teste detecta esse não-determinismo em toda repetição. Em D4, com a mesma instrumentação, nenhum *buffer* variou nas 140 repetições da fase 1 (seção 6.4). Um hash constante seria trivial com *buffers* zerados; como o teste não grava os valores, essa possibilidade só é excluída de forma indireta: os mesmos *buffers* alimentam o otimizador, e D4 treina até cerca de 27 dB.

Na fase 2, uma única repetição deu um `v_rgb` diferente. As multiplicidades [3.405; 1] excluem uma mudança de estado no meio da série. Pela regra fixada antes, o evento é não-determinismo do estágio, mas pode ser de cálculo ou de leitura. Uma falha transitória entre a memória da GPU e o hash na CPU produziria a mesma assinatura, e a máquina não tem memória com correção de erros (ECC).

A captura, em uma trajetória nova, não registrou evento. No conjunto de D4, há 1 evento em 16.952 repetições de estágio. O intervalo de Poisson de 95%, de cerca de 1,5·10⁻⁶ a 3,3·10⁻⁴ por repetição, é só descritivo, porque supõe a mesma taxa em estados diferentes.

Como a GPU fica ociosa a maior parte do tempo instrumentado, o teste pode suprimir uma condição de corrida dependente de temporização (seção 6.6.1). Isso limita o que ele diz sobre a fonte residual, mas não o contraste no backward.

## 5.9 Diagnóstico pareado dos modelos

A Tabela 10 resume o diagnóstico pareado de D3, D4 e D4b, com a mediana entre os nove pares de cada degrau.

Tabela 10 – Diagnóstico pareado dos `splat.ply`: referência contra as outras nove execuções

| Grandeza | D3 (estrato C) | D4 | D4b |
|---|---|---|---|
| Fração de gaussianas com par mútuo | 0,332 | 0,744 (0,744 a 0,865) | 0,926 |
| Razão entre distância dos pares e espaçamento local | 0,76 | 0,32 (0,16 a 0,32) | 0,048 |
| Por índice: fração de gaussianas diferentes | não se aplica | 0,998 (4 pares) | 0,9991 |
| Por índice: mediana de log₂ da diferença em ULP | não se aplica | 20 | 18 |
| Por índice: fração de valores diferentes em escala e rotação | não se aplica | 0,235 e 0,243 | 0,990 e 0,991 |

Fonte: elaborado pelo autor (2026).

Nota: em cada série, a primeira execução é a referência e é comparada com as outras nove. Em D4, a comparação por índice só se aplica aos quatro pares com o mesmo número de gaussianas; entre parênteses, a faixa entre pares quando ela difere da mediana.

Em D3, não há correspondência recuperável entre gaussianas de execuções diferentes. Só um terço delas tem vizinho mútuo, e a distância mediana dos pares é cerca de 0,76 do espaçamento local. Os modelos diferem em estrutura: o número de gaussianas é diferente, e a densificação diverge no primeiro evento.

Em D4 e D4b, as gaussianas se correspondem pelo índice, e a diferença entre execuções é de valor, não de permutação. Cerca de 99,9% delas diferem, com diferença mediana de cerca de $2^{20}$ ULP em D4 e $2^{18}$ ULP em D4b. Escala e rotação são iguais, bit a bit, em cerca de 76% dos valores de D4 e em cerca de 1% dos de D4b. A medição densa indicou que, com o gradiente de cônica quase todo zerado, a forma de grande parte das gaussianas de D4 não era atualizada. Os modelos finais corroboram essa leitura por um caminho independente, mas não demonstram o mecanismo gaussiana a gaussiana.

As demais medidas e duas verificações de leitura fixada antes estão no material suplementar S4. A referência não é atípica, e a calibração com deslocamentos isotrópicos artificiais se mostrou otimista e não dá número para a fração de correspondência em D3.

## 5.10 H3b: estabilidade sob perturbação de um bit

As 10 execuções de H3b passaram nas verificações internas. Em todas, exatamente um valor de 32 bits mudou na releitura, com diferença de 1 ULP, nas 10 gaussianas previstas pela semente. O hash das posições antes da perturbação é o mesmo nas 10, o que confirma que as posições iniciais são idênticas. Os demais parâmetros iniciais não foram conferidos por hash.

O critério primário compara H3b com D0. A razão IQR(H3b)/IQR(D0) é 0,560, com intervalo de 0,140 a 1,315 e p = 0,116 (Tabela 6). A dispersão de H3b não é "substancialmente menor" que a de D0, e H3b está sustentada; o intervalo não exclui uma razão de cerca de um sétimo. O critério secundário é satisfeito: a razão IQR(H3b)/IQR(D4b) é 7,39, com intervalo de 1,60 a 22,89 e p = 0,0139, um aumento sustentado. Pela tabela de leitura do adendo de H3b, o desfecho é "instabilidade": uma mudança de 1 ULP em uma condição inicial produz dispersão sem diferença detectada em relação à de D0 (seção 6.3). Como contexto, fora dos critérios, a razão IQR(H3b)/IQR(D3) é 0,887, com intervalo de 0,211 a 2,151 e p = 0,845, sem diferença detectada.

Em nove das dez execuções de H3b, o bit invertido no passo 0 já muda a primeira densificação, no passo 600, e a sequência difere da de D4b em todos os 144 eventos; essas nove terminam com números de gaussianas distintos entre si. Na décima, a sequência é idêntica à de D4b nos 144 eventos e termina com o mesmo número de gaussianas, 5.830.035, com PSNR dentro da faixa de D4b. A causa não foi investigada.

O controle placebo mostrou o *setter* inócuo. As três execuções placebo terminaram com 5.830.035 gaussianas, o número de D4b, e com a sequência dos 144 eventos de densificação idêntica à de D4b. Os PSNR ficam dentro da faixa de D4b, e os hashes são distintos, como em D4b. Pela leitura fixada antes, o aumento de dispersão de H3b sobre D4b é atribuído ao bit invertido, dentro do limite de N = 3.

## 5.11 Tempo de treino e custo das intervenções

A Tabela 11 traz o tempo de treino e o tempo dos dois estágios mais caros, registrados pelo próprio VkSplat. O tempo de treino não inclui a avaliação, feita em CPU.

Tabela 11 – Tempo de treino e tempo por estágio, por série (segundos)

| Série | Tempo de treino, mediana (IQR) | Backward da rasterização, mediana | Projeção, backward e otimizador fundidos, mediana |
|---|---|---|---|
| D0 | 833,7 (5,9) | 189,6 | 424,3 |
| D1 | 836,7 (2,7) | 189,9 | 426,0 |
| D2 | 827,0 (4,3) | 180,6 | 425,4 |
| D3 | 942,5 (4,2) | 251,7 | 449,6 |
| D4 | 870,5 (3,1) | 175,0 | 453,7 |
| D4b | 873,7 (1,4) | 178,6 | 452,1 |
| H3b | 875,5 (3,2) | 178,5 | 452,3 |

Fonte: elaborado pelo autor (2026).

Desligar a reordenação Morton custa tempo. D3 é 14,0% mais lento que D2 no treino completo, e o estágio de backward da rasterização fica 39% mais lento, de 180,6 s para 251,7 s. Em relação a D3, a acumulação em ponto fixo não teve custo de tempo. D4 e D4b são 7,6% e 7,3% mais rápidos que D3, e o estágio de backward cai para 175,0 s e 178,6 s. A causa dessa diferença não foi investigada. A versão inteira só emite o atômico quando o termo quantizado é diferente de zero, e em D4 e D4b uma parte do gradiente de cônica é zerada. O tipo de instrução atômica também muda. A observação é descritiva.
