# 1 INTRODUÇÃO

O *3D Gaussian Splatting* (3DGS) representa uma cena por milhões de gaussianas 3D otimizadas a partir de fotografias e a renderiza em tempo real por rasterização (Kerbl et al., 2023). Muitos dos trabalhos que o seguiram são avaliados no conjunto Mip-NeRF 360 (Barron et al., 2022) por métricas de qualidade de imagem como a razão sinal-ruído de pico (PSNR), e parte deles apresenta como resultado diferenças pequenas. A biblioteca gsplat, por exemplo, declara paridade com a implementação original com 0,05 dB de diferença de PSNR e apresenta recursos com ganhos de 0,03 a 0,18 dB (Ye et al., 2024). O Mip-Splatting relata 0,09 dB acima do 3DGS retreinado pelos próprios autores, na configuração de treino e teste na mesma escala (Yu et al., 2023).

Diferenças dessa ordem só são informativas se o mesmo treino, repetido, produzir resultados muito mais próximos entre si do que elas, e isso não é garantido. O backward do 3DGS acumula os gradientes de cada gaussiana com adições atômicas em ponto flutuante executadas por milhares de invocações paralelas da unidade de processamento gráfico (GPU). A adição em ponto flutuante não é associativa (Goldberg, 1991; Higham, 2002), e a ordem em que as invocações executam não é determinada. Duas execuções idênticas, com a mesma cena, a mesma semente, o mesmo código e a mesma máquina, podem portanto somar os mesmos termos em ordens diferentes, obter gradientes diferentes no último bit e seguir trajetórias de otimização diferentes.

Em 2023, no repositório oficial do 3DGS, um colaborador reconheceu que a implementação sempre terá alguma aleatoriedade causada pelo escalonamento da GPU (Snosixtyboo, 2023), e em 2024 um colaborador do nerfstudio a atribuiu à acumulação atômica de gradientes em ponto flutuante (Maturk, 2024). Trabalhos recentes também relatam dispersão entre execuções: o artigo do VkSplat apresenta intervalos de confiança sobre cinco treinos (Chen; Ibrahim; Liu, 2026), o NerfBaselines reporta desvio-padrão sobre quatro treinos independentes (Kulhanek; Sattler, 2025) e o FreeTimeGS++ dedica uma seção à variação entre execuções em 3DGS dinâmico (Lee et al., 2026). O artigo do VkSplat não declara a semente. A primeira versão do NerfBaselines fixava as sementes, mas não informava a dispersão, e a segunda, que a informa, não declara o protocolo de semente. O FreeTimeGS++ fixa a inicialização num experimento, mas em 3DGS dinâmico (seção 3.2). Nenhum dos três atribui a dispersão a mecanismos específicos do código nem mede o custo de eliminá-los.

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

Uma auditoria de código identificou quatro fontes de não-determinismo, e o trabalho as remove uma a uma, em degraus cumulativos, num fork do VkSplat. São elas a ordem não semeada das imagens, a escolha do *kernel* de backward por latência medida, a reordenação periódica das gaussianas por chave de Morton e a acumulação em `float32` do backward. Cada degrau é medido por uma série de 10 a 30 treinos da cena `garden`, com 30.000 passos cada. Hipóteses, estatísticas e critérios foram pré-registrados em commit, em estágios, antes das séries que governam; os desvios e a ordem real dos eventos são declarados onde enfraquecem uma afirmação.

As contribuições do trabalho são:

a) a medição, com distribuição e intervalo, da dispersão entre execuções do treino de 3DGS, por cena, em métricas de imagem e em parâmetros do modelo, separando o código como distribuído, com a ordem das imagens não semeada, do degrau em que só restam os atômicos de `float32`;

b) a atribuição da dispersão por ablação, incluindo o resultado negativo de que 30 execuções por degrau não bastam para separar a contribuição das três primeiras fontes;

c) uma variante determinística da acumulação, que converte cada termo do gradiente para ponto fixo e o soma como inteiro de 32 bits, com a medição do seu efeito, do seu custo e do limite de faixa dinâmica que ela encontra;

d) um teste que separa a repetição das decisões discretas do treino da sua estabilidade, por uma perturbação de um bit com controle placebo.

## 1.4 Organização do trabalho

O capítulo 2 apresenta os fundamentos; o 3, os trabalhos relacionados; o 4, o método; o 5 e o 6, os resultados e sua discussão; e o 7, as conclusões. Os apêndices trazem os desvios do pré-registro e o diagnóstico de normalidade; os resultados por execução, as verificações de *toolchain*, o ambiente de execução e o diagnóstico pareado dos modelos estão no material suplementar do repositório do trabalho.
