# 5 RESULTADOS

Os resultados seguem a ordem das hipóteses e dos testes do capítulo 4. Todos os números saem dos arquivos em `dados/` e foram recalculados em 2026-10-18 pelos scripts de análise e por `monografia/figuras/gerar_figuras.py`. Os valores de PSNR são dados com quatro casas decimais, a precisão em que as diferenças de interesse aparecem; os valores por execução estão no Apêndice B.

## 5.1 Integridade das séries

As 153 execuções medidas registraram o dispositivo `AMD Radeon RX 9070 XT (RADV GFX1201)`, árvore de trabalho limpa no fork e o commit esperado para a série, uniforme dentro de cada série. Nenhum log menciona caminho emulado. As contagens do escalonador confirmam o efeito do patch de D2: em D0 e D1, a implementação `PerSplat` foi escolhida em 29.463 a 29.466 passos e `Tensor_0_8_8` em 534 a 537, por execução; de D2 em diante, as duas contagens são zero e o tempo de backward aparece apenas no contador sem escalonamento. Nenhuma execução foi descartada.

## 5.2 H1: identidade bit a bit

As 30 execuções de D0 produziram 30 arquivos `splat.ply` com hashes SHA-256 distintos. Pelo critério do pré-registro, H1 está confirmada. A mesma observação vale para todas as outras séries: 30 hashes distintos em cada um de D1, D2 e D3, 10 em D4, 10 em D4b, 10 em H3b e 3 no placebo. São 153 execuções e 153 modelos com hashes distintos, sem repetição dentro de nenhuma série nem entre séries.

O resultado mais informativo é a persistência em D1. Com a ordem das imagens semeada, a explicação de que a diferença vem só do embaralhamento não semeado deixa de valer, e o modelo continua diferente em toda execução. A persistência em D2 e D3 mostra que ainda resta não-determinismo com o *kernel* de backward fixo e sem reordenação Morton. A persistência em D4 e D4b é o resultado de H3.4 e H3.4b (seções 5.5 e 5.7).

H1 é imune à heterogeneidade de ambiente de D0 a D3. Execuções do mesmo estrato, no mesmo boot, já produzem hashes distintos, de modo que a mudança de kernel ou de `libc6` não pode explicar a diferença.

## 5.3 H2: relevância da dispersão em D0

A Tabela 4 reúne as descritivas de PSNR de todas as séries, e a Figura 1 mostra as execuções individuais.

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

Fonte: elaborado pelo autor (2026), a partir dos `eval.json` em `dados/<série>/run*/`.

Nota: com N = 10 e N = 3, os ranks da fórmula de Le Boudec cobrem toda a amostra, e o intervalo da mediana coincide com a amplitude.

Figura 1 – PSNR final de cada execução, por série

