# 7 CONCLUSÃO

Este trabalho mediu a dispersão das métricas de qualidade entre execuções nominalmente idênticas do treino de 3DGS e a atribuiu a mecanismos do código, numa escada de ablação pré-registrada sobre o VkSplat, com a cena `garden` do Mip-NeRF 360 e uma GPU AMD RX 9070 XT.

A resposta à primeira parte da pergunta é que, nesta configuração, as métricas não são reprodutíveis bit a bit e a dispersão não é desprezível: nenhum par das 153 execuções medidas deu modelos idênticos, e no código como distribuído, em que a ordem das imagens não é semeada, 9,0% dos pares diferem em pelo menos 0,10 dB de PSNR. Quando só restam os atômicos de `float32` (D3), nenhum dos 435 pares chega a essa diferença.

A resposta à segunda parte depende do que a implementação fixa. No código como distribuído, uma comparação de execução única, numa cena, entre variantes que diferem em um décimo de decibel não separa o efeito da variante do ruído; quando só restam os atômicos, isso vale para poucas centésimas, e não para um décimo. O 3DGS original, que semeia a ordem das imagens, se aproxima do segundo caso quanto à ordem, mas a sua dispersão não foi medida. A conclusão é por cena; médias sobre várias cenas são menos afetadas, em grau não medido. A conclusão sobre D0 tem margem incerta e foi avaliada antes do ponto de parada pré-registrado.

Quanto às fontes, quando as demais já foram removidas, a acumulação atômica em `float32` do backward é a dominante: com parâmetros congelados, ela deu um gradiente diferente em cada uma de 140 repetições, enquanto forward e perda não variaram. A contribuição isolada da ordem das imagens, do *kernel* e da reordenação não foi estabelecida, por falta de poder: exigiria cerca de 95 execuções por degrau.

A acumulação inteira em ponto fixo reduziu o IQR de PSNR a cerca de um oitavo, sem custo de tempo nesta implementação, mas não eliminou a dispersão, que vem de uma fonte residual rara e não identificada. Um inteiro de 32 bits não cobre a faixa dinâmica do gradiente de cônica: com a escala da amostragem esparsa, a variante perdeu 0,39 dB; com a da medição densa, recuperou a qualidade, mas ainda zera cerca de 23% desse gradiente. Ela não é, portanto, uma substituição neutra do `float32`.

O resultado de maior alcance metodológico é o de H3b: em D4b, as execuções seguem a mesma sequência de densificação, embora não sejam bit a bit idênticas, e trocar um bit menos significativo de uma coordenada de uma gaussiana inicial eleva a dispersão a um nível sem diferença detectada em relação ao do código original, com intervalo largo. Uma trajetória repetível não implica estabilidade. Por inferência, uma implementação determinística responderia sempre com o mesmo número, uma amostra de uma distribuição que ela não mostra. Para comparar métodos, eliminar o não-determinismo não dispensa amostrar a distribuição e reportar quantas execuções foram feitas, o que foi fixado e qual foi a dispersão.

O trabalho não descobre o fenômeno, já reconhecido por autores e mantenedores, e não alega ineditismo: sua contribuição está em medi-lo com distribuição e intervalo, em atribuí-lo a mecanismos por ablação e em separar a repetição das decisões discretas do treino da sua estabilidade.

## 7.1 Trabalhos futuros

Os resultados deixam questões abertas, em ordem aproximada de custo:

a) identificar a fonte residual de D4 e D4b, começando por testar a correção das *push constants* do backward do SSIM, publicada depois das séries, e por repetir a captura de eventos sem a sincronização pesada da instrumentação atual;

b) tornar determinística apenas a fase de estatísticas da reordenação Morton, em vez de desligá-la, e medir se isso preserva o tempo de treino de D2;

c) testar acumuladores mais largos que 32 bits, ou de várias palavras, que cubram a faixa dinâmica do gradiente de cônica sem zerar termos;

d) repetir H3b com outros tipos de perturbação (outros parâmetros, outros bits, ruído na ordem das imagens) e com mais execuções;

e) ampliar as séries D0 a D3 até o N necessário para a atribuição passo a passo, de preferência com o ambiente congelado desde o início;

f) medir outras cenas e outras implementações, inclusive em CUDA, e estimar quanto a média sobre cenas comprime a dispersão por cena;

g) executar a comparação com os valores publicados do VkSplat, com as imagens PNG e a convenção de LPIPS dos autores, e a configuração com densificação MCMC prevista no pré-registro.
