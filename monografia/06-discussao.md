# 6 DISCUSSÃO

Este capítulo interpreta os resultados à luz da pergunta de pesquisa, separando o que os dados sustentam do que é inferência.

## 6.1 Quão reprodutíveis são as métricas nesta configuração

No código como distribuído (D0), trinta treinos com código, configuração e semente da GPU iguais, mas com a ordem das imagens embaralhada sem semente, produziram trinta modelos diferentes da cena `garden`, com IQR de PSNR de 0,0530 dB e amplitude de 0,1905 dB. Nenhuma das métricas é reprodutível bit a bit, e a dispersão não é desprezível: 9,0% dos pares diferem em pelo menos 0,10 dB. Essa dispersão inclui a da ordem não semeada, que é estocasticidade algorítmica, e não não-determinismo de execução (Quadro 1); quanto ela contribui não foi estabelecido (seção 6.4). Em D3, onde só restam os atômicos de `float32`, o IQR cai para 0,0334 dB e a amplitude para 0,0944 dB; 13,3% dos pares diferem em pelo menos 0,05 dB, e nenhum em 0,10 dB (seção 5.3).

O NerfBaselines reporta, para o 3DGS no Mip-NeRF 360, desvio-padrão de 0,02 a 0,03 dB sobre quatro treinos, calculado sobre a média das cenas (Kulhanek; Sattler, 2025); por inferência deste trabalho, se a variação das cenas fosse independente, o desvio por cena seria maior por um fator próximo da raiz do número de cenas, da ordem de 0,06 dB, comparável ao IQR de D0. As medições não são diretamente comparáveis, porque as implementações são outras, o protocolo de semente da segunda versão do NerfBaselines não é declarado e desvio-padrão e IQR são estatísticas diferentes; elas apenas não se contradizem.

## 6.2 O que a dispersão implica para a comparabilidade de resultados publicados

No código como distribuído, uma comparação de execução única, numa cena, entre duas variantes que diferem na ordem do limiar de 0,10 dB, tirado das diferenças apresentadas como paridade ou ganho na gsplat (Ye et al., 2024) e no Mip-Splatting (Yu et al., 2023), não separa o efeito da variante do ruído: quase uma em cada dez comparações entre execuções do mesmo código já dá essa diferença. Com a ordem das imagens semeada, a escala muda. Em D3, nenhum dos 435 pares chegou a 0,10 dB, e 13,3% passaram de 0,05 dB; ali, a afirmação vale para diferenças de poucas centésimas de decibel, e não para um décimo. D1 e D2, que também semeiam a ordem, mas mantêm a escolha de *kernel* por latência ou a reordenação Morton, dão 2,3% e 6,2% dos pares com pelo menos 0,10 dB; a diferença entre esses degraus não foi estabelecida (seção 5.4).

Qual dessas escalas se aplica a uma implementação publicada depende do que ela fixa. O 3DGS original semeia a ordem das imagens: o script de treino fixa, antes do treino, a semente do gerador do Python do qual ela sai (Gaussian-Splatting, 2024). Quanto à ordem, ele se parece com os degraus de D1 em diante, e não com D0; a sua acumulação atômica, porém, é outra: em CUDA, com uma adição atômica por pixel e por gaussiana (Diff-Gaussian-Rasterization, 2024). A dispersão dessa implementação não foi medida aqui, e este trabalho não a estima.

A conclusão tem alcance limitado. Os valores publicados citados são médias sobre sete ou nove cenas, e a média reduz a dispersão quando a variação das cenas não é perfeitamente correlacionada. A afirmação deste trabalho é sobre a escala por cena. Ela atinge diretamente tabelas por cena e comparações feitas a partir de uma única execução, e atinge as médias de conjunto em menor grau, que este trabalho não mediu.

O NerfBaselines mostrou que pequenas diferenças de protocolo de avaliação podem inflar artificialmente o desempenho de métodos (Kulhanek; Sattler, 2025), e a dispersão entre treinos já foi reconhecida (seção 3.1). A contribuição deste trabalho está em medi-la com distribuição e intervalo e em atribuí-la a mecanismos.

Para quem reporta resultados de treino de 3DGS, as consequências práticas são as que Hoefler e Belli (2015) recomendam para medições não determinísticas, aplicadas aqui à qualidade, e não ao desempenho: declarar que a medição não é determinística, reportar N, a distribuição e um intervalo, e evitar a média nua. A essas, este trabalho acrescenta uma condição específica: declarar o que foi fixado (semente da GPU, ordem das imagens, escolha de *kernel*, reordenação) e o que não foi. Sem isso, um leitor não sabe se a dispersão reportada mistura variação algorítmica com não-determinismo de execução.

