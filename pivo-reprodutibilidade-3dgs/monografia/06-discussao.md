# 6 DISCUSSÃO

Este capítulo interpreta os resultados à luz da pergunta de pesquisa. Ele separa o que os dados sustentam do que é inferência, e termina com as ameaças à validade e as limitações.

## 6.1 Quão reprodutíveis são as métricas nesta configuração

No código como distribuído (D0), trinta treinos com o mesmo código, a mesma configuração e a mesma semente, em dois estratos de ambiente de software (seção 4.4), produziram trinta modelos diferentes da cena `garden`, com número final de gaussianas entre 5.680.208 e 5.826.077 e PSNR entre 27,2530 e 27,4435 dB. A mediana é 27,3599 dB, o IQR é 0,0530 dB e a amplitude, 0,1905 dB. Nenhuma das métricas é reprodutível bit a bit, e a dispersão de PSNR não é desprezível diante das diferenças que a área apresenta como resultado: 9,0% dos pares de execuções diferem em pelo menos 0,10 dB.

Esses números descrevem uma cena, um conjunto de hiperparâmetros, uma implementação e uma máquina, e não se generalizam sem novas medições. Eles são, porém, compatíveis com o que trabalhos anteriores publicaram em outra escala de agregação. O NerfBaselines reporta, para o 3DGS no Mip-NeRF 360, desvio-padrão de 0,02 a 0,03 dB sobre quatro treinos independentes, calculado sobre a média das cenas do conjunto (Kulhanek; Sattler, 2025). Se a variação das cenas fosse independente, o desvio por cena seria maior que o da média por um fator próximo da raiz do número de cenas, o que levaria a valores da ordem de 0,06 dB, comparáveis ao IQR de D0. Essa conta é uma inferência deste trabalho, não um número daquele artigo, e as medições não são diretamente comparáveis: as implementações são outras, o protocolo de semente da segunda versão do NerfBaselines não é declarado, e desvio-padrão e IQR são estatísticas diferentes. O que se pode afirmar é que as duas medições não se contradizem, e que a agregação por conjunto de cenas comprime a dispersão que uma comparação por cena enfrenta.

## 6.2 O que a dispersão implica para a comparabilidade de resultados publicados

O limiar de 0,10 dB foi tirado das diferenças que trabalhos de sistemas sobre 3DGS no Mip-NeRF 360 apresentam como paridade ou ganho: 0,05 dB de paridade e ganhos de 0,03 a 0,18 dB na gsplat (Ye et al., 2024), 0,09 dB no Mip-Splatting contra o 3DGS retreinado (Yu et al., 2024). Nesta configuração, uma comparação de execução única, numa cena, entre duas variantes que diferem nessa ordem de grandeza não separa o efeito da variante do ruído de execução: quase uma em cada dez comparações entre execuções do mesmo código, com a mesma semente, já dá uma diferença acima de 0,10 dB.

A conclusão tem alcance limitado, e convém dizê-lo. Os valores publicados citados são médias sobre sete ou nove cenas, e a média reduz a dispersão quando a variação das cenas não é perfeitamente correlacionada. A afirmação deste trabalho é sobre a escala por cena. Ela atinge diretamente tabelas por cena e comparações feitas a partir de uma única execução, e atinge as médias de conjunto em menor grau, que este trabalho não mediu.

O NerfBaselines mostrou que pequenas diferenças de protocolo de avaliação podem inflar artificialmente o desempenho de métodos (Kulhanek; Sattler, 2025). A segunda versão do mesmo trabalho também reporta dispersão entre treinos. O presente trabalho mede o fenômeno com o protocolo fixo e a semente fixa, numa implementação aberta em que as fontes podem ser ligadas e desligadas uma a uma. A contribuição está menos em mostrar que a dispersão existe, o que já foi reconhecido (seção 3.1), e mais em medi-la com distribuição e intervalo e em atribuí-la a mecanismos.

Para quem reporta resultados de treino de 3DGS, as consequências práticas são as que Hoefler e Belli (2015) recomendam para medições não determinísticas, aplicadas aqui à qualidade, e não ao desempenho: declarar que a medição não é determinística, reportar N, a distribuição e um intervalo, e evitar a média nua. A essas, este trabalho acrescenta uma condição específica: declarar o que foi fixado (semente da GPU, ordem das imagens, escolha de *kernel*, reordenação) e o que não foi. Sem isso, um leitor não sabe se a dispersão reportada mistura variação algorítmica com não-determinismo de execução.

## 6.3 Repetibilidade não implica estabilidade

