# 2 FUNDAMENTAÇÃO TEÓRICA

## 2.1 3D Gaussian Splatting e treino diferenciável

Os campos de radiância neurais (NeRF) tratam a síntese de novas vistas a partir de fotografias com poses conhecidas como um problema de otimização. A cena é representada por uma rede neural que dá a densidade em cada ponto do espaço e a cor emitida em cada direção, e a imagem é obtida amostrando essa função ao longo do raio de cada pixel. Como esse processo é diferenciável, é possível calcular quanto o erro entre a imagem renderizada e a fotografia varia com cada parâmetro e ajustar os parâmetros por descida de gradiente (Mildenhall et al., 2020). O 3DGS mantém essa ideia, mas representa a cena de forma explícita: em vez dos pesos de uma rede, os parâmetros otimizados são os de um conjunto de gaussianas 3D anisotrópicas, isto é, com extensões diferentes em cada direção. A imagem é obtida por rasterização, em vez de amostragem ao longo de raios (Kerbl et al., 2023). O cálculo desses gradientes, chamado backward ou retropropagação, é a etapa em que este trabalho se concentra (seção 2.2).

Cada gaussiana tem posição, covariância (parametrizada por escalas e por uma rotação em quatérnio), opacidade e coeficientes de harmônicos esféricos que descrevem a cor dependente da direção de visão. Para renderizar uma vista, cada gaussiana é projetada no plano da imagem como uma gaussiana 2D, com média $\mu_i$ e covariância $\Sigma'_i$. A cor de um pixel $p$ é a composição, da frente para trás, das $K$ gaussianas que o cobrem, ordenadas por profundidade (Kerbl et al., 2023):

$$
C(p) = \sum_{i=1}^{K} c_i \, \alpha_i \, T_i, \qquad T_i = \prod_{j=1}^{i-1} (1 - \alpha_j)
\tag{1}
$$

em que $c_i$ é a cor da gaussiana na direção de visão e $T_i$ é a transmitância acumulada, isto é, a fração da luz que atravessa as gaussianas à frente de $i$ sem ser bloqueada. A opacidade efetiva no pixel depende da distância $\Delta = p - \mu_i$ e da inversa da covariância projetada, chamada cônica:

$$
\alpha_i = o_i \exp\!\left(-\tfrac{1}{2}\, \Delta^{\top} A_i \, \Delta\right), \qquad A_i = (\Sigma'_i)^{-1}
\tag{2}
$$

em que $o_i$ é a opacidade da gaussiana. A cônica $A_i$ é simétrica e tem três componentes independentes; são os três componentes de cônica que aparecem nos capítulos 4 e 5.

O treino minimiza uma perda fotométrica entre a imagem renderizada e a fotografia, combinando um termo L1 e um termo baseado em SSIM, com o otimizador Adam (Kerbl et al., 2023). Durante a primeira metade do treino, um controle adaptativo de densidade (ADC) duplica ou divide gaussianas cujo gradiente médio da posição projetada ultrapassa um limiar, remove gaussianas de opacidade baixa e, periodicamente, reinicia as opacidades. No VkSplat, na configuração padrão usada aqui, há um evento de densificação a cada 100 passos, do passo 600 ao 14.900 (144 eventos), com limiar de gradiente de 0,0002 e limiar de poda de opacidade de 0,005. Como essas decisões comparam valores com limiares, uma diferença numérica pequena no gradiente acumulado pode inverter uma decisão e mudar o número de gaussianas.

## 2.2 Rasterização por *tiles* e acumulação de gradientes

A rasterização do 3DGS divide a imagem em *tiles* de 16 × 16 pixels, associa cada gaussiana aos *tiles* que ela toca, ordena as gaussianas de cada *tile* por profundidade e compõe cada pixel pela Equação (1) (Kerbl et al., 2023). O backward calcula os gradientes da perda em relação à média projetada, à cônica, à opacidade e à cor de cada gaussiana. A derivação completa do forward e do backward está em Ye e Kanazawa (2023).

Uma gaussiana contribui para muitos pixels, em muitos *tiles*, e o gradiente em relação aos seus parâmetros é a soma das contribuições de todos eles. Em uma GPU, essas contribuições são calculadas por invocações paralelas, e o modo mais simples de somá-las é cada invocação adicionar a sua parcela ao acumulador da gaussiana com uma operação atômica. Quando muitas invocações atualizam o mesmo acumulador ao mesmo tempo, essas operações disputam o mesmo endereço de memória e acabam executadas uma de cada vez, o que se chama contenção. O VkSplat reorganizou o backward para reduzi-la, com implementações por gaussiana e por tensor que eliminam a contenção entre pixels (Chen; Ibrahim; Liu, 2026). Na implementação por gaussiana (`per_splat`), os termos de um *tile* são somados em registrador, em uma ordem fixa, e só a combinação entre *tiles* continua sendo feita por adição atômica em ponto flutuante, com um termo para cada *tile* que a gaussiana cobre. Com isso, a adição atômica passou a ser feita por *tile*, e não mais por pixel, mas continua em ponto flutuante e em ordem não determinada. Este trabalho estuda essa adição entre *tiles*.

Os termos dessa soma têm ordens de grandeza muito diferentes. O gradiente que entra no backward já vem dividido pelo número de pixels e de canais, o que torna os termos pequenos. Em sentido oposto, o gradiente em relação à cônica é proporcional ao quadrado da distância entre o pixel e o centro da gaussiana, e por isso gaussianas que cobrem muitos pixels produzem termos grandes. A medição do capítulo 5 confirma que o gradiente acumulado de cônica cobre uma faixa de valores muito larga.

## 2.3 Ponto flutuante, operações atômicas e não-associatividade

O formato `binary32` da norma IEEE 754, do Institute of Electrical and Electronics Engineers (IEEE), representa números com 24 bits de significando, e cada operação aritmética básica produz o resultado exato arredondado segundo o modo vigente (IEEE, 2019). Por isso, as adições isoladas são determinísticas. A soma de muitos termos não é: como cada adição arredonda o resultado, ele depende da ordem em que os termos são somados (Goldberg, 1991; Higham, 2002).

em uma operação atômica, cada invocação lê o acumulador, soma a sua parcela e grava o resultado sem que outra invocação interfira no meio, e por isso nenhuma parcela se perde. No entanto, a ordem em que as invocações fazem isso não é especificada e pode mudar de uma execução para outra. Com a adição em ponto flutuante, essa ordem muda o resultado. Em Vulkan, a adição atômica em ponto flutuante vem da extensão `VK_EXT_shader_atomic_float` (Khronos Group, 2020), e a adição atômica inteira faz parte do núcleo do SPIR-V, que é a representação intermediária em que o Vulkan recebe os *shaders* (Khronos Group, 2026a).

Há duas formas de tratar essa dependência da ordem. A primeira reduz o erro do somatório, como o somatório compensado de Kahan (1965), mas o resultado continua dependendo da ordem dos termos. A segunda faz o resultado ser o mesmo em qualquer ordem. Nessa linha, Demmel e Nguyen (2013, 2015) propuseram somatórios reprodutíveis por pré-arredondamento, com análise de erro e de custo em ambiente paralelo, e Ahrens, Demmel e Nguyen (2020) consolidaram esse trabalho. Collange et al. (2015) usaram acumuladores longos na redução paralela em processadores de muitos núcleos, incluindo GPUs. A acumulação em ponto fixo da seção seguinte é uma versão simplificada dessa segunda forma.

## 2.4 Acumulação em ponto fixo e aritmética modular

Na representação em ponto fixo, um valor real $t$ é representado por um inteiro $q$ tal que $t \approx q \cdot 2^{-s}$, em que $s$ é o número de bits fracionários. Para acumular os $K$ termos $t_1, \dots, t_K$ do gradiente de uma gaussiana, cada termo é quantizado e somado como inteiro:

$$
q_k = \mathrm{round}\big(\mathrm{clamp}(t_k \cdot 2^{s}, -L, L)\big), \qquad \hat{g} = 2^{-s} \sum_{k=1}^{K} q_k
\tag{3}
$$

em que $L$ limita cada termo à faixa representável. A soma é feita com inteiros de 32 bits em complemento de dois, em que a adição é módulo $2^{32}$. A adição modular é associativa e comutativa, de modo que, para qualquer permutação $\pi$ dos termos,

$$
\left(\sum_{k=1}^{K} q_{\pi(k)}\right) \bmod 2^{32} = \left(\sum_{k=1}^{K} q_k\right) \bmod 2^{32}
\tag{4}
$$

e o acumulado não depende da ordem das invocações, mesmo que somas intermediárias ultrapassem a faixa. Duas condições preservam essa propriedade. A quantização de cada termo tem de ser uma função pura do termo, como o `clamp` e o arredondamento da Equação (3), aplicados antes da adição. E o acumulador não pode ser saturado: uma soma que satura no limite deixa de ser associativa, porque o resultado passa a depender de quando o limite é atingido.

Um acumulador de 8 bits, em vez de 32, permite acompanhar essas condições com contas curtas. Ele representa inteiros de −128 a 127, e, como a adição é módulo 256, um resultado fora dessa faixa é representado somando ou subtraindo 256. Sejam três termos já quantizados, 100, 50 e −60, de soma exata 90. Na ordem 100 + 50 + (−60), a primeira adição dá 150, representado como −106, e a segunda dá −166, representado como 90. Na ordem 50 + (−60) + 100, as somas parciais são −10 e 90, sem estouro. As duas ordens chegam ao valor exato, embora a primeira estoure no meio do caminho. Se o acumulador saturasse em vez de dar a volta, a primeira ordem prenderia 150 em 127 e terminaria em 67, enquanto a segunda continuaria em 90: o resultado passaria a depender da ordem. Com 32 bits, a faixa vai de $-2^{31}$ a $2^{31} - 1$, e os três números da Figura 2(a), 16.777.216, 1 e 1, que em `float32` dão resultados diferentes conforme a ordem, somados como inteiros dão 16.777.218 em qualquer ordem.

O determinismo tem um preço numérico, que é a troca entre resolução e faixa. Com $s$ bits fracionários num inteiro de 32 bits, termos com $|t_k| < 2^{-(s+1)}$ viram zero, e o acumulado só é representado sem estouro se $|\hat{g}| < 2^{31-s}$. Com $s = 2$, por exemplo, a resolução é de 0,25: o termo 0,1 vira zero e o termo 0,3 vira 0,25, de modo que 0,1 + 0,1 + 0,3 dá 0,25 em ponto fixo, contra 0,5 exatos. Aumentar $s$ melhora a resolução e reduz a faixa: com $s = 30$, escala usada para a cônica em D4b (seção 4.5.3), a resolução é de cerca de $10^{-9}$, mas o acumulado precisa ficar abaixo de 2 em módulo. Se o gradiente cobre mais potências de dois do que os 32 bits comportam, nenhuma escala evita ao mesmo tempo zerar termos pequenos e estourar ou saturar termos grandes. Quando há estouro, a soma modular continua independente da ordem, mas o valor desquantizado é numericamente errado: no exemplo de 8 bits, trocar −60 por 30 leva a soma exata a 180, fora da faixa, e as duas ordens concordam no valor −76. Ou seja, a aritmética modular garante o determinismo, mas só a escolha da escala garante que o valor esteja certo.

## 2.5 Determinismo, repetibilidade, reprodutibilidade e estabilidade

Os termos ligados a reprodutibilidade não têm uso uniforme na literatura. O Quadro 1 fixa o sentido em que este trabalho os usa.

Quadro 1 – Termos e o sentido adotado neste trabalho

| Termo | Sentido neste trabalho |
|---|---|
| Execuções nominalmente idênticas | execuções com o mesmo código, a mesma configuração, os mesmos dados, a mesma semente declarada e a mesma máquina, isto é, idênticas em tudo o que o usuário controla; em D0, o código como distribuído não semeia a ordem das imagens, e por isso essas execuções não treinam com a mesma sequência; o ambiente de software só passa a fazer parte da definição a partir do congelamento de 2026-09-21 |
| Estocasticidade algorítmica | variação que o algoritmo introduz de propósito, controlada por sementes: ordem das imagens, inicialização aleatória, amostragem |
| Não-determinismo de execução | variação entre execuções nominalmente idênticas que não vem de sementes, e sim da ordem de execução na GPU, da escolha de *kernel* por latência ou de reordenações que dependem de somas em ponto flutuante |
| Repetibilidade | propriedade operacional de um degrau cujas execuções produzem o mesmo modelo, verificada pela identidade do hash do `splat.ply` |
| Trajetória discreta repetível | noção mais fraca que a repetibilidade, usada porque nenhum degrau foi repetível: as execuções tomam as mesmas decisões de densificação e terminam com o mesmo número de gaussianas, embora os valores dos parâmetros difiram |
| Reprodutibilidade das métricas | grau em que as métricas de qualidade coincidem entre execuções nominalmente idênticas, medido pela dispersão |
| Estabilidade | baixa sensibilidade do resultado final a perturbações mínimas das condições iniciais, como a mudança de um bit (Summers; Dinneen, 2021) |
| Interpretabilidade | noção mais fraca que a reprodutibilidade, proposta por Hoefler e Belli (2015) para medições de desempenho: o experimento fornece informação suficiente para que se entenda o que foi feito, se tirem conclusões próprias e se avalie a certeza |

Fonte: elaborado pelo autor (2026), com base em Hoefler e Belli (2015) e Summers e Dinneen (2021).

Há dois tipos de variação entre execuções. O primeiro é colocado de propósito pelo algoritmo, como a ordem aleatória em que as imagens entram no treino, e pode ser controlado com uma semente. É o que o Quadro 1 chama de estocasticidade algorítmica. O segundo não depende de semente: vem da forma como a GPU executa o código, por exemplo da ordem em que as somas acontecem. Esse é o não-determinismo de execução. A escada de ablação trata os dois em sequência. D1 fixa a semente da ordem das imagens, que o código original não fixa, e D2, D3 e D4 removem fontes do segundo tipo.

Outro teste deste trabalho trata de uma diferença parecida, entre repetibilidade e estabilidade (seção 4.10.5). Um treino repetível dá sempre o mesmo modelo, e um treino estável dá modelos parecidos mesmo quando a condição inicial muda muito pouco. Uma coisa não garante a outra: um treino pode dar sempre o mesmo resultado e, ainda assim, mudar muito se um único bit da condição inicial for alterado. Summers e Dinneen (2021) observaram isso em redes neurais: todas as fontes de não-determinismo que estudaram tiveram efeito parecido sobre a diversidade dos modelos, e os autores atribuíram esse efeito à instabilidade do treino como um todo. Como nenhum degrau deste trabalho chegou a ser repetível, o teste foi feito em D4b, em que as execuções pelo menos tomam as mesmas decisões de densificação (seção 6.3).

Hoefler e Belli (2015, p. 10) afirmam que "*exact reproduction of experiments on large parallel computers is close to impossible*" e por isso propõem a interpretabilidade como meta. Essa noção também se aplica ao treino de 3DGS. Se a própria aritmética impede a reprodução bit a bit, pode-se ao menos exigir que um resultado publicado seja interpretável, ou seja, que informe a dispersão e o que foi fixado.

## 2.6 PSNR e estatísticas de dispersão

A métrica principal deste trabalho é a razão sinal-ruído de pico (PSNR). Ela parte do erro quadrático médio (MSE, do inglês *mean squared error*) entre a imagem gerada $\hat{I}$ e a fotografia de referência $I$, isto é, a média, sobre os $P$ pixels e os três canais de cor, do quadrado da diferença de intensidade. O PSNR expressa esse erro em escala logarítmica, em relação ao maior valor que um pixel pode assumir (Wang et al., 2004):

$$
\mathrm{MSE} = \frac{1}{3P} \sum_{p=1}^{P} \sum_{c=1}^{3} \big(\hat{I}_{p,c} - I_{p,c}\big)^2, \qquad \mathrm{PSNR} = 10 \log_{10} \frac{\mathrm{MAX}^2}{\mathrm{MSE}}
\tag{5}
$$

em que MAX vale 255 para imagens de 8 bits e 1 para imagens normalizadas no intervalo [0, 1]. A unidade é o decibel (dB), e quanto maior o PSNR, menor o erro. Como a escala é logarítmica, a mesma diferença em decibéis corresponde sempre à mesma razão entre erros: 10 dB a mais significam um MSE dez vezes menor, e cerca de 3 dB a mais, um MSE pela metade.

Um exemplo dá a ordem de grandeza. Se a imagem gerada errasse cada pixel em exatamente 10 níveis, numa escala de 0 a 255, o MSE seria 100 e o PSNR, $10 \log_{10}(255^2/100) \approx 28{,}1$ dB, perto dos cerca de 27,4 dB obtidos neste trabalho (Tabela 4). Na outra ponta, uma diferença de 0,10 dB, o limiar de relevância usado adiante, corresponde, numa imagem, a uma razão de $10^{0{,}01} \approx 1{,}023$ entre os MSE: cerca de 2,3% de diferença no erro quadrático médio, ou 1,2% na raiz dele.

O PSNR de uma execução, neste trabalho, é a média aritmética do PSNR das 24 imagens de validação (seção 4.3). Essa média de logaritmos não coincide com o PSNR calculado sobre o MSE médio, que pesa mais as imagens com erro maior: nas 30 execuções de D0, o segundo fica entre 0,81 e 0,94 dB abaixo do primeiro. O PSNR mede a diferença numérica entre pixels e nem sempre acompanha a qualidade percebida (Wang et al., 2004); o SSIM (Wang et al., 2004) e o LPIPS (Zhang et al., 2018), que procuram se aproximar dela, também são reportados (seção 4.7).

A dispersão de uma amostra $x_1, \dots, x_N$ é descrita neste trabalho por estatísticas de ordem, que não supõem distribuição. O intervalo interquartil é $\mathrm{IQR} = Q_3 - Q_1$, a diferença entre o terceiro e o primeiro quartil; o desvio absoluto mediano é $\mathrm{MAD} = \mathrm{mediana}_i\, |x_i - \mathrm{mediana}(x)|$; a amplitude é $\max(x) - \min(x)$. A amplitude cresce com N e não serve como estatística de teste com limiar fixo, mas é a medida mais direta do que um leitor encontraria ao repetir um treino algumas vezes.

Para a mediana, Hoefler e Belli (2015) indicam um intervalo de confiança (IC) não paramétrico, atribuído a Le Boudec (2011 apud Hoefler; Belli, 2015), formado pelas estatísticas de ordem $x_{(l)}$ e $x_{(u)}$ da amostra ordenada:

$$
l = \left\lfloor \frac{N - z_{\alpha/2}\sqrt{N}}{2} \right\rfloor, \qquad u = \left\lceil \frac{N + z_{\alpha/2}\sqrt{N}}{2} \right\rceil + 1
\tag{6}
$$

com $z_{\alpha/2} = 1{,}96$ para 95% de confiança. Com N = 30, o intervalo vai da 9ª à 22ª observação ordenada; com N = 10, os ranks cobrem a amostra inteira. Os autores observam que são necessárias mais de cinco medições para avaliar intervalos de forma não paramétrica (Hoefler; Belli, 2015).

A relevância da dispersão é medida pela fração de pares de execuções cuja diferença ultrapassa um limiar $\delta$:

$$
F_{\delta} = \binom{N}{2}^{-1} \sum_{i<j} \mathbf{1}\big[\,|x_i - x_j| \geq \delta\,\big]
\tag{7}
$$

$F_{\delta}$ é uma estatística U: se as execuções vêm da mesma distribuição, seu valor esperado é a probabilidade de que duas execuções independentes difiram em pelo menos $\delta$, e não depende de N. Com $\delta$ igual a uma diferença que a literatura apresenta como resultado, $F_{\delta}$ estima com que frequência rodar duas vezes o mesmo código, uma execução de cada vez, daria por acaso uma diferença daquele tamanho.

Para comparar a dispersão de duas séries $X$ e $Y$, o trabalho usa duas ferramentas. A primeira é o teste de Fligner-Killeen, um teste de homogeneidade de escala baseado em ranks, sem suposição de normalidade (Fligner; Killeen, 1976), na implementação da biblioteca SciPy (Virtanen et al., 2020). A segunda é uma estimativa de efeito: a razão de IQRs,

$$
\rho = \frac{\mathrm{IQR}(Y)}{\mathrm{IQR}(X)}
\tag{8}
$$

com intervalo de confiança bootstrap percentílico. O bootstrap reamostra cada série com reposição, recalcula $\rho$ em cada reamostragem e toma os percentis 2,5 e 97,5 da distribuição obtida como limites do intervalo (Efron; Tibshirani, 1993). Uma razão menor que 1 indica que $Y$ tem menos dispersão que $X$. Razões de dispersão estimadas com amostras pequenas têm intervalos largos, e esse é o principal limite de poder da escada (seção 5.4).

Hoefler e Belli (2015) recomendam não supor normalidade sem diagnóstico (Regra 6) e reportar intervalos de confiança para dados não determinísticos (Regra 5). O diagnóstico de normalidade, neste trabalho, é o teste de Shapiro e Wilk (1965), acompanhado de gráficos Q-Q, usado apenas para documentar a checagem, já que o plano é não paramétrico de antemão.