## 6.3 Trajetória repetível não implica estabilidade

O resultado de H3b muda a leitura de D4 e D4b. D4b não é repetível no sentido do Quadro 1, porque as dez execuções têm hashes distintos, mas tem trajetória discreta repetível: as dez seguem a mesma sequência de densificação, terminam com o mesmo número de gaussianas e têm IQR de PSNR de 0,0040 dB. H3b foi pré-registrada como "repetibilidade não implica estabilidade" quando se esperava um degrau bit a bit repetível; como nenhum o foi, o adendo a aplicou a D4b e declarou que ele não é bit a bit idêntico (seção 4.10.5). Basta mudar um bit menos significativo de uma coordenada de uma gaussiana inicial para que a dispersão suba 7,4 vezes, até um nível sem diferença detectada em relação ao de D0 e ao de D3, com intervalos largos (Tabela 5). O controle placebo afasta a explicação de que a regravação do *buffer* bastaria para isso.

A consequência é que o treino é instável no sentido de Summers e Dinneen (2021), que relatam, para redes neurais, que "*even one-bit changes in initial parameters result in models converging to vastly different values*" (Summers; Dinneen, 2021, p. 9913). Por inferência, a dispersão medida em D0 e D3 não depende só de os atômicos de `float32` produzirem somas diferentes, mas também de o treino amplificar qualquer diferença mínima até o modelo inteiro; a amplificação só foi medida a partir de D4b. Nessa leitura, os atômicos introduzem a diferença inicial, e a sensibilidade que a amplifica é uma propriedade do treino.

Daí a consequência metodológica que este trabalho considera central: um treino de trajetória repetível, e com mais razão um treino determinístico, entrega uma amostra da distribuição e a esconde. Uma implementação determinística responderia sempre com o mesmo número, e esse número seria uma realização de uma distribuição cuja largura, nesta configuração e sob a perturbação de H3b, é da ordem de 0,03 dB de IQR e 0,07 dB de amplitude. A mediana de D4b é, na prática, uma única amostra dessa distribuição. Isso ajuda a ler o próprio critério QD4b: os 0,034 dB que separam D4b de D3 estão dentro da dispersão revelada por H3b, enquanto o ganho de 0,357 dB de D4 para D4b é cerca de doze vezes o IQR de H3b (0,0296 dB) e cinco vezes a sua amplitude (0,0665 dB). Determinismo serve à depuração e à auditoria, porque torna uma execução reproduzível; para comparar métodos, ainda é preciso amostrar a distribuição, variando sementes ou perturbações. Essa recomendação é inferência a partir de H3b e não foi testada com outras perturbações.

O alcance de H3b é limitado. Há um único tipo de perturbação (o bit menos significativo da coordenada x da posição), uma cena e N = 10. O critério primário sustenta H3b por omissão, e seu intervalo não exclui que a dispersão sob perturbação seja cerca de um sétimo da de D0 (limite inferior de 0,14). O que torna o resultado mais forte que uma ausência de evidência é o critério secundário, que mostra aumento sobre D4b com limite inferior de 1,6. Esse aumento tem uma ressalva: o plano não previu correção para comparações múltiplas, e o p = 0,0139 passa numa correção de Bonferroni restrita aos dois critérios de H3b (0,05/2 = 0,025), mas não numa correção sobre as nove comparações da Tabela 5 (0,0056); o intervalo bootstrap também não é ajustado (seção 6.6.1).

## 6.4 Atribuição: o que a escada mostra e o que não mostra

A evidência de que a acumulação atômica em `float32` do backward é a fonte imediata e dominante do não-determinismo em D3 vem de três observações independentes. No teste de estágios, com entradas idênticas, o backward de D3 produziu um gradiente diferente em cada uma de 140 repetições, enquanto forward e perda foram idênticos. Na medição de gradientes, as repetições de D3 já diferem no primeiro backward. E em D4, com a acumulação inteira, o estado inteiro do treino ficou idêntico por mais de 14 mil passos nos dois pares rastreados, e o backward não variou em 140 repetições.