O resultado de H3b muda a leitura de D4 e D4b. D4b é repetível na prática: as dez execuções seguem a mesma sequência de densificação, terminam com o mesmo número de gaussianas e têm IQR de PSNR de 0,0040 dB. Mas basta mudar um bit menos significativo de uma coordenada de uma gaussiana inicial para que a dispersão suba 7,4 vezes e volte a um nível que não se distingue nem do de D0 nem do de D3. O controle placebo afasta a explicação de que a regravação do *buffer* bastaria para isso.

A consequência é que o treino é instável no sentido de Summers e Dinneen (2021), que relatam, para redes neurais, que "*even one-bit changes in initial parameters result in models converging to vastly different values*" (Summers; Dinneen, 2021, p. 9913). A dispersão medida em D0 e D3 não depende só de os atômicos de `float32` produzirem somas diferentes; depende também de o treino amplificar qualquer diferença mínima até o modelo inteiro. Os atômicos introduzem a diferença inicial; a sensibilidade que a amplifica é uma propriedade do treino.

Daí a consequência metodológica que este trabalho considera central: um treino repetível entrega uma amostra da distribuição e a esconde. Uma implementação determinística responde sempre com o mesmo número, e esse número é uma realização de uma distribuição cuja largura, nesta configuração, é da ordem de 0,03 dB de IQR e 0,07 dB de amplitude. A mediana de D4b é, na prática, uma única amostra dessa distribuição. Isso ajuda a ler o próprio critério QD4b: os 0,034 dB que separam D4b de D3 estão dentro da dispersão revelada por H3b, enquanto o ganho de 0,357 dB de D4 para D4b é cerca de doze vezes o IQR de H3b (0,0296 dB) e cinco vezes a sua amplitude (0,0665 dB). Determinismo serve à depuração e à auditoria, porque torna uma execução reproduzível; para comparar métodos, ainda é preciso amostrar a distribuição, variando sementes ou perturbações. Essa recomendação é inferência a partir de H3b e não foi testada com outras perturbações.

O alcance de H3b é limitado. Há um único tipo de perturbação (o bit menos significativo da coordenada x da posição), uma cena e N = 10. O critério primário sustenta H3b por omissão, e seu intervalo não exclui que a dispersão sob perturbação seja metade da de D0. O que torna o resultado mais forte que uma ausência de evidência é o critério secundário, que mostra aumento sobre D4b com limite inferior de 1,6.

## 6.4 Atribuição: o que a escada mostra e o que não mostra

A evidência de que a acumulação atômica em `float32` do backward é a fonte imediata e dominante do não-determinismo em D3 vem de três observações independentes. No teste de estágios, com entradas idênticas, o backward de D3 produziu um gradiente diferente em cada uma de 140 repetições, enquanto forward e perda foram idênticos. Na medição de gradientes, as repetições de D3 já diferem no primeiro backward. E em D4, com a acumulação inteira, o estado inteiro do treino ficou idêntico por mais de 14 mil passos nos dois pares rastreados, e o backward não variou em 140 repetições.

Essa conclusão vale para D3, isto é, com a semente das imagens fixa, o *kernel* fixo e a reordenação desligada. A atribuição passo a passo entre D0 e D3 não foi estabelecida. A comparação dos degraus intermediários exigiria cerca de 95 execuções por degrau, pela projeção feita em 2026-09-22, e a própria medida de dispersão variou 3,6 vezes entre blocos do mesmo degrau. Os dados são compatíveis tanto com efeitos pequenos das três primeiras intervenções quanto com efeito nulo, e o trabalho não afirma nenhum dos dois. A hipótese H3.3, sobre a reordenação Morton, permanece com mecanismo plausível, lido no código, e efeito não detectado com N = 30.

D4 e D4b reduzem o IQR de PSNR para cerca de um oitavo do de D3, mas não eliminam a dispersão. A fonte residual não foi identificada. Sabe-se que é rara e tardia: as trajetórias de D4 coincidem por mais de 13 mil passos, e o teste de estágios registrou um único evento em cerca de 1,7·10⁴ repetições, sem separar cálculo de leitura. Como em D4 as somas atômicas restantes são inteiras, a fonte residual provavelmente não é a não-associatividade; candidatas são uma condição de corrida, a leitura de memória não inicializada ou um evento de hardware ou de leitura. Nenhuma foi demonstrada.

