# 1 INTRODUÇÃO

O *3D Gaussian Splatting* (3DGS) reconstrói uma cena a partir de fotografias tiradas ao redor dela e, depois de treinado, gera em tempo real imagens da cena vista de pontos que não foram fotografados (Kerbl et al., 2023). A cena é representada por milhões de gaussianas 3D. Cada uma pode ser vista como uma mancha elipsoidal semitransparente, com posição, forma, cor e opacidade próprias. Para formar uma imagem, o método projeta essas gaussianas na tela e as sobrepõe da mais próxima para a mais distante. O treino ajusta os parâmetros delas: a cada passo, gera a imagem do ponto de vista de uma das fotografias, mede quanto ela difere da foto e corrige cada gaussiana na direção que reduz essa diferença. Na configuração usada neste trabalho são 30.000 passos; na primeira metade deles, o treino também duplica, divide e remove gaussianas (seção 2.1).

Muitos dos trabalhos que seguiram o 3DGS são comparados no conjunto Mip-NeRF 360 (Barron et al., 2022). O modelo é treinado com parte das fotografias de cada cena e avaliado nas restantes, comparando cada uma com a imagem que ele gera do mesmo ponto de vista. A métrica mais citada é a razão sinal-ruído de pico (PSNR), em decibéis: quanto maior, mais a imagem gerada se aproxima da fotografia (seção 2.6). Parte desses trabalhos apresenta como resultado diferenças pequenas. A biblioteca gsplat, por exemplo, declara paridade com a implementação original com 0,05 dB de diferença de PSNR e apresenta recursos com ganhos de 0,03 a 0,18 dB (Ye et al., 2024). O Mip-Splatting relata 0,09 dB acima do 3DGS retreinado pelos próprios autores, na configuração de treino e teste na mesma escala (Yu et al., 2023).

Essas diferenças só têm valor se o mesmo treino, quando repetido, der resultados bem mais próximos entre si do que elas. Neste trabalho, o treino da cena `garden` foi repetido 30 vezes com o VkSplat, uma implementação do 3DGS em Vulkan, com o código como distribuído, a mesma configuração, os mesmos dados e a mesma máquina. As 30 execuções produziram 30 modelos diferentes. A Figura 1 mostra onde eles discordam numa das fotografias de validação: a cor indica quanto cada pixel muda de uma execução para outra. Nessa versão do código, a ordem em que as fotografias entram no treino é embaralhada sem semente, de modo que as execuções não treinam com a mesma sequência (seção 4.5.1). Mesmo com a ordem fixada, porém, nenhuma execução repetiu o modelo de outra (seção 5.2).

Figura 1 – Fotografia de validação da cena `garden` e desvio-padrão de cada pixel entre as imagens geradas pelas 30 execuções de D0

![Fotografia e mapa de discordância entre execuções](figuras/fig_intro_mapa_discordancia.png)

Fonte: elaborado pelo autor (2026), a partir das imagens de validação das execuções de D0; fotografia do conjunto Mip-NeRF 360 (Barron et al., 2022).

Nota: a vista 9, das 24 de validação, foi escolhida por regra fixada antes de ver as imagens: é a de desvio médio por pixel mais próximo da mediana das 24 vistas. Em (b), o desvio-padrão amostral entre as 30 execuções é calculado por pixel, na média dos três canais, em níveis de 0 a 255; a escala de cor vai até o percentil 99,5 do mapa e satura acima dele. O desvio médio na vista é de 3,1 níveis. O mapa mostra onde as execuções discordam, e não o erro em relação à fotografia. Análise descritiva, feita depois das séries e fora do pré-registro.

Em PSNR, essa variação tem o tamanho das diferenças citadas acima. No código como distribuído (série D0), a melhor e a pior das 30 execuções ficam a 0,19 dB uma da outra, e quase um em cada dez pares difere em 0,10 dB ou mais. Com a ordem das imagens fixada e mais duas fontes de variação removidas (degrau D3), nenhum par chega a 0,10 dB, mas 13% dos pares ainda passam de 0,05 dB, e a diferença de dispersão entre D0 e D3 não foi estabelecida estatisticamente (seções 5.3 e 5.4). Como os valores publicados são médias de sete ou nove cenas e os deste trabalho vêm de uma cena só, a comparação vale como ordem de grandeza (seção 6.2).

Em D3, a variação que sobra vem do cálculo dos gradientes, a etapa do treino que indica em que direção corrigir cada gaussiana, chamada backward ou retropropagação (seção 6.4). Cada gaussiana cobre muitos pixels, e o gradiente de cada parâmetro dela é a soma das contribuições de todos esses pixels. Na unidade de processamento gráfico (GPU), milhares de invocações paralelas (*threads*) calculam essas contribuições e as reúnem num mesmo acumulador por adição atômica, na ordem em que chegam, e essa ordem pode mudar de uma execução para outra. Em ponto flutuante, cada adição arredonda o resultado, e por isso somar as mesmas parcelas em outra ordem pode dar outro valor (Goldberg, 1991; Higham, 2002). A Figura 2 mostra isso com três números e com uma soma de mil parcelas.

Figura 2 – Efeito da ordem das parcelas numa soma em ponto flutuante: (a) três números em `float32`; (b) mil parcelas somadas em 20 ordens, em `float32` e como inteiros em ponto fixo

![Não-associatividade da soma em float32](figuras/fig_intro_float32.png)

Fonte: elaborado pelo autor (2026).

