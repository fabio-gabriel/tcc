# 7 CONCLUSÃO

Este trabalho mediu a dispersão das métricas de qualidade entre execuções nominalmente idênticas do treino de 3DGS e a atribuiu a mecanismos do código, numa escada de ablação pré-registrada sobre o VkSplat, com a cena `garden` do Mip-NeRF 360 e uma GPU AMD RX 9070 XT.

A resposta à primeira parte da pergunta de pesquisa é que, nesta configuração, as métricas não são reprodutíveis bit a bit e a dispersão não é desprezível. No código como distribuído, trinta treinos com o mesmo código, a mesma configuração e a mesma semente produziram trinta modelos diferentes, com PSNR mediano de 27,3599 dB, IQR de 0,0530 dB e amplitude de 0,1905 dB, e com 9,0% dos pares de execuções diferindo em pelo menos 0,10 dB. A dispersão aparece também nos parâmetros: os números finais de gaussianas e as sequências de densificação diferem desde o primeiro evento. Em todas as 153 execuções medidas, de todos os degraus, nenhum par de modelos foi idêntico.

A resposta à segunda parte é que uma comparação de execução única, numa cena, entre variantes que diferem em poucas centésimas ou em um décimo de decibel não separa o efeito da variante do ruído de execução nesta configuração. A conclusão é por cena: valores publicados como médias sobre várias cenas são afetados em grau menor, que este trabalho não mediu. Ela tem margem incerta, porque o intervalo da fração de pares inclui o limiar de 5%, e foi avaliada em N = 30, antes do ponto de parada pré-registrado.

Quanto às fontes, a acumulação atômica em `float32` do backward é a fonte imediata dominante quando as outras fontes já foram removidas: com parâmetros congelados, o backward deu um gradiente diferente em cada uma de 140 repetições, enquanto forward e perda não variaram. A contribuição isolada da ordem das imagens, da escolha de *kernel* e da reordenação Morton não foi estabelecida, por falta de poder: a própria medida de dispersão varia 3,6 vezes entre blocos do mesmo degrau, e separar os degraus intermediários exigiria cerca de 95 execuções por degrau.

A acumulação inteira em ponto fixo reduziu o IQR de PSNR para cerca de um oitavo do valor sem ela, nas duas variantes testadas, mas não eliminou a dispersão: dez execuções, dez modelos diferentes, por uma fonte residual rara e tardia que não foi identificada. A variante não teve custo de tempo nesta implementação, mas o custo em qualidade depende da escala: dimensionada por uma amostragem esparsa, ela zerou a maior parte do gradiente de cônica e perdeu 0,39 dB; redimensionada pela medição densa, recuperou a qualidade, ainda zerando cerca de 23% desse gradiente. Um inteiro de 32 bits não cobre a faixa dinâmica do gradiente de cônica, e a acumulação determinística não é uma substituição neutra do `float32`.

O resultado de maior alcance metodológico é o de H3b. Com a acumulação inteira e a escala de D4b, as execuções seguem a mesma sequência de densificação e terminam com o mesmo número de gaussianas, embora não sejam bit a bit idênticas; trocar um bit menos significativo de uma coordenada de uma gaussiana inicial basta para que a dispersão volte a um nível indistinguível do código original. Repetibilidade não implica estabilidade. Uma implementação determinística responde sempre com o mesmo número, e esse número é uma amostra de uma distribuição cuja largura é dada pela instabilidade do treino, e não pelos atômicos. Para comparar métodos, eliminar o não-determinismo não dispensa amostrar a distribuição; o que torna um resultado interpretável é reportar quantas execuções foram feitas, o que foi fixado e qual foi a dispersão.

As contribuições do trabalho são a medição com distribuição e intervalo da dispersão a semente fixa, por cena, em métricas e em parâmetros; a atribuição por ablação, com seus resultados positivos e negativos; a variante determinística da acumulação, com efeito e custo medidos e o limite do ponto fixo de 32 bits identificado; e a separação experimental entre repetibilidade e estabilidade. O trabalho não descobre o fenômeno, já reconhecido por autores e mantenedores, e não alega ineditismo.

## 7.1 Trabalhos futuros

Os resultados deixam questões abertas, em ordem aproximada de custo:

a) identificar a fonte residual de D4 e D4b, começando por testar o efeito da correção das *push constants* do backward do SSIM, publicada depois das séries D0 a D4b, e por repetir a captura de eventos sem a sincronização pesada da instrumentação atual;

b) tornar determinística apenas a fase de estatísticas da reordenação Morton, em vez de desligá-la, e medir se isso preserva o tempo de treino de D2;

c) testar acumuladores mais largos que 32 bits, ou de várias palavras, que cubram a faixa dinâmica do gradiente de cônica sem zerar termos;

d) repetir H3b com outros tipos de perturbação (outros parâmetros, outros bits, ruído na ordem das imagens) e com mais execuções;

e) ampliar as séries D0 a D3 até o N necessário para a atribuição passo a passo, de preferência com o ambiente congelado desde o início;

f) medir outras cenas e outras implementações, inclusive em CUDA, e estimar quanto a média sobre cenas comprime a dispersão por cena;

g) executar a comparação com os valores publicados do VkSplat, com as imagens PNG e a convenção de LPIPS dos autores, e a configuração com densificação MCMC prevista no pré-registro.
