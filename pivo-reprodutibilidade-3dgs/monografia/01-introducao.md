# 1 INTRODUÇÃO

O *3D Gaussian Splatting* (3DGS) representa uma cena por milhões de gaussianas 3D otimizadas a partir de fotografias e a renderiza em tempo real por rasterização (Kerbl et al., 2023). Desde a sua publicação, o método se tornou base de uma linha extensa de trabalhos, muitos deles avaliados no conjunto Mip-NeRF 360 (Barron et al., 2022) por métricas de qualidade de imagem como a razão sinal-ruído de pico (PSNR). Parte desses trabalhos apresenta como resultado diferenças pequenas. A biblioteca gsplat, por exemplo, declara paridade com a implementação original com 0,05 dB de diferença de PSNR e apresenta recursos com ganhos de 0,03 a 0,18 dB (Ye et al., 2024); o Mip-Splatting reporta 0,09 dB acima do 3DGS retreinado pelos próprios autores na configuração de treino e teste na mesma escala (Yu et al., 2024).

Diferenças dessa ordem só são informativas se o mesmo treino, repetido, produzir resultados muito mais próximos entre si do que elas. Isso não é garantido. O backward do 3DGS acumula os gradientes de cada gaussiana com adições atômicas em ponto flutuante executadas por milhares de invocações paralelas da unidade de processamento gráfico (GPU). A adição em ponto flutuante não é associativa (Goldberg, 1991; Higham, 2002), e a ordem em que as invocações executam não é determinada. Duas execuções idênticas, com a mesma cena, a mesma semente, o mesmo código e a mesma máquina, podem portanto somar os mesmos termos em ordens diferentes, obter gradientes diferentes no último bit e seguir trajetórias de otimização diferentes.

O fenômeno é conhecido. Em 2023, num comentário no repositório oficial do 3DGS atribuído ao primeiro autor do método, reconheceu-se que a implementação sempre terá alguma aleatoriedade causada pelo escalonamento da GPU (Kerbl, 2023); em 2024, um colaborador do nerfstudio atribuiu-a à acumulação atômica de gradientes em ponto flutuante (Maturk, 2024). Trabalhos recentes também reportam dispersão entre execuções: o artigo do VkSplat apresenta intervalos de confiança sobre cinco treinos (Chen; Ibrahim; Liu, 2026), o NerfBaselines reporta desvio-padrão sobre quatro treinos independentes (Kulhanek; Sattler, 2025) e o FreeTimeGS++ dedica uma seção à variação entre execuções em 3DGS dinâmico (Lee et al., 2026). Nenhuma delas declara medir com a semente fixa, e nenhuma atribui a dispersão a mecanismos específicos do código ou mede o custo de eliminá-los.

## 1.1 Problema e pergunta de pesquisa

O problema que este trabalho aborda é a falta de uma medida, com distribuição e intervalo, de quanto as métricas de qualidade do treino de 3DGS variam entre execuções nominalmente idênticas, e de quais mecanismos produzem essa variação. A pergunta de pesquisa é:

> Quão reprodutíveis são as métricas de qualidade no treino de 3D Gaussian Splatting, e o que a dispersão entre execuções nominalmente idênticas implica para a comparabilidade de resultados publicados?

A pergunta se desdobra em quatro: qual é a dispersão do PSNR, do índice de similaridade estrutural (SSIM), da métrica perceptual LPIPS (*learned perceptual image patch similarity*) e do número de gaussianas entre execuções idênticas; se essa dispersão é da ordem das diferenças que a área apresenta como resultado; quais fontes de não-determinismo a produzem e qual delas domina; e se eliminar a fonte dominante torna o treino repetível e estável, e a que custo.

## 1.2 Objetivos

O objetivo geral é quantificar a dispersão das métricas de qualidade entre execuções nominalmente idênticas do treino de 3DGS, atribuí-la a mecanismos de não-determinismo do código e avaliar o que ela implica para a comparação de resultados publicados.