Essa conclusão vale para D3, isto é, com a semente das imagens fixa, o *kernel* fixo e a reordenação desligada. A atribuição passo a passo entre D0 e D3 não foi estabelecida. A comparação dos degraus intermediários exigiria cerca de 95 execuções por degrau, pela projeção feita em 2026-09-22, e a própria medida de dispersão variou 3,6 vezes entre blocos do mesmo degrau. Os dados são compatíveis tanto com efeitos pequenos das três primeiras intervenções quanto com efeito nulo, e o trabalho não afirma nenhum dos dois. A hipótese H3.3, sobre a reordenação Morton, permanece com mecanismo plausível, lido no código, e efeito não detectado com N = 30.

D4 e D4b reduzem o IQR de PSNR para cerca de um oitavo do de D3, mas não eliminam a dispersão. A fonte residual não foi identificada. Sabe-se que é rara e tardia: as trajetórias de D4 coincidem por mais de 13 mil passos, e o teste de estágios registrou um único evento em cerca de 1,7·10⁴ repetições, sem separar cálculo de leitura. Como em D4 as somas atômicas restantes são inteiras, a fonte residual provavelmente não é a não-associatividade; candidatas são uma condição de corrida, a leitura de memória não inicializada ou um evento de hardware ou de leitura. Nenhuma foi demonstrada.

Uma candidata surgiu depois das séries: em 2026-10-16, foi aberta no repositório do VkSplat uma correção externa para o backward do SSIM, que recebe 12 bytes de *push constants* enquanto o *shader* lê 16, comportamento indefinido (Van Holland, 2026) presente em todas as tags, de D0 a D4b. Se os bytes não escritos forem constantes, o defeito não é fonte de dispersão dentro de uma série, mas não se pode supor que afete todos os degraus igualmente. No teste de estágios, o gradiente da perda deu um único hash em D3 e D4, mais compatível com valor constante; a hipótese não foi testada.

## 6.5 Custo do determinismo e limites do ponto fixo de 32 bits

O custo em tempo contrariou a expectativa de que operações determinísticas costumam ser mais lentas (PyTorch Contributors, 2026; Zhuang et al., 2021). A única intervenção cara foi desligar a reordenação Morton, que custa 14,0% do tempo de treino por perda de coalescência; a acumulação em ponto fixo deixou o treino cerca de 7% mais rápido que D3, por causa não investigada. A comparação mede um estágio de uma implementação e não se generaliza.

O custo em qualidade depende da escala, e é aí que o ponto fixo de 32 bits mostra seu limite. O gradiente acumulado de cônica cobre mais de 40 bits de faixa dinâmica, com picos raros várias ordens de grandeza acima da mediana. Com as escalas de D4, dimensionadas por uma amostragem que não viu esses picos, a maior parte do gradiente de cônica vira zero, pela medição em trajetórias de D3, uma parte dos acumuladores estourou e a qualidade caiu 0,39 dB. Com a escala de D4b e o limite por termo, o estouro do acumulador de cônica ficou impossível e a qualidade ficou dentro da margem de 0,10 dB em relação a D3, mas cerca de 23% do gradiente de cônica ainda vira zero no regime. A acumulação em ponto fixo de 32 bits não é, portanto, uma substituição neutra do `float32` para esse gradiente: ela troca resolução por faixa. A variante deste trabalho é uma simplificação barata das técnicas de somatório reprodutível (seção 2.3), com um único inteiro de 32 bits por componente; um acumulador mais largo, de 64 bits ou de várias palavras, seria o passo seguinte e não foi testado.

## 6.6 Ameaças à validade

### 6.6.1 Validade interna

As principais ameaças à validade interna são:

a) D3 não é uma série homogênea: tem três estratos de ambiente, e não se pode afirmar que a mudança de kernel e de `libc6` alterou a dispersão, nem que não alterou. O Mesa foi o mesmo em todas as execuções;

b) os desvios declarados no Apêndice A que enfraquecem afirmações: o teste de comparação de dispersão (§5.2) especificado depois de observadas as descritivas, os parâmetros de D4, D4b e H3b fixados depois das séries anteriores, a regra de parada não seguida em D0–D3 e em D4 (R-1 e R-2) e o controle placebo de H3b acrescentado depois do resultado, com outro executor (D-13); ver seção 4.11;

c) as execuções instrumentadas sincronizam a GPU e podem suprimir uma fonte dependente de temporização;

d) o defeito de comportamento indefinido no backward do SSIM está presente em todos os degraus e não foi testado (seção 6.4);

e) o modo de números desnormalizados nos *shaders* é definido pela implementação, igual em todos os degraus, e não foi controlado; a especificação Vulkan não foi conferida quanto à semântica da adição inteira;

