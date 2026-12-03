# 1 INTRODUÇÃO

O *3D Gaussian Splatting* (3DGS) reconstrói uma cena a partir de fotografias tiradas ao redor dela e, depois de treinado, gera em tempo real imagens da cena vista de pontos que não foram fotografados (Kerbl et al., 2023). A cena é representada por milhões de gaussianas 3D, que se podem imaginar como manchas elipsoidais semitransparentes, cada uma com posição, forma, cor e opacidade próprias. Para formar uma imagem, o método projeta essas gaussianas na tela e as sobrepõe da mais próxima para a mais distante. O treino ajusta os parâmetros delas: a cada passo, gera a imagem do ponto de vista de uma das fotografias, mede quanto ela difere da foto e corrige cada gaussiana na direção que reduz essa diferença. Na configuração usada neste trabalho são 30.000 passos; na primeira metade deles, o treino também duplica, divide e remove gaussianas (seção 2.1).

Muitos dos trabalhos que seguiram o 3DGS são comparados no conjunto Mip-NeRF 360 (Barron et al., 2022). O modelo é treinado com parte das fotografias de cada cena e avaliado nas restantes, comparando cada uma com a imagem que ele gera do mesmo ponto de vista. A métrica mais citada é a razão sinal-ruído de pico (PSNR), em decibéis: quanto maior, mais a imagem gerada se aproxima da fotografia (seção 2.6). Parte desses trabalhos apresenta como resultado diferenças pequenas. A biblioteca gsplat, por exemplo, declara paridade com a implementação original com 0,05 dB de diferença de PSNR e apresenta recursos com ganhos de 0,03 a 0,18 dB (Ye et al., 2024). O Mip-Splatting relata 0,09 dB acima do 3DGS retreinado pelos próprios autores, na configuração de treino e teste na mesma escala (Yu et al., 2023).

Diferenças dessa ordem só são informativas se o mesmo treino, repetido, produzir resultados muito mais próximos entre si do que elas, e isso não é garantido. Neste trabalho, o treino da cena `garden` foi repetido 30 vezes com o VkSplat, uma implementação do 3DGS em Vulkan, com o código como distribuído, a mesma configuração, os mesmos dados e a mesma máquina. As 30 execuções produziram 30 modelos diferentes. A Figura 1 mostra onde eles discordam numa das fotografias de validação: a cor indica quanto cada pixel muda de uma execução para outra. Nessa versão do código, a ordem em que as fotografias entram no treino é embaralhada sem semente, de modo que as execuções não treinam com a mesma sequência (seção 4.5.1). Mesmo com a ordem fixada, porém, nenhuma execução repetiu o modelo de outra (seção 5.2).

Figura 1 – Fotografia de validação da cena `garden` e desvio-padrão de cada pixel entre as imagens geradas pelas 30 execuções de D0

![Fotografia e mapa de discordância entre execuções](figuras/fig_intro_mapa_discordancia.png)

Fonte: elaborado pelo autor (2026), a partir das imagens de validação das execuções de D0; fotografia do conjunto Mip-NeRF 360 (Barron et al., 2022).

Nota: a vista 9, das 24 de validação, foi escolhida por regra fixada antes de ver as imagens: é a de desvio médio por pixel mais próximo da mediana das 24 vistas. Em (b), o desvio-padrão amostral entre as 30 execuções é calculado por pixel, na média dos três canais, em níveis de 0 a 255; a escala de cor vai até o percentil 99,5 do mapa e satura acima dele. O desvio médio na vista é de 3,1 níveis. O mapa mostra onde as execuções discordam, e não o erro em relação à fotografia. Análise descritiva, feita depois das séries e fora do pré-registro.

Medida em PSNR, essa variação tem o tamanho das diferenças citadas acima. No código como distribuído (série D0), o PSNR da melhor execução supera o da pior em 0,19 dB, e 9,0% dos pares de execuções diferem em pelo menos 0,10 dB. No degrau D3, em que a ordem das imagens está fixada e outras duas fontes de variação do código foram removidas, a amplitude é de 0,09 dB: nenhum par chega a 0,10 dB, mas 13,3% chegam a 0,05 dB (seção 5.3). A diferença de dispersão entre D0 e D3 não foi estabelecida estatisticamente (seção 5.4). Os valores publicados são médias sobre sete ou nove cenas, e os deste trabalho são de uma cena só, de modo que a comparação é de ordem de grandeza (seção 6.2). Ainda assim, nos dois casos, repetir o treino sem mudar nada já produz diferenças do tamanho das que a literatura apresenta como paridade ou ganho.

A causa imediata da variação que resta em D3 está no cálculo dos gradientes, a etapa do treino que indica em que direção corrigir cada gaussiana, chamada backward ou retropropagação (seção 6.4). Uma gaussiana cobre muitos pixels, e o gradiente de cada um dos seus parâmetros é a soma das contribuições de todos eles. Na unidade de processamento gráfico (GPU), essas contribuições são calculadas por milhares de invocações paralelas (*threads*) e reunidas num mesmo acumulador por adição atômica, na ordem em que as invocações chegam. Essa ordem não é determinada e pode mudar de uma execução para outra. Em ponto flutuante, a ordem das parcelas muda o resultado: cada adição arredonda, e por isso a adição não é associativa (Goldberg, 1991; Higham, 2002). A Figura 2 mostra o efeito com três números e com uma soma de mil parcelas. Duas execuções idênticas podem, assim, obter gradientes diferentes no último bit. Um teste deste trabalho, feito sobre a variante com acumulação inteira, sugere que o treino amplifica diferenças desse tamanho até o modelo final: com um bit invertido numa gaussiana inicial, nove de dez execuções já tomam decisões diferentes no primeiro evento de densificação, que compara valores com limiares fixos (seções 5.10 e 6.3). Somadas como inteiros, as mesmas parcelas dão o mesmo resultado em qualquer ordem; essa é a ideia da intervenção testada neste trabalho (seção 2.4).