Os objetivos específicos são:

a) medir a dispersão de PSNR, SSIM, LPIPS e do número de gaussianas entre execuções nominalmente idênticas do VkSplat, uma implementação do treino de 3DGS em Vulkan, numa GPU AMD de arquitetura RDNA 4;

b) verificar se essa dispersão é da ordem das diferenças de PSNR que trabalhos da área apresentam como resultado;

c) atribuir a dispersão às fontes de não-determinismo do código por uma escada de ablação pré-registrada;

d) implementar uma acumulação determinística em ponto fixo no backward da rasterização e medir seu efeito sobre a dispersão e seu custo em tempo e em qualidade;

e) testar se um treino tornado repetível é também estável sob uma perturbação mínima da condição inicial.

O plano inicial incluía comparar os valores obtidos com os publicados pelos autores do VkSplat. Esse objetivo foi retirado, sem nenhuma execução feita para ele, porque a comparação não é válida sem as mesmas imagens e a mesma convenção de LPIPS (seção 4.9).

## 1.3 Abordagem e contribuições

O trabalho usa um fork do VkSplat no qual quatro fontes de não-determinismo, identificadas por auditoria de código, são removidas uma a uma, em degraus cumulativos: a ordem não semeada das imagens, a escolha de *kernel* de backward por latência medida, a reordenação periódica das gaussianas por chave de Morton e a acumulação em `float32` do backward. Cada degrau é medido por uma série de 10 a 30 treinos da cena `garden`, com 30.000 passos cada. Hipóteses, estatísticas e critérios foram pré-registrados em commit, em estágios, antes das séries que governam; os desvios e a ordem real dos eventos são declarados onde enfraquecem uma afirmação.

As contribuições do trabalho são:

a) a medição, com distribuição e intervalo, da dispersão entre execuções do treino de 3DGS com a semente fixa, por cena, em métricas de imagem e em parâmetros do modelo;

b) a atribuição da dispersão por ablação, que localiza na acumulação atômica em `float32` do backward a fonte imediata dominante no degrau em que as outras fontes já foram removidas, e que mostra, como resultado negativo, que a atribuição passo a passo das demais fontes não se estabelece com 30 execuções por degrau;

c) uma variante determinística da acumulação, com inteiros de 32 bits em ponto fixo, e a medição de seu efeito e de seu custo, incluindo a constatação de que 32 bits não cobrem a faixa dinâmica do gradiente de cônica;

d) a separação experimental entre repetibilidade e estabilidade: um treino cujas execuções seguem a mesma sequência de densificação, embora não sejam bit a bit idênticas, volta à dispersão do código original quando um único bit da condição inicial é alterado, de modo que um treino repetível entrega uma amostra da distribuição e a esconde.

O trabalho não alega a descoberta do fenômeno nem o ineditismo do tema, e a acumulação em ponto fixo é uma simplificação de técnicas de somatório reprodutível já publicadas (capítulo 3).

## 1.4 Organização do trabalho

O capítulo 2 apresenta os fundamentos: o 3DGS e seu treino, a acumulação de gradientes, a aritmética de ponto flutuante e a de ponto fixo, o vocabulário de reprodutibilidade e as estatísticas de dispersão. O capítulo 3 discute os trabalhos relacionados e posiciona a contribuição. O capítulo 4 descreve o pré-registro, o ambiente, a escada de ablação, o plano estatístico, os testes complementares e os desvios. O capítulo 5 apresenta os resultados, e o capítulo 6 os discute, com as ameaças à validade e as limitações. O capítulo 7 responde à pergunta de pesquisa e indica trabalhos futuros. Os apêndices trazem os desvios do pré-registro, os resultados por execução, o diagnóstico de normalidade, as verificações de *toolchain*, o ambiente de execução e o diagnóstico pareado dos modelos.
