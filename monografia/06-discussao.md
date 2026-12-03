# 6 DISCUSSÃO

## 6.1 Quão reprodutíveis são as métricas nesta configuração

No código como distribuído (D0), trinta treinos com código, configuração e semente da GPU iguais, mas com a ordem das imagens embaralhada sem semente, produziram trinta modelos diferentes da cena `garden`, com IQR de PSNR de 0,0530 dB e amplitude de 0,1905 dB. Nenhuma das métricas é reprodutível bit a bit, e a dispersão não é desprezível: 9,0% dos pares diferem em pelo menos 0,10 dB. Essa dispersão inclui a da ordem não semeada, que o Quadro 1 classifica como estocasticidade algorítmica; quanto ela contribui não foi estabelecido (seção 6.4). Em D3, onde só restam os atômicos de `float32`, o IQR cai para 0,0334 dB e a amplitude para 0,0944 dB; 13,3% dos pares diferem em pelo menos 0,05 dB, e nenhum em 0,10 dB (seção 5.3).

O NerfBaselines reporta, para o 3DGS no Mip-NeRF 360, desvio-padrão de 0,02 a 0,03 dB sobre quatro treinos, calculado sobre a média das cenas (Kulhanek; Sattler, 2025); por inferência deste trabalho, se a variação das cenas fosse independente, o desvio por cena seria maior por um fator próximo da raiz do número de cenas, da ordem de 0,06 dB, comparável ao IQR de D0. As medições não são diretamente comparáveis, porque as implementações são outras, o protocolo de semente da segunda versão do NerfBaselines não é declarado e desvio-padrão e IQR são estatísticas diferentes; elas apenas não se contradizem.

## 6.2 O que a dispersão implica para a comparabilidade de resultados publicados

O limiar de 0,10 dB foi tirado das diferenças que a gsplat (Ye et al., 2024) e o Mip-Splatting (Yu et al., 2023) apresentam como paridade ou ganho. No código como distribuído, quase uma em cada dez comparações entre execuções do mesmo código já dá uma diferença desse tamanho. Por isso, quando duas variantes diferem nessa ordem, comparar uma execução de cada numa cena não separa o efeito da variante do ruído. Com a ordem das imagens semeada, a escala muda. Em D3, nenhum dos 435 pares chegou a 0,10 dB, e 13,3% passaram de 0,05 dB; ali, a afirmação vale só para diferenças de poucas centésimas de decibel. D1 e D2, que também semeiam a ordem, mas mantêm a escolha de *kernel* por latência ou a reordenação Morton, dão 2,3% e 6,2% dos pares com pelo menos 0,10 dB; a diferença entre esses degraus não foi estabelecida (seção 5.4).

Qual dessas escalas se aplica a uma implementação publicada depende do que ela fixa. O 3DGS original semeia a ordem das imagens: o script de treino fixa, antes do treino, a semente do gerador do Python do qual ela sai (Gaussian-Splatting, 2024). Quanto à ordem, ele se parece com os degraus de D1 em diante; a sua acumulação atômica, porém, é outra: em CUDA, com uma adição atômica por pixel e por gaussiana (Diff-Gaussian-Rasterization, 2024). A dispersão dessa implementação não foi medida aqui, e este trabalho não a estima.

Os valores publicados citados são médias sobre sete ou nove cenas, e a média reduz a dispersão quando a variação das cenas não é perfeitamente correlacionada. A afirmação deste trabalho é sobre a escala por cena. Ela atinge diretamente tabelas por cena e comparações feitas a partir de uma única execução, e atinge as médias de conjunto em menor grau, que este trabalho não mediu.

Para quem publica resultados de treino de 3DGS, valem as recomendações de Hoefler e Belli (2015) para medições não determinísticas, aqui aplicadas à qualidade em vez do desempenho. Elas pedem declarar que a medição não é determinística e informar N, a distribuição e um intervalo, sem apresentar só a média. A essas, este trabalho acrescenta uma condição específica: declarar o que foi fixado (semente da GPU, ordem das imagens, escolha de *kernel*, reordenação) e o que não foi. Sem isso, um leitor não sabe se a dispersão reportada mistura variação algorítmica com não-determinismo de execução.

## 6.3 Repetibilidade e estabilidade

D4b não é repetível no sentido do Quadro 1, porque as dez execuções têm hashes distintos, mas tem trajetória discreta repetível: as dez seguem a mesma sequência de densificação, terminam com o mesmo número de gaussianas e têm IQR de PSNR de 0,0040 dB. H3b foi pré-registrada como "repetibilidade não implica estabilidade" quando se esperava um degrau bit a bit repetível; como nenhum o foi, o adendo a aplicou a D4b e declarou que ele não é bit a bit idêntico (seção 4.10.5). A evidência mais direta de instabilidade vem da densificação, embora não seja o critério pré-registrado: as dez execuções de D4b e as três do placebo seguem a mesma sequência nos 144 eventos, enquanto nove das dez de H3b já divergem no primeiro evento, no passo 600 (seção 5.10). Essa evidência mostra que a perturbação é amplificada, mas não mede o tamanho da dispersão resultante. Em PSNR, a inversão do bit menos significativo de uma coordenada de uma gaussiana inicial elevou o IQR 7,4 vezes, até um nível sem diferença detectada em relação ao de D0 e ao de D3, com intervalos largos (Tabela 6). O controle placebo afasta a explicação de que a regravação do *buffer* bastaria para isso.