![PSNR final por série](figuras/fig01_psnr_por_serie.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/<série>/run*/eval.json`.

Nota: cada ponto é uma execução, com espalhamento horizontal apenas para visualização; o traço horizontal é a mediana e o retângulo vai do primeiro ao terceiro quartil. A seta indica a escala de 0,10 dB, limiar de relevância de H2. As séries são níveis categóricos e não estão ligadas por linha.

Em D0, 39 dos 435 pares de execuções diferem em pelo menos 0,10 dB de PSNR, uma fração de 9,0%. O critério pré-registrado era uma fração de pelo menos 5%, e H2 está sustentada. A Figura 2 mostra a distribuição das diferenças entre pares.

Figura 2 – Diferença absoluta de PSNR entre os 435 pares de execuções de D0

![Diferenças de PSNR entre pares em D0](figuras/fig02_h2_pares_d0.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/D0/run*/eval.json`.

Três qualificações acompanham esse resultado. A primeira é a incerteza: o intervalo de 95% bootstrap da fração, com 10.000 reamostragens, vai de 0,9% a 18,6% e não exclui 5%. Esse intervalo não é o critério pré-registrado, que se aplica à fração observada, e entra aqui como declaração de incerteza. A segunda é a instabilidade do estimador. A fração foi de 17,8% com N = 10, 14,2% com N = 20 e 9,0% com N = 30, mas a sequência não indica tendência: em blocos de 10 execuções, a fração de D0 é de 17,8%, 13,3% e 0,0%, e a de D2 é de 0,0%, 17,8% e 0,0%, oscilando do mínimo ao máximo dentro do mesmo degrau. A estimativa de N = 30 é a melhor disponível. A terceira é a parada em N = 30, que não seguiu a regra do §5.1 (desvio R-1): H2 foi avaliada nesse ponto, e não no ponto de parada pré-registrado.

As 30 execuções de D0 têm 30 valores distintos do número final de gaussianas, de 5.680.208 a 5.826.077 (amplitude de 145.869, IQR de 41.482,75), e 30 sequências distintas de densificação, que já diferem no primeiro evento, no passo 600. A dispersão aparece, portanto, também nos parâmetros do modelo, e não só nas métricas de imagem.

## 5.4 H3.1 a H3.3: atribuição passo a passo

Nenhuma das três hipóteses de atribuição passo a passo foi sustentada em N = 30. A Tabela 5 traz todas as comparações de dispersão do trabalho, inclusive as das seções seguintes, e a Figura 4 as representa.

Tabela 5 – Comparações de dispersão de PSNR pelo procedimento do §5.2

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
| H3b/D3 (contexto) | 0,887 | [0,211; 2,151] | 0,845 | nenhum | indistinguível |

Fonte: elaborado pelo autor (2026), a partir de `dados/`, com `experimentos/analisar_d4b.py`, `experimentos/analisar_h3b.py` e `monografia/figuras/gerar_figuras.py`.

Nota: razão de IQR do degrau ou da série no numerador sobre a referência no denominador; 10.000 reamostragens; semente `20260909`. Critério de redução: p < 0,05 e limite superior do IC < 1. Critério de aumento: p < 0,05 e limite inferior do IC > 1.

O teste global de Fligner-Killeen nos quatro degraus D0 a D3 também não rejeita a homogeneidade (p = 0,302). A comparação cumulativa D0 × D3, que não é uma hipótese própria, mostra o comportamento que justifica o escrutínio maior sobre achados favoráveis. Com N = 20, o teste rejeitava a homogeneidade (p = 0,034, razão de IQR 0,422); com N = 30, deixou de rejeitar (p = 0,0548), e a razão subiu para 0,631. Aumentar N afastou o resultado do critério, o que é o esperado quando um efeito estimado com amostra menor estava inflado por ruído.

Um episódio semelhante ocorreu entre D1 e D2. Com N = 20, D2 tinha mais dispersão que D1 (razão de 1,335), o que seria estranho, porque D2 remove uma fonte; com N = 30, a razão caiu para 1,102, com intervalo de 0,417 a 2,514. O comportamento é o de ruído de amostragem e não exige explicação física.

A razão de fundo da falta de poder aparece na Figura 3. Em blocos de 10 execuções do mesmo degrau, o IQR de D3 vai de 0,0131 a 0,0477 dB, um fator de 3,6. O IQR do primeiro bloco de D1 (0,0592 dB) é maior que o do primeiro bloco de D0 (0,0449 dB), invertendo a ordem que a escada pretende medir. A variabilidade da própria medida de dispersão entre blocos é da mesma ordem que a diferença de dispersão entre degraus.

Figura 3 – IQR de PSNR por bloco de 10 execuções e com as 30 execuções, de D0 a D3

![IQR por bloco](figuras/fig03_iqr_blocos.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/D0` a `dados/D3`.

Uma projeção feita em 2026-09-22, que contrai o intervalo bootstrap em proporção a $1/\sqrt{N}$ mantendo a razão de 0,631, indicou que excluir 1 da comparação D0 × D3 exigiria cerca de 95 execuções por degrau, ou cerca de 90 horas de máquina. A projeção é uma inferência aproximada, e foi ela que motivou a parada em N = 30 (desvio R-1).

Figura 4 – Razões de IQR de PSNR, com intervalo de 95% bootstrap, para todas as comparações

![Razões de IQR](figuras/fig04_razoes_iqr.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/`, pelo procedimento do §5.2 do pré-registro.

Nota: escala logarítmica; a linha tracejada marca razão 1 (dispersões iguais). O valor p é o do teste de Fligner-Killeen.

D3 tem três estratos de ambiente, com 10 execuções cada (seção 4.4). Separar D3 por estrato não é critério pré-registrado, e restringir D3 ao estrato de menor dispersão reforçaria, por seleção posterior de subconjunto favorável, as conclusões a favor de D3 (H3.3 e a comparação D0 × D3); isso não foi feito. O que se pode dizer sobre os estratos é descritivo: as medianas dos dois primeiros blocos de D3 diferem em 0,0033 dB, e com N = 10 por bloco não se decide se o ambiente alterou a dispersão.

## 5.5 D4: H3.4 e redução de dispersão

As 10 execuções de D4 produziram 10 hashes distintos. Pelo critério do pré-registro, H3.4 está refutada: tornar inteira a acumulação do backward não eliminou a dispersão, e resta uma fonte de não-determinismo não identificada.

A redução de dispersão, porém, é grande. Pelo procedimento do §5.2, a transição D3 → D4 é a primeira da escada que satisfaz o critério (Tabela 5): razão de IQR de 0,115, com intervalo de 0,028 a 0,606 e p = 2,2·10⁻³. O IQR de PSNR cai de 0,0334 dB para 0,0038 dB. Restrita a D3 ao estrato de ambiente de D4 (`run020` a `run029`), como análise de sensibilidade e não como critério, a comparação dá p = 1,5·10⁻³, razão de 0,080 e intervalo de 0,020 a 0,473. O caderno de campo registra para essa análise o intervalo de 0,021 a 0,481; o recálculo a partir dos dados dá 0,020 a 0,473, e é esse o valor adotado. A análise de sensibilidade é favorável à redução por construção, e não deve ser lida como reforço: o estrato `run020` a `run029` é o bloco de D3 com maior IQR (0,0477 dB), e a escolha dele se justifica por ser o ambiente de D4, não pela dispersão. A conclusão pelo critério pré-registrado, com D3 inteiro, não muda.

O número de gaussianas mostra a mesma redução com mais clareza (Tabela 6). Em D3, as 30 execuções têm 30 valores distintos, com IQR de 15.693,5; em D4, seis valores distintos em 10 execuções, com IQR de 18,25 e amplitude de 104. Cinco execuções terminam com exatamente 5.940.143 gaussianas, e mesmo assim com hashes diferentes. Pelo §5.2, a comparação de `num_splats` dá p = 7,2·10⁻⁵ e razão de 0,0012, com intervalo de 0 a 0,0064.

A densificação mostra onde as trajetórias se separam (Figura 5). Em D3, as execuções já diferem no primeiro evento de densificação. Em D4, as 10 execuções são idênticas nos 129 primeiros eventos, até o passo 13.500, e um grupo de cinco é idêntico nos 144. D4 transformou um não-determinismo que se manifesta de imediato num evento raro e tardio. A coincidência das decisões de densificação não implica parâmetros bit a bit iguais até ali: as cinco execuções de densificação idêntica também têm hashes distintos.

Figura 5 – Amplitude do número de gaussianas entre execuções após cada evento de densificação

![Divergência na densificação](figuras/fig05_densificacao.png)

Fonte: elaborado pelo autor (2026), a partir das linhas de densificação dos logs em `dados/<série>/run*/`.

Nota: D3 restrito às execuções `run020` a `run029`, do mesmo estrato de ambiente de D4 e D4b; escala logarítmica, com 1 somado para representar a amplitude zero. A curva de D4b é constante em zero e fica sobreposta à de D4 até o passo 13.500.

O custo em qualidade de D4 é alto (Tabela 6). A mediana de PSNR cai 0,39 dB em relação a D3, quase quatro vezes o limiar de relevância de H2; o SSIM cai de 0,8637 para 0,8471 e o LPIPS-Alex sobe de 0,0761 para 0,0998. A seção 5.6 mostra que essa perda não pode ser atribuída ao determinismo: as escalas de D4 zeravam quase todo o gradiente de cônica. A mesma observação cria um confundidor para a redução de dispersão, porque otimizar menos graus de liberdade pode, por si, tornar a trajetória menos sensível. D4b foi desenhado para separar os dois efeitos.

Tabela 6 – Qualidade, número de gaussianas e densificação em D3, D4 e D4b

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
| Primeiro evento de densificação divergente (de 144) | 0 | 129 | nenhum |
| Sequências de densificação distintas | 30 | 6 | 1 |
| Hashes distintos do `splat.ply` | 30 | 10 | 10 |

Fonte: elaborado pelo autor (2026), a partir de `dados/D3`, `dados/D4` e `dados/D4b`.

O diagnóstico dos `.ply` de D4, feito em 2026-10-05, mostrou que a diferença não é uma permutação das mesmas gaussianas. Nenhum par de execuções tem o mesmo multiconjunto de registros, e nos quatro pares com o mesmo número de gaussianas de 99,0% a 99,85% delas diferem em pelo menos um parâmetro, com as gaussianas alinhadas pelo índice e a diferença mediana em torno de $2^{20}$ ULP (seção 5.9).

## 5.6 Medição densa da cônica e o confundidor de D4

A medição densa em D3 (seção 4.10.1) mostrou que o gradiente acumulado de cônica tem faixa dinâmica muito maior do que a amostragem esparsa indicava (Figura 6). Entre os passos 5.000 e 30.000, os percentis de 10%, 50%, 90% e 99% dos valores não nulos ficam em torno de $2^{-35}$, $2^{-28}$, $2^{-22}$ e $2^{-17}$, enquanto o máximo por passo chega a 7,7·10⁶ entre os passos 1.000 e 3.050 e a 2,3·10⁶ entre 15.051 e 30.000, cerca de $2^{23}$. Os picos são raros: a mediana dos máximos por passo no regime fica entre 0,1 e 2. As 16 amostras esparsas por repetição davam máximo de 3,7·10³ e o subestimaram em cerca de três ordens de grandeza. Um acumulador de 32 bits não cobre essa faixa.

Figura 6 – Distribuição do gradiente acumulado de `conic_0` por gaussiana, entre os passos 5.000 e 30.000, e os limites das escalas de D4 e D4b

![Faixa dinâmica da cônica](figuras/fig06_conica_faixa_dinamica.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/conica/conica_rep0{0,1,2}.ndjson.gz`.

Nota: histograma do expoente em base 2 somado sobre as três repetições; eixo vertical em escala logarítmica. As linhas marcam os valores abaixo dos quais o termo vira zero e acima dos quais estoura (D4) ou satura pelo indicador aproximado (D4b). O indicador usa o gradiente acumulado, e não os termos individuais, que não foram medidos.

A Tabela 7 aplica as escalas de D4 e D4b aos histogramas medidos em trajetórias de D3. Com as escalas de D4, entre 84% e 98% dos valores não nulos de cônica viram zero a partir do passo 1.000, conforme a faixa de passos e a componente, e entre 6% e 13% dos passos até o 3.050 têm pelo menos uma gaussiana cujo acumulador estoura. O estouro, por aritmética modular, devolve gradiente com valor e sinal arbitrários. A opacidade também estourou em D4: o máximo denso é 0,288, contra capacidade de 0,125 com $s = 34$, em 18 dos 9.948 passos amostrados. Os componentes `xy` e `rgb` não foram medidos densamente, e não se sabe se estouraram.

Tabela 7 – Efeito das escalas de D4 e D4b sobre o gradiente acumulado de `conic_0`, por faixa de passos

| Faixa de passos | D4: fração zerada | D4: passos com ≥ 1 estouro | D4b: fração zerada | D4b: fração saturada (indicador) |
|---|---|---|---|---|
| 0 a 999 | 0,58 | 0,08 | 0,02 | 2,0·10⁻² |
| 1.000 a 3.050 | 0,90 | 0,11 | 0,13 | 3,4·10⁻³ |
| 3.051 a 4.999 | 0,95 | < 0,01 | 0,17 | 1,8·10⁻³ |
| 5.000 a 15.050 | 0,97 | < 0,01 | 0,21 | 9,4·10⁻⁴ |
| 15.051 a 29.999 | 0,98 | 0,01 | 0,24 | 6,7·10⁻⁴ |

Fonte: elaborado pelo autor (2026), a partir de `dados/conica/`, com `experimentos/analisar_conica_d4b.py`.

Nota: valores de `conic_0`, com $s = 18$ em D4 e $s = 30$ com limite por termo em $2^{18} - 1$ em D4b. Os outros dois componentes da cônica têm comportamento semelhante; em D4, `conic_2` ($s = 20$) tem fração zerada entre 0,84 e 0,95 a partir do passo 1.000. No regime de 3.051 a 30.000, a fração zerada de D4b é de 0,227, 0,222 e 0,243 nos três componentes, e a saturada, de 8,19·10⁻⁴, 8,11·10⁻⁴ e 6,42·10⁻⁴.

Nada disso afeta o critério de H3.4, porque a soma modular continua independente da ordem. Afeta a qualidade de D4 e a sua leitura como intervenção: D4 alterou duas coisas em relação a D3, a acumulação e, na prática, a otimização da forma das gaussianas. O diagnóstico pareado corrobora a segunda alteração por outro caminho (seção 5.9).

## 5.7 D4b: H3.4b, dispersão e qualidade

As 10 execuções de D4b produziram 10 hashes distintos. H3.4b está refutada, como o adendo previa: a fonte residual de D4 não foi tocada.

Os dois outros critérios do §11.12.6 foram satisfeitos. A redução de dispersão D3 → D4b é sustentada pelo §5.2, com razão de IQR de 0,120, intervalo de 0,038 a 0,311 e p = 6,1·10⁻⁴ (Tabela 5). A qualidade volta ao nível de D3: a mediana de PSNR de D4b fica 0,034 dB abaixo da de D3, dentro do limite de 0,10 dB do critério QD4b, e SSIM, LPIPS-Alex e LPIPS-VGG coincidem com os de D3 na quarta casa decimal (Tabela 6). Em relação a D4, D4b ganha 0,357 dB, cerca de 91% da perda de 0,39 dB.

As 10 execuções de D4b seguem a mesma sequência nos 144 eventos de densificação e terminam com o mesmo número de gaussianas, 5.830.035; os 10 arquivos têm o mesmo tamanho e hashes distintos. A divergência de D4b é só de valor, sem cruzar nenhum limiar de decisão. O IQR do número de gaussianas é zero, e o intervalo bootstrap da comparação com D3 fica degenerado em [0; 0] (p = 6,8·10⁻⁵); o resultado é melhor descrito como "mesmo número de gaussianas nas 10 execuções" do que como um intervalo.

Pela tabela de leitura fixada antes da série (§11.12.6), o desfecho "redução sustentada e qualidade recuperada" fortalece a atribuição da redução de dispersão à acumulação inteira e enfraquece o confundidor de D4. O confundidor não desaparece, porque D4b ainda zera cerca de 23% do gradiente de cônica no regime, pelo indicador medido em trajetórias de D3. O mesmo resultado não refuta a hipótese de que a perda de qualidade de D4 vinha da quantização da cônica, e dá evidência direta a favor dela.

Três ressalvas acompanham esse resultado favorável. A comparação entre D4 e D4b tem só dois pontos de "dose": a supressão da cônica cai de cerca de 97% para cerca de 23%, e a redução de dispersão fica no mesmo nível (0,115 e 0,120, com intervalos sobrepostos). Isso é o que se esperaria se a redução viesse da acumulação, mas um acumulador com resolução equivalente à do `float32`, que separaria os efeitos por completo, não foi testado, porque o repositório não tem infraestrutura de atômico de 64 bits. Opacidade, `xy` e `rgb` herdam os limites de D4, de modo que a comparação D4 × D4b isola a cônica, mas a comparação com D3 não isola tudo. E, restrita a D3 ao estrato de D4b como sensibilidade, a comparação dá p = 9,0·10⁻⁴, razão de 0,084 e intervalo de 0,029 a 0,345; como em D4, esse estrato é o bloco de D3 de maior IQR, e a sensibilidade é favorável por construção.

## 5.8 Onde a divergência nasce

### 5.8.1 Rastreamento de duas execuções de D4

Na rodada com 481 amostras, duas execuções instrumentadas de D4 ficaram idênticas, bit a bit, nos 21 *buffers* monitorados, em todos os seis estágios e em todas as amostras do passo 0 ao 14.050. Na amostra seguinte, no passo 14.150, todos os *buffers* com conteúdo diferem, a começar pela projeção. Como a projeção do passo 14.150 só lê os parâmetros deixados pelo passo anterior, a divergência nasceu em algum passo entre 14.051 e 14.149, sem que a amostragem permita dizer qual nem em que estágio.

Na rodada densa, com todos os passos amostrados e cinco *buffers*, as duas execuções ficaram idênticas em todo passo de 0 a 16.164. No passo 16.165 os cinco *buffers* diferem, e o primeiro estágio a diferir, na ordem do *pipeline*, é o forward (a imagem renderizada e o número de contribuições por pixel). O passo 16.165 não é de densificação, que termina no passo 14.900, nem de *reset* de opacidade, de modo que a densificação está descartada como origem para esse par. Duas explicações continuam compatíveis com os dados: o forward do passo 16.165 ter produzido resultado diferente a partir de entradas idênticas, ou um parâmetro não monitorado ter divergido antes. A diferença no número de contribuições por pixel, que depende da geometria e não da cor, restringe a segunda explicação a escala ou rotação.

O contraste com D3 é direto. Na medição esparsa de gradientes em D3, já no passo 0 apenas 71 dos 137 campos estatísticos dos gradientes coincidem entre as três repetições. Em D3 a divergência nasce no primeiro backward; em D4, o estado inteiro fica idêntico por mais de 14 mil passos nos dois pares observados.

Dois limites se aplicam. São dois pares, isto é, duas observações do início da divergência, e não a sua distribuição. E as execuções instrumentadas sincronizam a GPU a cada amostra; nas séries sem instrumentação, as densificações de D4 já divergiam no passo 13.500, antes do início observado nos pares, o que é compatível com uma fonte rara de início variável e também com interferência da instrumentação.

### 5.8.2 Teste de estágios em estado fixo

A Tabela 8 resume as três execuções do teste de estágios.

Tabela 8 – Hashes distintos por *buffer* em repetições de forward, perda e backward com parâmetros congelados

| Execução | Degrau | Passos | K por passo | Forward e perda (3 *buffers*) | Backward (3 *buffers*) | Limite superior de 95% sem eventos |
|---|---|---|---|---|---|---|
| Fase 1 | D3 | 7 pontos, de 1.050 a 29.950 | 20 | 1 hash em cada ponto | 20 hashes em cada ponto (140 em 140) | não se aplica |
| Fase 1 | D4 | os mesmos 7 | 20 | 1 hash em cada ponto | 1 hash em cada ponto | 0,139 por ponto |
| Fase 2 | D4 | 16.050 e 29.950 | 3.406 | 1 hash | 1 hash, exceto `v_rgb` no passo 16.050: 2 hashes, multiplicidades [3.405; 1] | 8,8·10⁻⁴ por ponto |
| Captura | D4 | 16.050 | 10.000 | 1 hash | 1 hash | 3,0·10⁻⁴ |

Fonte: elaborado pelo autor (2026), a partir de `dados/estagios/estagios_D3.json`, `estagios_D4.json`, `estagios_D4_fase2.json` e `estagios_D4_captura.json`.

Nota: forward e perda: imagem renderizada, contribuições por pixel e gradiente da perda; backward: gradientes de `xy`, da cônica com opacidade e de `rgb`. O limite supõe repetições independentes e taxa constante.

Em D3, com entradas idênticas, forward e perda deram um único hash em 140 repetições, e cada uma das 140 repetições do backward produziu um gradiente diferente. No estado fixo, o não-determinismo de D3 está inteiro no backward, onde estão os atômicos de `float32`. O resultado aprova o controle positivo: o teste detecta não-determinismo no backward, e o detecta em toda repetição.

Em D4, nenhum *buffer* variou nas 140 repetições da fase 1. O contraste entre 140 de 140 e 0 de 140, com a mesma instrumentação, é a evidência no nível de estágio de que a acumulação inteira elimina o não-determinismo frequente do backward. Hash constante seria trivial se os *buffers* estivessem zerados; o arquivo não grava os valores, mas os mesmos *buffers* alimentam o otimizador, e D4 treina até cerca de 27 dB, o que exclui gradiente identicamente nulo de forma indireta.

Na fase 2, uma única repetição do passo 16.050 produziu um `v_rgb` diferente das outras 3.405, com todos os outros *buffers* iguais. As multiplicidades [3.405; 1] excluem uma mudança de estado no meio da série. A regra fixada antes classifica o evento como evidência de não-determinismo daquele estágio, com duas qualificações. Só os *buffers* com hash foram conferidos como entradas idênticas, e o backward também lê intermediários recalculados a cada repetição. E a cadeia de leitura, da memória da GPU até o hash na CPU, faz parte da observação; uma falha transitória de leitura produziria a mesma assinatura, e a máquina não tem memória com correção de erros (ECC). O arquivo não registra em qual repetição o evento ocorreu. Em D4 a soma de `v_rgb` é inteira e independente da ordem, de modo que, se o evento estiver no cálculo, algum termo foi diferente, faltou ou se duplicou, e a fonte seria de natureza diferente da não-associatividade. Isso é inferência.

A captura, com 10.000 repetições do passo 16.050 numa trajetória nova, não registrou nenhum evento. Somando as execuções de D4, há 1 evento em 16.952 repetições de estágio, com intervalo de Poisson de 95% de cerca de 1,5·10⁻⁶ a 3,3·10⁻⁴ por repetição; a soma supõe a mesma taxa em estados diferentes e é apenas descritiva. O evento da fase 2 ficou sem caracterização, e não se sabe se foi de cálculo ou de leitura. A busca pela fonte residual foi encerrada nesse ponto.

O teste tem um limite próprio de sensibilidade. Cerca de 97% do tempo de cada repetição nos pontos tardios é a leitura e o hash na CPU, e a GPU fica ociosa a maior parte do tempo instrumentado. Uma condição de corrida dependente de temporização pode estar suprimida em D3 e D4; isso não afeta o contraste no backward, que é sobre os atômicos de `float32`, mas limita o que o teste diz sobre a fonte residual. As três execuções de D4 do teste terminaram com 5.940.143, 5.940.699 e 5.940.524 gaussianas; as duas últimas, sem repetições antes do fim da densificação, ficaram acima do máximo da série D4 (5.940.245). Uma execução nova cai fora da faixa de 10 com probabilidade de cerca de 2/11, e duas seguidas acima dela, com cerca de 3%; o script do teste não grava o ambiente, e uma mudança de ambiente não pode ser excluída. A observação fica registrada sem interpretação.

## 5.9 Diagnóstico pareado dos modelos

A Tabela 9 resume o diagnóstico pareado de D3, D4 e D4b, com a mediana entre os nove pares de cada degrau.

Tabela 9 – Diagnóstico pareado dos `splat.ply`: referência contra as outras nove execuções

| Grandeza | D3 (`run020` × `run021`–`029`) | D4 (`run000` × `run001`–`009`) | D4b (`run000` × `run001`–`009`) |
|---|---|---|---|
| Espaçamento local mediano entre gaussianas | 1,45·10⁻³ | 1,24·10⁻³ | 1,45·10⁻³ |
| Fração de gaussianas com par mútuo | 0,332 | 0,744 (0,744 a 0,865) | 0,926 |
| Distância mediana dos pares | 1,10·10⁻³ | 3,98·10⁻⁴ (2,00 a 3,99·10⁻⁴) | 6,94·10⁻⁵ |
| Razão entre distância e espaçamento | 0,76 | 0,32 (0,16 a 0,32) | 0,048 |
| Validação pelo índice: acerto / cobertura | sem correspondência conhecida | 0,91 / 0,75 (4 pares) | 0,968 / 0,896 |
| Rotação nos pares, mediana (rad) | 1,46 | 0 (64% exatamente zero) | 0,028 |
| Diferença de log da escala nos pares, mediana | 1,40 | 0 (66% exatamente zero) | 0,039 |
| Diferença de opacidade nos pares, mediana | 0,111 | 0,0094 | 0,0030 |
| Diferença de cor (`f_dc`) nos pares, mediana | 0,248 | 0,065 | 0,012 |
| Por índice: fração de gaussianas diferentes | não se aplica | 0,998 (4 pares) | 0,9991 |
| Por índice: mediana de log₂ da diferença em ULP | não se aplica | 20 | 18 |
| Por índice: fração de valores diferentes em escala e rotação | não se aplica | 0,235 e 0,243 | 0,990 e 0,991 |

Fonte: elaborado pelo autor (2026), a partir de `dados/diag_pareado/D3.json`, `D4.json` e `D4b.json`.

Nota: distâncias nas unidades da cena reconstruída. Em D4, a comparação por índice só se aplica aos quatro pares com o mesmo número de gaussianas; entre parênteses, a faixa entre pares quando ela difere da mediana.

Em D3, não há correspondência recuperável entre gaussianas de execuções diferentes. Só um terço delas tem vizinho mútuo, a distância dos pares é cerca de 0,76 do espaçamento local, e as diferenças nos pares, como rotação mediana de cerca de 84 graus, são as de gaussianas não relacionadas. Dois modelos de D3 diferem em estrutura, na escala do próprio espaçamento entre gaussianas: o número de gaussianas é diferente e a densificação diverge no primeiro evento. Não existe "a mesma gaussiana" em duas execuções de D3 para comparar.

Em D4 e D4b, as gaussianas se correspondem pelo índice, e a diferença é de valor, em cerca de 99,9% delas. A diferença mediana é de cerca de $2^{20}$ ULP em D4 e de $2^{18}$ ULP em D4b. Em D4, escala e rotação são iguais, bit a bit, em cerca de 76% dos valores entre execuções; em D4b, só em cerca de 1%. Esse resultado corrobora, pelos modelos finais, o que a medição densa indicou pelos gradientes: com o gradiente de cônica quase todo zerado, a forma de grande parte das gaussianas de D4 não era atualizada e ficava igual entre execuções. É corroboração por um caminho independente, e não demonstração do mecanismo gaussiana a gaussiana.

Duas verificações, com leitura fixada antes, completam o diagnóstico. A referência não é atípica: o par D4b `run001` × `run002` tem distância mediana de 6,918·10⁻⁵, contra 6,942·10⁻⁵ dos pares com a referência (razão de 0,997), e o par D3 `run021` × `run022`, 1,103·10⁻³ contra 1,103·10⁻³ (razão de 1,000). A calibração com deslocamentos isotrópicos artificiais da própria referência superestimou a cobertura observada em 0,077, 0,095 e 0,12 nos três pontos conferíveis, acima da tolerância de 0,05 fixada antes; pela regra, a calibração é otimista e não fornece um número para a fração de correspondência em D3. A causa provável, inferida, é que a deriva real tem cauda mais pesada que a do deslocamento gaussiano: em D4b, o percentil 99 da distância dos pares é 8,3·10⁻⁴, enquanto uma distribuição de Maxwell com a mesma mediana teria percentil 99 de cerca de 1,5·10⁻⁴. Os detalhes estão no Apêndice F.

## 5.10 H3b: estabilidade sob perturbação de um bit

As 10 execuções de H3b passaram nas verificações internas: em todas, exatamente um valor de 32 bits mudou na releitura, com diferença de 1 ULP, nas 10 gaussianas previstas pela semente; o hash das posições antes da perturbação é o mesmo nas 10, o que confirma que a inicialização é determinística.

O critério primário compara H3b com D0. A razão IQR(H3b)/IQR(D0) é 0,560, com intervalo de 0,140 a 1,315 e p = 0,116 (Tabela 5). A dispersão de H3b não é "substancialmente menor" que a de D0, e H3b está sustentada. O critério secundário dá evidência positiva de amplificação: a razão IQR(H3b)/IQR(D4b) é 7,39, com intervalo de 1,60 a 22,89 e p = 0,0139, um aumento sustentado. Pela tabela de leitura do §11.14.5, o desfecho é "instabilidade": uma mudança de 1 ULP numa condição inicial produz dispersão que não se distingue da de D0. Como contexto, fora dos critérios, a razão IQR(H3b)/IQR(D3) é 0,887, com intervalo de 0,211 a 2,151 e p = 0,845: a dispersão causada por um bit não se distingue da causada pelos atômicos de `float32` em D3.

Tabela 10 – Descritivas de H3b, do placebo e das séries de referência

| Série | N | PSNR, mediana (dB) | PSNR, IQR (dB) | PSNR, amplitude (dB) | SSIM, mediana | LPIPS-Alex, mediana | Gaussianas, valores distintos | Primeiro evento de densificação divergente |
|---|---|---|---|---|---|---|---|---|
| D0 | 30 | 27,3599 | 0,0530 | 0,1905 | 0,8639 | 0,0764 | 30 | 0 |
| D3 | 30 | 27,3882 | 0,0334 | 0,0944 | 0,8637 | 0,0761 | 30 | 0 |
| D4b | 10 | 27,3544 | 0,0040 | 0,0090 | 0,8638 | 0,0759 | 1 | nenhum |
| H3b | 10 | 27,3374 | 0,0296 | 0,0665 | 0,8637 | 0,0760 | 10 | 0 |
| Placebo | 3 | 27,3551 | 0,0031 | 0,0061 | 0,8638 | 0,0759 | 1 | nenhum (sequência idêntica à de D4b) |

Fonte: elaborado pelo autor (2026), a partir de `dados/D0`, `dados/D3`, `dados/D4b`, `dados/H3b` e `dados/H3b_placebo`.

O bit invertido no passo 0 já muda a primeira densificação, no passo 600: as 10 execuções de H3b têm 10 sequências distintas de densificação e 10 números finais de gaussianas, de 5.829.634 a 5.866.007.

A assimetria do critério primário, que sustenta H3b por omissão, não explica o resultado sozinha, porque o secundário mostra aumento com limite inferior de 1,6. Em sentido contrário, o primário não exclui que a dispersão de H3b seja metade da de D0: o limite inferior do intervalo é 0,14.

O controle placebo mostrou o *setter* inócuo. As três execuções placebo terminaram com 5.830.035 gaussianas, o número de D4b, e com a sequência dos 144 eventos de densificação idêntica à de D4b; os PSNR (27,3551, 27,3512 e 27,3573 dB) ficam dentro da faixa de D4b (27,3492 a 27,3581 dB), e os hashes são distintos, como em D4b. Regravar o *buffer* de posições com os mesmos dados não muda a trajetória. Pela leitura fixada antes, o aumento de dispersão de H3b sobre D4b é atribuído ao bit invertido, dentro do limite de N = 3.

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

Fonte: elaborado pelo autor (2026), a partir de `time_elapsed` e `breakdown` dos `train.json` em `dados/<série>/run*/`.

Desligar a reordenação Morton custa tempo. D3 é 14,0% mais lento que D2 no treino completo, e o estágio de backward da rasterização fica 39% mais lento, de 180,6 s para 251,7 s, o que é coerente com a perda da coalescência de acesso à memória que a reordenação provê. A acumulação em ponto fixo não teve custo positivo nesta implementação: D4 e D4b são 7,6% e 7,3% mais rápidos que D3, e o estágio de backward cai para 175,0 s e 178,6 s. A causa dessa diferença não foi investigada. A versão inteira só emite o atômico quando o termo quantizado é diferente de zero, e em D4 e D4b uma parte do gradiente de cônica é zerada; o tipo de instrução atômica também muda. A observação é descritiva.

## 5.12 H4

H4 não foi executada. Nenhuma execução foi feita para ela, pelos motivos registrados na seção 4.9.