Uma candidata surgiu depois das séries D0 a D4b e do teste de estágios. Em 2026-10-16, um contribuidor externo abriu no repositório do VkSplat uma correção para o backward do SSIM, que recebe 12 bytes de *push constants* enquanto o *shader* lê 16, de modo que o peso do termo SSIM é lido de bytes não escritos por aquela chamada, o que é comportamento indefinido (Van Holland, 2026). O autor da correção relata efeito visível no treino com outro driver e outra placa AMD (Radeon AI PRO R9700). A conferência no fork mostra que o mesmo código está presente em todas as tags, de D0 a D4b. Não se sabe se, no RADV, os bytes não escritos têm valor constante ou variável entre chamadas. Se forem constantes, o defeito afeta todos os degraus igualmente e não interfere nas comparações entre eles; se variarem, seria uma fonte adicional. No teste de estágios, o gradiente da perda, que inclui o termo SSIM, deu um único hash em todas as repetições de D3 e D4, o que é mais compatível com valor constante naquela condição. A hipótese não foi testada e não é tratada como explicação da fonte residual.

## 6.5 Custo do determinismo e limites do ponto fixo de 32 bits

O custo em tempo das intervenções desta escada contrariou a expectativa comum. A documentação do PyTorch adverte que operações determinísticas costumam ser mais lentas que as não determinísticas (PyTorch Contributors, 2026), e Zhuang et al. (2021) relatam custos de eliminar o não-determinismo de até 746% em uma das arquiteturas de GPU estudadas. Aqui, a única intervenção cara foi a forma ingênua de remover a reordenação Morton: desligá-la custa 14,0% do tempo de treino, por perda de coalescência. A acumulação em ponto fixo deixou o treino cerca de 7% mais rápido que D3, e a causa dessa diferença não foi investigada. A comparação mede um estágio de uma implementação e não se generaliza; tornar determinística apenas a fase de estatísticas da reordenação, em vez de desligá-la, provavelmente custaria pouco, mas isso é inferência e não foi medido.

O custo em qualidade depende da escala, e é aí que o ponto fixo de 32 bits mostra seu limite. O gradiente acumulado de cônica cobre mais de 40 bits de faixa dinâmica, com picos raros várias ordens de grandeza acima da mediana. Com as escalas de D4, dimensionadas por uma amostragem que não viu esses picos, a maior parte do gradiente de cônica vira zero, pela medição em trajetórias de D3, uma parte dos acumuladores estourou e a qualidade caiu 0,39 dB. Com a escala de D4b e o limite por termo, o estouro do acumulador de cônica ficou impossível e a qualidade voltou ao nível de D3, mas cerca de 23% do gradiente de cônica ainda vira zero no regime. A acumulação determinística em ponto fixo de 32 bits não é, portanto, uma substituição neutra do `float32` para esse gradiente: ela troca resolução por faixa, e a troca tem de ser medida.

O resultado se encaixa na literatura de somatório reprodutível. As técnicas de Demmel e Nguyen (2013, 2015) e de Ahrens, Demmel e Nguyen (2020) obtêm somas independentes da ordem por pré-arredondamento em faixas de expoente, e Collange et al. (2015) usam acumuladores longos para redução em GPU. A variante deste trabalho é uma simplificação barata dessas ideias, com um único inteiro de 32 bits por componente, e a faixa dinâmica medida mostra o preço da simplificação. Um acumulador mais largo, de 64 bits ou de várias palavras, seria o passo seguinte; o repositório não tem infraestrutura para isso, e ele não foi testado.

Há um ganho lateral de portabilidade. A adição atômica inteira é parte do núcleo do SPIR-V, enquanto a adição atômica em ponto flutuante exige a extensão `VK_EXT_shader_atomic_float` (Khronos Group, 2020). D4 elimina essa dependência no *shader* que converte, mas não no programa: as outras implementações do backward e a reordenação Morton continuam usando a extensão.

## 6.6 Ameaças à validade

### 6.6.1 Validade interna

As principais ameaças à validade interna são:

a) D3 não é uma série homogênea: tem três estratos de ambiente, e não se pode afirmar que a mudança de kernel e de `libc6` alterou a dispersão, nem que não alterou. O Mesa foi o mesmo em todas as execuções;

b) o teste de comparação de dispersão (§5.2) foi especificado depois de observadas as descritivas e com a direção esperada conhecida; o histórico do `git` o situa em 2026-09-20, e não na data do cabeçalho, e a ausência de testes de escala anteriores é declaração não verificável;

c) os parâmetros de D4, D4b e H3b foram fixados depois de observar as séries anteriores. A identidade de hash não tem grau de liberdade em relação a eles, mas a qualidade e a dispersão de D4b dependem da escala escolhida com dados vistos;

d) a regra de parada não foi seguida em D0–D3 e em D4 (desvios R-1 e R-2);

e) as execuções instrumentadas sincronizam a GPU e podem suprimir uma fonte dependente de temporização;

f) o defeito de comportamento indefinido no backward do SSIM está presente em todos os degraus e não foi testado (seção 6.4);