f) o plano não previu correção para comparações múltiplas. Como verificação exploratória, feita nesta redação, as duas reduções sustentadas (p = 2,2·10⁻³ e 6,1·10⁻⁴) ficariam abaixo de um limiar de Bonferroni para as nove comparações da Tabela 5 (0,05/9 ≈ 0,0056), e o aumento de H3b sobre D4b (p = 0,0139) não ficaria.

### 6.6.2 Validade de construto

O PSNR é a métrica principal, e o LPIPS-VGG está sob convenção de normalização não pretendida; os resultados de LPIPS valem para comparações internas. O IQR é uma medida de dispersão com variabilidade própria alta em N = 10 e N = 30, como mostrou a comparação por blocos. A identidade de hash é sensível à ordem dos registros; o diagnóstico pareado afastou a explicação por permutação em D4 e D4b, mas não tem correspondência recuperável em D3.

### 6.6.3 Validade externa

Há uma cena, uma resolução, imagens JPEG, uma estratégia de densificação, uma implementação (Vulkan), um driver e uma GPU. A generalização para implementações CUDA não foi testada. O mecanismo é geral a implementações que acumulam gradientes com atômicos de ponto flutuante, como reconhecem os próprios autores e mantenedores (seção 3.1), e o relato de que trocar o *backend* altera a ordem de acumulação o suficiente para violar tolerâncias de teste (Daily, 2026) indica que a sensibilidade não é peculiar ao VkSplat; nenhum dos dois fatos substitui uma medição.

### 6.6.4 Verificabilidade

A anterioridade do pré-registro pode ser conferida no histórico público do repositório do trabalho. As datas dos *commits* são registradas pelo próprio autor, sem carimbo de tempo de terceiros, e o texto cita o repositório sem versão fixa; o histórico, porém, preserva cada versão do pré-registro e do material suplementar.

## 6.7 Limitações

Além das ameaças acima, o trabalho tem limitações de escopo declaradas antes ou durante a execução:

a) H4, a comparação com os valores publicados do VkSplat, não foi executada;

b) a configuração secundária com densificação MCMC, prevista como opcional no pré-registro, não foi executada;

c) a fonte residual de D4 e D4b não foi identificada; a busca foi encerrada por decisão do autor depois de três execuções do teste de estágios que não caracterizaram o único evento observado;

d) só o gradiente acumulado por gaussiana foi medido, e não os termos individuais; os componentes `xy` e `rgb` não foram medidos densamente, e não se sabe se estouraram em D4 ou D4b;

e) a busca de originalidade está incompleta, e o trabalho não alega ineditismo (seção 3.4).

Quadro 6 – O que os resultados sustentam e com que força

| Afirmação | Força |
|---|---|
| Execuções nominalmente idênticas produzem modelos distintos, em todos os degraus (153 de 153) | pré-registrada (H1), resultado categórico |
| A dispersão de PSNR em D0 é relevante na escala das diferenças publicadas por cena (9,0% dos pares ≥ 0,10 dB) | pré-registrada (H2), com margem incerta e avaliada em N = 30 (R-1) |
| Com só os atômicos (D3), nenhum dos 435 pares chega a 0,10 dB, e 13,3% passam de 0,05 dB | descritiva, fora dos critérios; não se generaliza a outras implementações |
| No estado fixo de D3, o não-determinismo está no backward | exploratória, observação direta (140 de 140) |
| A acumulação inteira reduz a dispersão de PSNR em relação a D3 | procedimento do §5.2 (desvio declarado): pré-registrado para D4b (§11.12.6) e aplicado a D4 depois da série, como o §6 prevê para cada transição; o confundidor da cônica enfraquece em D4b, mas não some |
| A acumulação inteira não elimina a dispersão | pré-registrada (H3.4 e H3.4b refutadas) |
| A perda de 0,39 dB de D4 vem da quantização da cônica, e não do determinismo | exploratória, com evidência direta a favor em D4b |
| A atribuição passo a passo de D0 a D3 | não estabelecida, por falta de poder |
| Uma perturbação de 1 ULP numa posição inicial eleva a dispersão a um nível sem diferença detectada em relação à de D0 (razão 0,56, IC de 0,14 a 1,32) | pré-registrada (H3b), com controle placebo acrescentado depois; o aumento sobre D4b não passa em Bonferroni sobre as nove comparações |
| A fonte residual não é a não-associatividade | inferência |
| A fonte residual é X | não sustentada; fonte não identificada |
| Ponto fixo de 32 bits não cobre a faixa dinâmica do gradiente de cônica | exploratória, por medição densa em trajetórias de D3 |

Fonte: elaborado pelo autor (2026), a partir dos capítulos 4 e 5.