Nesse sentido, o treino é instável, como Summers e Dinneen (2021) relatam para redes neurais: "*even one-bit changes in initial parameters result in models converging to vastly different values*" (Summers; Dinneen, 2021, p. 9913). O resultado sugere uma leitura da dispersão de D0 e D3 que não foi testada diretamente: os atômicos de `float32` produzem somas diferentes no último bit, e o treino amplifica essas diferenças até o modelo inteiro. A amplificação só foi medida a partir de D4b.

Isso vale também para implementações determinísticas. Uma delas responderia sempre com o mesmo número, e esse número seria uma realização de uma distribuição cuja largura, nesta configuração e sob a perturbação de H3b, é da ordem de 0,03 dB de IQR e 0,07 dB de amplitude. A mediana de D4b é, na prática, uma única amostra dessa distribuição, e assim deve ser lido o critério QD4b: os 0,034 dB que separam D4b de D3 cabem na dispersão de H3b, enquanto o ganho de 0,357 dB de D4 para D4b é cerca de doze vezes o IQR de H3b (0,0296 dB) e cinco vezes a sua amplitude (0,0665 dB). O determinismo torna uma execução reproduzível e serve à depuração e à auditoria, mas não dispensa amostrar a distribuição, variando sementes ou perturbações, quando o objetivo é comparar métodos. Essa recomendação é inferência a partir de H3b e não foi testada com outras perturbações.

H3b foi testada com um único tipo de perturbação (o bit menos significativo da coordenada x da posição), uma cena e N = 10. O critério primário a sustenta só porque não detecta redução em relação a D0, com intervalo largo (seção 5.10). A evidência positiva vem da densificação e do aumento sobre D4b no critério secundário (limite inferior de 1,6); este último não resiste a uma correção para as nove comparações da Tabela 6 (seção 6.6.1).

## 6.4 Atribuição: o que a escada mostra e o que não mostra

A evidência de que a acumulação atômica em `float32` do backward é a fonte imediata e dominante do não-determinismo em D3 vem de três observações convergentes. No teste de estágios, com entradas idênticas, o backward de D3 produziu um gradiente diferente em cada uma de 140 repetições, enquanto forward e perda foram idênticos. Na medição de gradientes, as repetições de D3 já diferem no primeiro backward. E em D4, com a acumulação inteira, o estado inteiro do treino ficou idêntico por mais de 14 mil passos nos dois pares rastreados, e o backward não variou em 140 repetições.

Essa conclusão vale para D3, isto é, com a semente das imagens fixa, o *kernel* fixo e a reordenação desligada. A atribuição passo a passo entre D0 e D3 não foi estabelecida, por falta de poder (seção 5.4): com esses dados, não é possível distinguir um efeito pequeno das três primeiras intervenções de um efeito nulo. A hipótese H3.3, sobre a reordenação Morton, permanece com mecanismo plausível, lido no código, e efeito não detectado com N = 30.

D4 e D4b reduzem o IQR de PSNR para cerca de um oitavo do de D3, mas não eliminam a dispersão. A fonte residual não foi identificada. Sabe-se que é rara e tardia: as trajetórias de D4 coincidem por mais de 13 mil passos, e o teste de estágios registrou um único evento em cerca de 1,7·10⁴ repetições, sem separar cálculo de leitura. A busca foi encerrada por decisão do autor depois de três execuções desse teste. Como em D4 as somas atômicas restantes são inteiras, a fonte residual provavelmente não é a não-associatividade; candidatas são uma condição de corrida, a leitura de memória não inicializada ou um evento de hardware ou de leitura. Nenhuma foi demonstrada.

Uma candidata surgiu depois das séries. Em 2026-10-16, foi aberta no repositório do VkSplat uma correção externa para o backward do SSIM (Van Holland, 2026): ele recebe 12 bytes de *push constants*, mas o *shader* lê 16. É um comportamento indefinido, presente em todas as tags, de D0 a D4b. Se os bytes não escritos forem constantes, o defeito não é fonte de dispersão dentro de uma série, mas não se pode supor que afete todos os degraus igualmente. No teste de estágios, o gradiente da perda deu um único hash em D3 e D4, mais compatível com valor constante; a hipótese não foi testada.

## 6.5 Custo do determinismo e limites do ponto fixo de 32 bits