g) o modo de números desnormalizados nos *shaders* é definido pela implementação, igual em todos os degraus, e não foi controlado; a especificação Vulkan não foi conferida quanto à semântica da adição inteira;

h) o controle placebo de H3b foi acrescentado depois do resultado, e o executor de H3b é outro arquivo que o das séries (D-13), com as diferenças enumeradas no adendo;

i) o plano não previu correção para comparações múltiplas. Como verificação exploratória, feita nesta redação, as duas reduções sustentadas (p = 2,2·10⁻³ e 6,1·10⁻⁴) ficariam abaixo de um limiar de Bonferroni para as nove comparações da Tabela 5 (0,05/9 ≈ 0,0056), e o aumento de H3b sobre D4b (p = 0,0139) não ficaria.

### 6.6.2 Validade de construto

O PSNR é a métrica principal, e o LPIPS-VGG está sob convenção de normalização não pretendida; os resultados de LPIPS valem para comparações internas. O IQR é uma medida de dispersão com variabilidade própria alta em N = 10 e N = 30, como mostrou a comparação por blocos. A identidade de hash é sensível à ordem dos registros; o diagnóstico pareado afastou a explicação por permutação em D4 e D4b, mas não tem correspondência recuperável em D3.

### 6.6.3 Validade externa

Há uma cena, uma resolução, imagens JPEG, uma estratégia de densificação, uma implementação (Vulkan), um driver e uma GPU. A generalização para implementações CUDA não foi testada. O mecanismo é geral a implementações que acumulam gradientes com atômicos de ponto flutuante, como reconhecem os próprios autores e mantenedores (seção 3.1), e o relato de que trocar o *backend* altera a ordem de acumulação o suficiente para violar tolerâncias de teste (Daily, 2026) indica que a sensibilidade não é peculiar ao VkSplat; nenhum dos dois fatos substitui uma medição.

### 6.6.4 Verificabilidade

A anterioridade do pré-registro está no histórico de um repositório privado. Enquanto o repositório não for tornado público ou depositado em cópia datada, a banca só pode verificá-la com acesso concedido pelo autor.

## 6.7 Limitações

Além das ameaças acima, o trabalho tem limitações de escopo declaradas antes ou durante a execução:

a) H4, a comparação com os valores publicados do VkSplat, não foi executada;

b) a configuração secundária com densificação MCMC, prevista como opcional no pré-registro, não foi executada;

c) a fonte residual de D4 e D4b não foi identificada; a busca foi encerrada por decisão do autor depois de três execuções do teste de estágios que não caracterizaram o único evento observado;

d) só o gradiente acumulado por gaussiana foi medido, e não os termos individuais; os componentes `xy` e `rgb` não foram medidos densamente, e não se sabe se estouraram em D4 ou D4b;

e) a busca de originalidade está incompleta, e o trabalho não alega ineditismo (seção 3.5).

Quadro 6 – O que os resultados sustentam e com que força

| Afirmação | Força |
|---|---|
| Execuções nominalmente idênticas produzem modelos distintos, em todos os degraus (153 de 153) | pré-registrada (H1), resultado categórico |
| A dispersão de PSNR em D0 é relevante na escala das diferenças publicadas por cena (9,0% dos pares ≥ 0,10 dB) | pré-registrada (H2), com margem incerta e avaliada em N = 30 (R-1) |
| No estado fixo de D3, o não-determinismo está no backward | exploratória, observação direta (140 de 140) |
| A acumulação inteira reduz a dispersão de PSNR em relação a D3 | procedimento do §5.2 (desvio declarado): pré-registrado para D4b (§11.12.6) e aplicado a D4 depois da série, como o §6 prevê para cada transição; o confundidor da cônica enfraquece em D4b, mas não some |
| A acumulação inteira não elimina a dispersão | pré-registrada (H3.4 e H3.4b refutadas) |
| A perda de 0,39 dB de D4 vem da quantização da cônica, e não do determinismo | exploratória, com evidência direta a favor em D4b |
| A atribuição passo a passo de D0 a D3 | não estabelecida, por falta de poder |
| Uma perturbação de 1 ULP numa posição inicial produz dispersão indistinguível da de D0 | pré-registrada (H3b), com controle placebo acrescentado depois |
| A fonte residual não é a não-associatividade | inferência |
| A fonte residual é X | não sustentada; fonte não identificada |
| Ponto fixo de 32 bits não cobre a faixa dinâmica do gradiente de cônica | exploratória, por medição densa em trajetórias de D3 |

Fonte: elaborado pelo autor (2026), a partir dos capítulos 4 e 5.