Nota: em (b), as parcelas são sorteadas de uma distribuição normal de desvio-padrão 10⁻⁶, com semente 0, e convertidas para `float32`; no inteiro, cada parcela é multiplicada por $2^{40}$, arredondada e somada como inteiro de 32 bits (seção 2.4). Os valores são ilustrativos e não vêm do treino. Com outra semente, o número de resultados distintos em `float32` muda; em inteiro, o resultado é o mesmo em qualquer ordem.

Assim, duas execuções idênticas podem chegar a gradientes que diferem no último bit. Um teste feito neste trabalho sobre a variante com soma de inteiros sugere que o treino amplifica diferenças desse tamanho até o modelo final. Nele, inverter um bit numa gaussiana inicial bastou para que nove de dez execuções tomassem decisões de densificação diferentes já no primeiro evento (seções 5.10 e 6.3). Somadas como inteiros, as parcelas dão o mesmo resultado em qualquer ordem, e foi essa a intervenção testada (seção 2.4).

Em 2023, um colaborador do repositório oficial do 3DGS atribuiu essa variação ao escalonamento da GPU (Snosixtyboo, 2023), e em 2024 um colaborador do nerfstudio apontou a acumulação atômica em ponto flutuante (Maturk, 2024); nenhum dos dois a mediu. O VkSplat (Chen; Ibrahim; Liu, 2026), o NerfBaselines (Kulhanek; Sattler, 2025) e o FreeTimeGS++ (Lee et al., 2026) medem a dispersão entre execuções, mas não a atribuem a mecanismos do código nem medem o custo de eliminá-los (capítulo 3).

## 1.1 Problema e pergunta de pesquisa

Os trabalhos que já medem essa variação no 3DGS não separam a parte que vem das sementes da parte que vem da execução na GPU, nem procuram no código o que a produz (capítulo 3). Falta, portanto, medir essa variação com distribuição e intervalo, separando essas duas partes, e atribuí-la a mecanismos do código. A pergunta de pesquisa é:

> Quão reprodutíveis são as métricas de qualidade no treino de 3D Gaussian Splatting, e o que a dispersão entre execuções nominalmente idênticas implica para a comparabilidade de resultados publicados?

Para responder à segunda parte, além do tamanho da dispersão, é preciso saber de onde ela vem e se ela pode ser eliminada; os objetivos específicos seguem essa divisão.

## 1.2 Objetivos

O objetivo geral é quantificar a dispersão das métricas de qualidade entre execuções nominalmente idênticas do treino de 3DGS, atribuí-la a mecanismos de não-determinismo do código e avaliar o que ela implica para a comparação de resultados publicados.

Os objetivos específicos são:

a) medir a dispersão do PSNR, do índice de similaridade estrutural (SSIM), da métrica perceptual LPIPS (*learned perceptual image patch similarity*) e do número de gaussianas entre execuções nominalmente idênticas do VkSplat, uma implementação do treino de 3DGS em Vulkan, numa GPU AMD de arquitetura RDNA 4;

b) verificar se essa dispersão é da ordem das diferenças de PSNR que trabalhos da área apresentam como resultado;

c) atribuir a dispersão às fontes de não-determinismo do código por uma escada de ablação pré-registrada;

d) implementar uma acumulação determinística em ponto fixo no backward da rasterização e medir seu efeito sobre a dispersão e seu custo em tempo e em qualidade;

e) testar se um treino cujas execuções tomam as mesmas decisões de densificação é também estável sob uma perturbação mínima da condição inicial.

## 1.3 Abordagem e contribuições

Uma auditoria de código identificou quatro fontes de não-determinismo, e o trabalho as remove uma a uma, em degraus cumulativos (D1 a D4), num fork do VkSplat, a partir do código como distribuído (D0). São elas a ordem não semeada das imagens, a escolha do *kernel* de backward por latência medida, a reordenação periódica das gaussianas por chave de Morton e a acumulação em `float32` do backward. Cada degrau é medido por uma série de 10 a 30 treinos da cena `garden`, com 30.000 passos cada. As hipóteses, as estatísticas e os critérios de decisão foram registrados em commit antes de cada série, em estágios. Quando algo saiu diferente do planejado, o desvio é declarado no ponto do texto em que enfraquece uma afirmação (Apêndice A).

As contribuições do trabalho são:

a) a medição da dispersão entre execuções do treino de 3DGS numa cena, com distribuição e intervalo, nas métricas de imagem e nos parâmetros do modelo, distinguindo o código como distribuído do degrau em que só resta a acumulação atômica em `float32`;

b) a atribuição da dispersão por ablação, incluindo o resultado negativo de que 30 execuções por degrau não bastam para separar a contribuição das três primeiras fontes;

c) uma variante determinística da acumulação, que converte cada termo do gradiente para ponto fixo e o soma como inteiro de 32 bits, com a medição do seu efeito, do seu custo e do limite de faixa dinâmica que ela encontra;

d) um teste, com controle placebo, que verifica se um treino que repete as mesmas decisões discretas em todas as execuções continua estável quando se perturba um bit da condição inicial.

## 1.4 Organização do trabalho

O capítulo 2 apresenta os fundamentos; o 3, os trabalhos relacionados; o 4, o método; o 5 e o 6, os resultados e sua discussão; e o 7, as conclusões. Os apêndices trazem os desvios do pré-registro e o diagnóstico de normalidade; os resultados por execução, as verificações de *toolchain*, o ambiente de execução e o diagnóstico pareado dos modelos estão no material suplementar do repositório do trabalho.