Figura 2 – Efeito da ordem das parcelas numa soma em ponto flutuante: (a) três números em `float32`; (b) mil parcelas somadas em 20 ordens, em `float32` e como inteiros em ponto fixo

![Não-associatividade da soma em float32](figuras/fig_intro_float32.png)

Fonte: elaborado pelo autor (2026).

Nota: em (b), as parcelas são sorteadas de uma distribuição normal de desvio-padrão 10⁻⁶, com semente 0, e convertidas para `float32`; no inteiro, cada parcela é multiplicada por $2^{40}$, arredondada e somada como inteiro de 32 bits (seção 2.4). Os valores são ilustrativos e não vêm do treino. Com outra semente, o número de resultados distintos em `float32` muda; em inteiro, o resultado é o mesmo em qualquer ordem.

O fenômeno já é conhecido. Em repositórios públicos, colaboradores do 3DGS e do nerfstudio o atribuíram ao escalonamento da GPU e à acumulação atômica em ponto flutuante, sem medi-lo (Maturk, 2024; Snosixtyboo, 2023). Trabalhos recentes relatam a dispersão entre execuções com estatística declarada, mas não a atribuem a mecanismos específicos do código nem medem o custo de eliminá-los (Chen; Ibrahim; Liu, 2026; Kulhanek; Sattler, 2025; Lee et al., 2026). O capítulo 3 detalha essas fontes.

## 1.1 Problema e pergunta de pesquisa

O problema que este trabalho aborda é a falta de uma medida, com distribuição e intervalo, de quanto as métricas de qualidade do treino de 3DGS variam entre execuções nominalmente idênticas, e de quais mecanismos produzem essa variação. A pergunta de pesquisa é:

> Quão reprodutíveis são as métricas de qualidade no treino de 3D Gaussian Splatting, e o que a dispersão entre execuções nominalmente idênticas implica para a comparabilidade de resultados publicados?

Responder à segunda parte exige saber, além do tamanho da dispersão, de onde ela vem e se pode ser eliminada, e é isso que os objetivos específicos desdobram.

## 1.2 Objetivos

O objetivo geral é quantificar a dispersão das métricas de qualidade entre execuções nominalmente idênticas do treino de 3DGS, atribuí-la a mecanismos de não-determinismo do código e avaliar o que ela implica para a comparação de resultados publicados.

Os objetivos específicos são:

a) medir a dispersão do PSNR, do índice de similaridade estrutural (SSIM), da métrica perceptual LPIPS (*learned perceptual image patch similarity*) e do número de gaussianas entre execuções nominalmente idênticas do VkSplat, uma implementação do treino de 3DGS em Vulkan, numa GPU AMD de arquitetura RDNA 4;

b) verificar se essa dispersão é da ordem das diferenças de PSNR que trabalhos da área apresentam como resultado;

c) atribuir a dispersão às fontes de não-determinismo do código por uma escada de ablação pré-registrada;

d) implementar uma acumulação determinística em ponto fixo no backward da rasterização e medir seu efeito sobre a dispersão e seu custo em tempo e em qualidade;

e) testar se um treino cujas execuções tomam as mesmas decisões de densificação é também estável sob uma perturbação mínima da condição inicial.

## 1.3 Abordagem e contribuições

Uma auditoria de código identificou quatro fontes de não-determinismo, e o trabalho as remove uma a uma, em degraus cumulativos (D1 a D4), num fork do VkSplat, a partir do código como distribuído (D0). São elas a ordem não semeada das imagens, a escolha do *kernel* de backward por latência medida, a reordenação periódica das gaussianas por chave de Morton e a acumulação em `float32` do backward. Cada degrau é medido por uma série de 10 a 30 treinos da cena `garden`, com 30.000 passos cada. Hipóteses, estatísticas e critérios foram pré-registrados em commit, em estágios, antes das séries que governam; os desvios e a ordem real dos eventos são declarados onde enfraquecem uma afirmação.

As contribuições do trabalho são:

a) a medição, com distribuição e intervalo, da dispersão entre execuções do treino de 3DGS, por cena, em métricas de imagem e em parâmetros do modelo, separando o código como distribuído, com a ordem das imagens não semeada, do degrau em que só restam os atômicos de `float32`;

b) a atribuição da dispersão por ablação, incluindo o resultado negativo de que 30 execuções por degrau não bastam para separar a contribuição das três primeiras fontes;

c) uma variante determinística da acumulação, que converte cada termo do gradiente para ponto fixo e o soma como inteiro de 32 bits, com a medição do seu efeito, do seu custo e do limite de faixa dinâmica que ela encontra;

d) um teste que separa a repetição das decisões discretas do treino da sua estabilidade, por uma perturbação de um bit com controle placebo.

## 1.4 Organização do trabalho

O capítulo 2 apresenta os fundamentos; o 3, os trabalhos relacionados; o 4, o método; o 5 e o 6, os resultados e sua discussão; e o 7, as conclusões. Os apêndices trazem os desvios do pré-registro e o diagnóstico de normalidade; os resultados por execução, as verificações de *toolchain*, o ambiente de execução e o diagnóstico pareado dos modelos estão no material suplementar do repositório do trabalho.