O custo em tempo contrariou a expectativa de que operações determinísticas costumam ser mais lentas (PyTorch Contributors, 2026; Zhuang et al., 2021). A única intervenção cara foi desligar a reordenação Morton, que custa 14,0% do tempo de treino; a acumulação em ponto fixo deixou o treino cerca de 7% mais rápido que D3, por causa não investigada. A comparação mede um estágio de uma implementação e não se generaliza.

O custo em qualidade depende da escala, e é aí que o ponto fixo de 32 bits mostra seu limite. Entre os passos 5.000 e 30.000, os valores não nulos do gradiente acumulado de cônica vão de cerca de $2^{-35}$ (percentil de 10%) a $2^{-17}$ (percentil de 99%), e os picos raros chegam a cerca de $2^{21}$; no início do treino, chegam a $2^{23}$ (seção 5.6). Com as escalas de D4, dimensionadas por uma amostragem que não viu esses picos, a maior parte do gradiente de cônica vira zero, pela medição em trajetórias de D3, uma parte dos acumuladores estourou e a qualidade caiu 0,39 dB. Com a escala de D4b e o limite por termo, o estouro do acumulador de cônica ficou impossível e a qualidade ficou dentro da margem de 0,10 dB em relação a D3, mas cerca de 23% do gradiente de cônica ainda vira zero no regime. A acumulação em ponto fixo de 32 bits não é, portanto, uma substituição neutra do `float32` para esse gradiente: ela troca resolução por faixa. A variante deste trabalho usa um único inteiro de 32 bits por componente; um acumulador mais largo, de 64 bits ou de várias palavras, seria o passo seguinte e não foi testado.

## 6.6 Limitações e ameaças à validade

### 6.6.1 Validade interna

As principais ameaças à validade interna são:

a) D3 não é uma série homogênea: tem três estratos de ambiente, e não se sabe se a mudança de kernel Linux e de `libc6` alterou a dispersão, embora o Mesa tenha sido o mesmo em todas as execuções;

b) os desvios do pré-registro que enfraquecem afirmações, como o teste de dispersão especificado depois das descritivas e as regras de parada não seguidas (seção 4.9.4 e Apêndice A);

c) as execuções instrumentadas sincronizam a GPU e podem suprimir uma fonte dependente de temporização;

d) o defeito de comportamento indefinido no backward do SSIM está presente em todos os degraus e não foi testado (seção 6.4);

e) o modo de números desnormalizados nos *shaders* é definido pela implementação, igual em todos os degraus, e não foi controlado;

f) o plano não previu correção para comparações múltiplas, e o intervalo bootstrap de H3b também não é ajustado. Como verificação exploratória, não prevista no plano, as duas reduções sustentadas (p = 2,2·10⁻³ e 6,1·10⁻⁴) ficariam abaixo de um limiar de Bonferroni para as nove comparações da Tabela 6 (0,05/9 ≈ 0,0056). O aumento de H3b sobre D4b (p = 0,0139) não ficaria, embora passe numa correção restrita aos dois critérios de H3b (0,05/2 = 0,025).

### 6.6.2 Validade de construto

O PSNR é a métrica principal, e o LPIPS-VGG está sob convenção de normalização não pretendida; os resultados de LPIPS valem para comparações internas. O IQR é uma medida de dispersão com variabilidade própria alta em N = 10 e N = 30, como mostrou a comparação por blocos. A identidade de hash é sensível à ordem dos registros; o diagnóstico pareado afastou a explicação por permutação em D4 e D4b, mas não tem correspondência recuperável em D3. Em D0, H1 é verdadeira por construção, porque a ordem das imagens não é semeada; o teste informativo de H1 começa em D1 (seção 5.2). Do gradiente, mediu-se só o acumulado por gaussiana, sem os termos individuais; os componentes `xy` e `rgb` não foram medidos densamente, e não se sabe se estouraram em D4 ou D4b.

### 6.6.3 Validade externa

Há uma cena, uma resolução, imagens JPEG, uma estratégia de densificação, uma implementação (Vulkan), um driver e uma GPU. A generalização para implementações CUDA não foi testada, e não foram executadas a comparação com os valores publicados do VkSplat, que usam imagens em PNG (seção 4.3), nem a configuração com densificação MCMC. Os próprios autores e mantenedores reconhecem que o mecanismo vale para qualquer implementação que acumule gradientes com atômicos de ponto flutuante (seção 3.1). Daily (2026) relata que trocar o *backend* muda a ordem de acumulação o bastante para violar tolerâncias de teste, o que indica que a sensibilidade não é peculiar ao VkSplat. Ainda assim, esses dois fatos não substituem uma medição.

### 6.6.4 Verificabilidade

A anterioridade do pré-registro pode ser conferida no histórico público do repositório do trabalho. As datas dos *commits* são registradas pelo próprio autor, sem carimbo de tempo de terceiros, e o texto cita o repositório sem versão fixa; o histórico, porém, preserva cada versão do pré-registro e do material suplementar.
