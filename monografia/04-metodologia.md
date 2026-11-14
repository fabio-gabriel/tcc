# 4 METODOLOGIA

## 4.1 Delineamento e estatuto das afirmações

O trabalho é um estudo experimental de uma única configuração de treino (uma cena, um conjunto de hiperparâmetros, uma máquina), organizado como uma escada de ablação cumulativa. Cada degrau remove uma fonte de não-determinismo identificada no código e é medido como uma série independente de execuções nominalmente idênticas. A pergunta não é se um degrau melhora a qualidade, e sim se ele reduz a dispersão entre execuções e a que custo. A Figura 1 resume o delineamento: os degraus, as séries derivadas do último deles e os testes complementares.

Figura 1 – Delineamento experimental: degraus da escada de ablação, séries derivadas de D4b e testes complementares

![Delineamento experimental](figuras/fig00_delineamento.pdf)

Fonte: elaborado pelo autor (2026).

Nota: cada degrau contém as intervenções dos anteriores (sinal +), e N é o número de execuções da série. Os degraus estão descritos na seção 4.5, as grandezas medidas na seção 4.7 e os testes complementares na seção 4.10.

Toda afirmação dos capítulos de resultados e discussão recebe um de três estatutos:

a) pré-registrada: hipótese, estatística e critério de decisão fixados em commit antes da série que os avalia;

b) exploratória: análise definida depois de observar algum dado, ainda que a regra de leitura tenha sido fixada antes da execução específica que a alimenta;

c) inferência: conclusão que não decorre diretamente de um teste, mas de leitura de código, de especificação ou de combinação de resultados.

A ordem real dos eventos é declarada onde enfraquece uma afirmação (seção 1.3), como recomendam Hoefler e Belli (2015), para que o leitor avalie por conta própria a certeza dos resultados.

O pré-registro, os dados de cada tabela e figura e os scripts que os produzem estão no repositório público do trabalho (`github.com/fabio-gabriel/tcc`). Em todo o texto, o sinal § remete a seções do pré-registro, e as seções desta monografia são indicadas pela palavra "seção". O repositório guarda ainda quatro textos de material suplementar com o detalhe que este capítulo resume. S1 traz os resultados por execução; S2, a *toolchain*, os *commits* e as verificações; S3, o inventário do ambiente de execução; e S4, o diagnóstico pareado dos modelos. O código dos degraus está no fork (seção 4.3).

## 4.2 Pré-registro em estágios

O protocolo foi pré-registrado em commit, em estágios, cada um antes das execuções que governa. A Tabela 1 resume a cronologia, verificável pelo histórico do `git`.

Tabela 1 – Cronologia do pré-registro e das séries medidas

| Documento ou evento | Commit | Data e hora (UTC−3) | Relação com os dados |
|---|---|---|---|
| Estágio 1: protocolo de D0 a D3 (§1–§9) | `f02183b` | 2026-09-08 21:57 | antes da primeira execução medida (D0, 22:52 do mesmo dia) |
| Desvio do teste entre degraus (§5.2) | `aa79cf9` | 2026-09-20 22:46 | depois das descritivas de D0–D3 com N=10 e de D0–D2 com N=20; antes de existirem os dados de D3 com N=20 (o segundo bloco de D3 já estava em execução e terminou às 01:15 do dia seguinte) |
| Adendo de D4 (§11.1–§11.9) | `02722af` | 2026-09-25 17:57 | minutos antes do teste de recompilação (seção 4.5.2); antes da série D4 |
| Resultado do teste de recompilação e vinculação (§11.10) | `6bc589d` | 2026-09-30 19:03 | minutos antes do commit de D4 no fork; antes da série D4 |
| SHA (*secure hash algorithm*) de D4 e verificações dos binários (§11.11) | `b8b766d` | 2026-10-01 07:29 | depois da série D4, executada na noite de 2026-09-30; o commit e a tag de D4 já estavam no remoto antes dela |
| Adendo de D4b (§11.12) | `5a3b4a7` | 2026-10-15 19:34 | minutos antes do commit de D4b; antes da série |
| SHA de D4b e verificações dos binários (§11.13) | `5957879` | 2026-10-15 19:49 | antes do início da série D4b |
| Adendo de H3b (§11.14) | `8787bde` | 2026-10-16 11:02 | antes do início da série H3b |
| Controle placebo de H3b (§11.15) | `c138f67` | 2026-10-16 15:36 | depois do resultado de H3b; antes da série placebo |

Fonte: elaborado pelo autor (2026), a partir do pré-registro, §1, §5.2 e §11.10–§11.15, e dos registros de execução.

## 4.3 Objeto experimental

O código de treino é o VkSplat (Chen; Ibrahim; Liu, 2026), implementação do treino de 3DGS inteiramente em *compute shaders* Vulkan, distribuída sob a licença Apache-2.0. O trabalho usa um fork próprio (`github.com/fabio-gabriel/vksplatTCC`, ramo `tcc-base`) a partir do commit `b3ad2b0` do repositório original. Os *shaders* são escritos em Slang e versionados já compilados para SPIR-V; o módulo Python é compilado localmente. O README do commit-base lista como configurações testadas GPUs NVIDIA e Intel e a AMD Radeon RX 7800 XT, de arquitetura RDNA 3; a arquitetura RDNA 4, usada neste trabalho, não consta da lista (VkSplat, 2026).

A cena é `garden`, do conjunto Mip-NeRF 360 (Barron et al., 2022), na resolução `images_4`, com as imagens em JPEG tal como distribuídas. São 185 imagens de 1297 × 840 pixels, das quais 161 entram no treino e 24 na validação (`eval_interval = 8`). A inicialização parte de 138.766 pontos da reconstrução COLMAP que acompanha o conjunto.

O treino usa `TrainerConfig`, isto é, a densificação adaptativa do 3DGS original (*adaptive density control*, ADC), com 30.000 passos e todos os demais hiperparâmetros no valor padrão. O VkSplat oferece outra estratégia, a densificação MCMC (*Markov chain Monte Carlo*), e a escolha da ADC em vez dela foi registrada antes da primeira série. Na ADC, as decisões de duplicar, dividir e podar gaussianas são comparações de limiar sobre gradientes acumulados. Assim, uma diferença numérica mínima pode inverter uma decisão e alterar o número de primitivas. Isso cria um segundo canal de observação, discreto, além das métricas de imagem. A MCMC com limite de primitivas fixa a contagem final e suprime esse canal por construção.

O VkSplat não tem leitura de argumentos de linha de comando; a configuração é a classe `TrainerConfig`, com caminhos codificados para a máquina dos autores. Por isso o fork acrescenta um executor que importa o módulo, fixa o dispositivo de treino em `TRAIN_DEVICE = 0` e ajusta os caminhos. Em cada execução, o executor grava um registro de ambiente com o commit, o estado da árvore de trabalho, a versão do kernel Linux e a do Python. O commit de D0 contém apenas esse executor e um script auxiliar, sem alteração do comportamento do treino.

A avaliação é a do próprio VkSplat: PSNR, SSIM (Wang et al., 2004) e duas variantes de LPIPS (Zhang et al., 2018), calculadas pela biblioteca `torchmetrics` no processador central (CPU) sobre as 24 imagens de validação. As duas variantes de LPIPS não estão sob a mesma convenção. O LPIPS-VGG é calculado com `normalize=False` sobre imagens em [0, 1], quando a biblioteca espera [−1, 1]; o LPIPS-Alex usa `normalize=True`, a convenção pretendida. As duas são reportadas com a convenção declarada, e nenhuma é comparada a valores de terceiros.

## 4.4 Ambiente de execução

A Tabela 2 descreve o ambiente. Todas as 153 execuções das séries medidas registraram o mesmo dispositivo, `AMD Radeon RX 9070 XT (RADV GFX1201)`. Esse é o nome que o RADV, driver Vulkan de código aberto do projeto Mesa, atribui à placa. Em todas, a adição atômica em `float32` foi nativa, e os caminhos de emulação do VkSplat não foram acionados.

Tabela 2 – Ambiente de execução

| Item | Valor |
|---|---|
| Máquina | AMD Ryzen 7 5700X (8 núcleos, 16 *threads*); 15 GiB de memória de acesso aleatório (RAM) |
| GPU | AMD Radeon RX 9070 XT, arquitetura RDNA 4 (`gfx1201`), 16 GB |
| Sistema operacional | Ubuntu 24.04.4 LTS; kernel `7.0.0-30-generic` ou `7.0.0-31-generic`, da linha de habilitação de *hardware* (HWE) do Ubuntu, conforme o estrato |
| Driver Vulkan | RADV, Mesa 25.2.8, compilador de *shaders* ACO; `RADV_DEBUG` não definido |
| Vulkan | *loader* de instância 1.3.275; versão da interface de programação (API) Vulkan do dispositivo 1.4.318 |
| Subgrupos | tamanho nativo 64; o VkSplat exige 32, obtido por `VK_EXT_subgroup_size_control` |
| Atômicos de ponto flutuante | `shaderBufferFloat32AtomicAdd` nativo; `USE_EMULATED_F32_ATOMIC` não acionado |
| Python e avaliação | Python 3.12.3 em ambiente virtual; PyTorch para CPU, usado só na avaliação |
| Compilador Slang (D4, D4b) | `slangc` 2026.2.1 |

Fonte: elaborado pelo autor (2026), a partir do pré-registro, §2, e dos registros das execuções.

Três aspectos do ambiente não são controláveis e foram declarados como tal no pré-registro (§2): a carga de fundo da máquina, a temperatura e os estados de energia da GPU. Eles afetam as latências e, por meio delas, o escalonador de *kernels* de D0 e D1 (seção 4.5.1).

O ambiente de software não ficou constante. A atualização automática do Ubuntu instalou um kernel novo em 2026-09-09 e atualizou a `libc6` e o Python em 2026-09-21, quando foi desativada. Ela não alterou o Mesa, o *loader* Vulkan nem a `libdrm`; por isso o driver foi o mesmo em todas as execuções. Disso resultam cinco estratos de ambiente de software (A a E), e o Quadro 3 mostra a que estrato pertencem as execuções de cada série.

Quadro 3 – Estratos de ambiente por série

| Estrato | Definição | D0 | D1 | D2 | D3 | D4 | D4b | H3b | Placebo |
|---|---|---|---|---|---|---|---|---|---|
| A | kernel Linux `-30`, `libc6` 8.8, sem registro de ambiente por execução | 20 | 20 | 20 | 10 | — | — | — | — |
| B | kernel Linux `-31`, `libc6` 8.8, sem registro de ambiente por execução | — | — | — | 10 | — | — | — | — |
| C | kernel Linux `-31`, `libc6` 8.9 | 10 | 10 | 10 | 10 | — | — | — | — |
| D | idem, após reinício | — | — | — | — | 10 | — | — | — |
| E | idem, após novo reinício | — | — | — | — | — | 10 | 10 | 3 |

Fonte: elaborado pelo autor (2026).

Nota: a versão da `libc6` nos estratos A e B vem do histórico de pacotes, porque esses estratos não têm registro por execução.

## 4.5 Escada de ablação

Duas auditorias de código do commit `b3ad2b0` identificaram quatro fontes de não-determinismo no treino, e a escada remove uma por degrau. As intervenções são cumulativas: cada degrau contém todas as anteriores. O Quadro 4 resume a escada, com os commits do fork.

Quadro 4 – Escada de ablação

| Degrau | Intervenção | Fonte de não-determinismo eliminada | Commit |
|---|---|---|---|
| D0 | nenhuma (código distribuído mais o executor) | nenhuma; todas as fontes ativas | `3a5c0d9` |
| D1 | semear o embaralhamento das imagens (`random.seed(step)` em `simple_trainer.py`) | ordem de visitação das imagens de treino | `4cb921a` |
| D2 | `RASTERIZE_BACKWARD_USE_SCHEDULING 0` em `src/config.h` | escolha do *kernel* de backward por latência medida | `b395759` |
| D3 | desligar as duas chamadas a `executeMortonSorting` em `src/gs_trainer.cpp` | reordenação Morton periódica (6 atômicos `float32` e a permutação resultante) | `d222c47` |
| D4 | acumulação em ponto fixo com atômicos inteiros nos 9 sítios do backward `per_splat` | acumulação `float32` não-associativa no backward da rasterização | `2256085` |
| D4b | como D4, com outra escala e limite por termo só nos 3 componentes da cônica | idem a D4; reduz o confundidor de quantização da cônica | `8942107` |

Fonte: elaborado pelo autor (2026), a partir do pré-registro, §3.1, §11.11 e §11.13.

### 4.5.1 Degraus D0 a D3

Em D0 o script de treino embaralha a ordem das imagens com o gerador do Python sem semente, enquanto o lado da GPU é sempre semeado com o valor 42 no código C++. A linha que semearia o embaralhamento existe, comentada; D1 a ativa. Como a ordem das imagens altera o próprio conteúdo de cada gradiente, além da ordem das somas, essa fonte precede todas as outras.

Em AMD, o VkSplat escolhe entre implementações do backward da rasterização por amostragem de Thompson guiada pela latência medida de cada uma. Duas delas são sorteadas: `PerSplat` e `Tensor_0_8_8`. Elas não são numericamente equivalentes, porque agrupam os termos de forma diferente antes da acumulação e uma delas é compilada com outra formulação. D2 desliga o escalonamento e fixa a implementação `PerSplat` em todos os degraus seguintes.

A terceira fonte foi encontrada numa auditoria anterior ao pré-registro. A cada 100 passos o VkSplat reordena as gaussianas pela chave de Morton das posições, para melhorar a coalescência de acesso à memória. A fase que calcula a média e a variância das posições usa seis adições atômicas em `float32` entre grupos de trabalho. A chave é obtida quantizando a posição normalizada em 10 bits por eixo, uma função degrau: uma diferença no último bit da média pode mover uma gaussiana próxima de fronteira para a célula vizinha e alterar a permutação de todo o vetor. A permutação também muda os índices de destino das atômicas do backward. D3 desliga a reordenação.

Um inventário dos 18 arquivos de *shader* do commit-base encontrou 33 sítios de adição atômica em `float32`: 9 em cada uma das três implementações do backward e 6 na reordenação Morton. O inventário também leu como determinístico, dada a mesma entrada, o *radix sort*, que usa atômicos apenas inteiros e desempata pelo índice anterior. O mesmo vale para a compactação da poda, para o acréscimo de gaussianas na densificação e para o gerador de números aleatórios da GPU, baseado em contador. Esse inventário é inferência por leitura de código.

### 4.5.2 Degrau D4: acumulação em ponto fixo com atômicos inteiros

O backward `per_splat` acumula, para cada gaussiana, um termo por *tile* de 16 × 16 pixels que ela toca. Os termos de um *tile* são somados em registrador numa ordem fixada pelo laço, de modo que a única soma em ordem indeterminada é a combinação final entre *tiles*, feita por `InterlockedAddF32`. São nove componentes por gaussiana: dois de posição projetada (`xy`), três da cônica (a inversa da covariância 2D), um de opacidade e três de cor (`rgb`).

D4 substitui essa adição pela transformação das Equações (3) e (4) da seção 2.4, aplicada a cada termo $t$ calculado em `float32`:

$$
q = \mathrm{int}\big(\mathrm{round}(\mathrm{clamp}(t \cdot 2^{s}, -L, L))\big), \qquad L = 2\,147\,483\,520
\tag{8}
$$

seguida de `InterlockedAdd` inteiro de 32 bits quando $q \neq 0$; os consumidores do gradiente desquantizam o acumulado por $\hat{g} = 2^{-s} \cdot \mathrm{float}(q_{\text{acc}})$. $L$ é o maior `float32` abaixo de $2^{31}$.

A especificação SPIR-V define `OpAtomicIAdd` como a obtenção de um novo valor "*by integer addition of Original Value and Value*" e, para `OpIAdd`, que "*the resulting value equals the low-order N bits of the correct result R*" (Khronos Group, 2026a, seções 3.3.18 e 3.3.13). Compostas, as cláusulas dão adição módulo $2^{32}$, associativa e comutativa: com o mesmo multiconjunto de termos quantizados, o acumulado independe da ordem das invocações, qualquer que seja a escala e mesmo com estouro. A especificação Vulkan não acrescenta restrições ao `OpAtomicIAdd` de 32 bits em *storage buffer*: não exige recurso opcional, não torna o estouro indefinido e deixa o valor da operação a cargo do SPIR-V (Khronos Group, 2026b). Os nove `OpAtomicIAdd` do `rasterize_backward_1.spv` de D4 e de D4b usam escopo `Device`, condição para que as adições de *workgroups* diferentes ao mesmo endereço sejam atômicas entre si.

A mesma especificação torna obrigatórios o `round` e o `clamp`: sem `round`, `OpConvertFToS` arredonda em direção a zero e enviesa a média acumulada que alimenta a densificação; sem `clamp`, converter um termo fora da faixa é comportamento indefinido (Khronos Group, 2026a, seção 3.3.11). O `clamp` por termo preserva a independência de ordem; saturar o acumulador a destruiria, e isso foi proibido no adendo (desvio DV-4, Apêndice A).

As escalas $s$ foram fixadas pela regra $s = \lfloor \log_2(2^{30}/m) \rfloor$, em que $m$ é o máximo observado do gradiente acumulado de cada componente numa medição em D3 com três repetições e 16 passos amostrados por repetição (seção 4.10.1). A Tabela 3 traz os valores, junto com os de D4b.

Tabela 3 – Escalas de ponto fixo por componente em D4 e D4b

| Componente | Máximo observado (16 amostras × 3) | $s$ em D4 | $s$ em D4b | Limite por termo em D4b |
|---|---|---|---|---|
| `xy` (2 componentes) | 4,703·10⁻⁵ e 5,508·10⁻⁵ | 44 | 44 | $L$ |
| cônica 0 e 1 | 3,702·10³ e 3,600·10³ | 18 | 30 | $2^{18} - 1$ |
| cônica 2 | 9,067·10² | 20 | 30 | $2^{18} - 1$ |
| opacidade | 4,482·10⁻² | 34 | 34 | $L$ |
| `rgb` (3 componentes) | 6,326·10⁻³; 5,635·10⁻³; 3,679·10⁻³ | 37; 37; 38 | 37; 37; 38 | $L$ |

Fonte: elaborado pelo autor (2026), a partir do pré-registro, §11.2 e §11.12.3.

A amostragem esparsa subestimou o máximo da cônica em cerca de três ordens de grandeza e o da opacidade em cerca de seis vezes; com essas escalas, D4 zerou a maior parte do gradiente de cônica e estourou o acumulador numa fração dos passos. A correção da folga declarada no adendo foi registrada em entrada datada (§11.12.2); as consequências estão nas seções 5.5 e 5.6.

Os `.spv` de D4 foram gerados pelo `slangc` 2026.2.1; o teste T0 recompilou as fontes inalteradas de D3 nos 41 *jobs* Slang e obteve binários idênticos byte a byte aos versionados, de modo que D4 difere de D3 apenas nas fontes alteradas. Mantidas as opções de compilação originais, o tratamento de números desnormalizados segue, nos seis degraus, o modo padrão do Slang, documentado como "*implementation defined*" (Shader-Slang, 2026, opção `-denorm-mode-fp32`). As verificações V1 a V4 conferiram a árvore limpa, os arquivos alterados e o perfil de instruções, com nove `OpAtomicIAdd` e nenhum `OpAtomicFAddEXT` (material suplementar S2).

D4 converte apenas a implementação `per_splat`. A conversão basta porque D2, cumulativo, fixa essa implementação; se D2 fosse removido, D4 ficaria incompleto. Também por isso a extensão `VK_EXT_shader_atomic_float` continua exigida pelo VkSplat: as outras implementações do backward e a reordenação Morton ainda a usam.

### 4.5.3 Degrau D4b: escala da cônica pelo regime, com limite por termo

D4b foi acrescentado depois da série D4 para separar o efeito da acumulação inteira do efeito de zerar o gradiente de cônica. Ele mantém a acumulação inteira e as escalas de `xy`, opacidade e `rgb` de D4, e muda apenas os três componentes da cônica: escala $s = 30$ e `clamp` por termo em $\pm L_c$, com $L_c = 2^{18} - 1 = 262\,143$.

A escala saiu de uma regra decidida antes do cálculo. A regra considera os valores acumulados não nulos no regime, entre os passos 3.051 e 30.000, somando as três repetições da medição densa. Nesse conjunto, $s$ é o maior inteiro para o qual a fração de valores com $|g| \geq 2^{18-s}$ (um indicador aproximado de saturação) não passa de $10^{-3}$. A regra dá $s = 30$ nos três componentes, e dá o mesmo valor com o regime definido a partir do passo 5.000 e em cada repetição isolada.

O limite por termo elimina por construção o estouro do acumulador de cônica. Esse acumulador recebe um termo por *tile* tocado, e a grade tem 82 × 53 = 4.346 *tiles*. O adendo garante a ausência de estouro para grades de até $2^{13} = 8.192$ *tiles*, pois $8.192 \times 262.143 = 2.147.475.456 < 2^{31} - 1$.

As verificações V0 a V5 conferiram, entre outros itens, os arquivos alterados, o perfil de instruções e as constantes embutidas nos binários (material suplementar S2).

## 4.6 Procedimento de execução e critérios de invalidação

Como o módulo compilado não é versionado, cada série é orquestrada por um script que confere a árvore limpa, faz o checkout da tag e recompila o módulo incondicionalmente. O orquestrador aborta a série se o log não indicar o dispositivo 0, se a GPU esperada não for viável ou se houver menção a caminho emulado. Pelo pré-registro (§9), a série também fica invalidada se um parâmetro mudar no meio dela, se a árvore estiver suja, se outro dispositivo for usado ou se houver descarte injustificado de execuções.

As séries D0 a D3 foram executadas em blocos intercalados de 10 execuções por degrau, para que fatores que variam no tempo não se confundam com o efeito do degrau. A ordem dos degraus não estava pré-registrada. O segundo bloco de D3 ficou pendente e foi executado onze dias depois dos demais, sob outro kernel Linux (seção 4.4), de modo que a proteção do intercalamento não valeu para esse bloco. D4, D4b, H3b e o placebo foram executados depois, cada um em série única.

Quatro execuções completas feitas antes de o harness estar validado não são dados e foram declaradas como descartadas. Nenhuma execução das séries medidas foi descartada, e nenhum valor extremo foi removido. Ao todo há 153 execuções medidas: 30 em cada degrau de D0 a D3, 10 em D4, 10 em D4b, 10 em H3b e 3 no placebo.

## 4.7 Grandezas medidas

As grandezas primárias, fixadas no pré-registro (§4), são PSNR, SSIM, LPIPS-VGG e LPIPS-Alex, em precisão total, tal como gravadas na avaliação, e o número final de gaussianas. As secundárias são o hash SHA-256 do `splat.ply`, as diferenças por parâmetro entre execuções, o tempo de treino e o tempo por estágio. O próprio VkSplat registra esses tempos com *timestamp queries* do Vulkan. Também são secundárias as contagens do escalonador e a sequência dos 144 eventos de densificação, que permite localizar onde as trajetórias se separam. Os 144 eventos ocorrem nos passos 600, 700, …, 14.900.

O hash do `splat.ply` mede identidade bit a bit do modelo final. Os registros do arquivo seguem a ordem do *buffer* da GPU, de modo que hashes distintos não implicam, por si sós, modelos distintos: uma permutação das mesmas gaussianas também mudaria o hash. Essa possibilidade é examinada pelo diagnóstico pareado (seção 4.10.4).

## 4.8 Plano estatístico

### 4.8.1 Descritivas e intervalo da mediana

O plano é não paramétrico por decisão a priori: Hoefler e Belli (2015, p. 5) registram que as 30 a 40 amostras indicadas em alguns livros-texto não bastam para supor normalidade sem diagnóstico (Regra 6). Os autores também justificam essa cautela pela assimetria típica das medições de desempenho; esse argumento não é usado aqui, porque o PSNR mede qualidade de imagem.

Para cada série são reportados mediana, primeiro e terceiro quartis, mínimo, máximo, amplitude, intervalo interquartil (IQR) e desvio absoluto mediano (MAD). O intervalo de confiança de 95% da mediana segue a fórmula de ranks de Le Boudec (2011 apud Hoefler; Belli, 2015), dada na Equação (5). A normalidade foi verificada por Shapiro-Wilk e gráficos Q-Q apenas para documentar a checagem (Apêndice B).

### 4.8.2 Comparação de dispersão entre degraus

O plano original (§5) comparava degraus por intervalos da mediana não sobrepostos e pelo teste de Kruskal-Wallis. Os dois testam localização, enquanto as hipóteses H3.x afirmam redução de dispersão; o plano era incapaz, em princípio, de estabelecer o que o trabalho afirma. O erro foi corrigido por desvio declarado (§5.2), que fixou o procedimento abaixo:

a) teste de homogeneidade de escala de Fligner-Killeen (Fligner; Killeen, 1976), não paramétrico, par a par;

b) intervalo de confiança de 95% bootstrap percentílico (Efron; Tibshirani, 1993) para a razão de IQRs entre o degrau e o anterior (Equação (7)), com 10.000 reamostragens e semente `20260909`;

c) critério conjuntivo: a redução é sustentada se o teste rejeitar a homogeneidade ao nível α = 0,05 e se o limite superior do intervalo ficar abaixo de 1.

O desvio é mais fraco que um pré-registro limpo. Primeiro, foi especificado depois de vistas as descritivas de dispersão, quando a direção esperada do efeito já era conhecida. Segundo, o histórico do `git` o situa em 2026-09-20 (commit `aa79cf9`), mas o cabeçalho traz a data de 2026-09-09. Terceiro, a ausência de testes de escala anteriores é declaração do autor. O histórico não a verifica: só comprova que o commit antecede os dados de D3 com N=20.

Os testes foram calculados em Python com SciPy (Virtanen et al., 2020); a ordem dos geradores pseudoaleatórios está fixada nos scripts de análise, reexecutados em 2026-10-18 com NumPy 1.26.4 e SciPy 1.13.1.

### 4.8.3 Estatística de H2 e limiar de relevância

A estatística de H2, fixada a priori, é a fração dos pares de execuções de D0 cuja diferença de PSNR é de pelo menos 0,10 dB (Equação (6)). A amplitude foi descartada como estatística de teste porque cresce com N e não admite limiar fixo; a fração de pares não depende de N em valor esperado (seção 2.6).

O limiar de 0,10 dB saiu de um levantamento anterior ao pré-registro (capítulo 1). O levantamento reuniu as diferenças que trabalhos de sistemas sobre 3DGS no Mip-NeRF 360 apresentam como resultado. A gsplat declara paridade com 29,00 dB contra 28,95 dB e ganhos de 0,03, 0,11 e 0,18 dB em seus recursos (Ye et al., 2024, Tabelas 1 e 2). O Mip-Splatting apresenta 27,79 dB contra 27,70 dB do 3DGS (Yu et al., 2023, Tabela 4). Esses valores são médias sobre as cenas do conjunto, enquanto este trabalho mede uma única cena; a comparação é de ordem de grandeza.

### 4.8.4 Regra de parada

O pré-registro (§5.1) fixou $N_{\min} = 10$, reavaliação a cada 10 execuções, $N_{\max} = 50$ por degrau e largura-alvo de 0,02 dB para o intervalo de 95% da mediana de PSNR. A regra não foi seguida em duas séries, e isso só foi identificado na auditoria feita para esta redação (seção 4.11).

## 4.9 Hipóteses e critérios de refutação

O Quadro 5 reúne as hipóteses, os critérios e o estatuto de cada um. As formulações vinculantes estão no pré-registro (§6, §11.8, §11.12.6 e §11.14.5).

Quadro 5 – Hipóteses, critérios de decisão e estatuto

| Hipótese | Afirmação | Critério | Estatuto |
|---|---|---|---|
| H1 | Execuções idênticas produzem modelos distintos | refutada se, em D0, os N `splat.ply` tiverem hash idêntico e PSNR idêntico | pré-registrada (§6) |
| H2 | A dispersão é metodologicamente relevante | sustentada se a fração de pares de D0 com \|ΔPSNR\| ≥ 0,10 dB for ≥ 5% | pré-registrada (§6) |
| H3.1 | D1 reduz a dispersão em relação a D0 | critério conjuntivo da seção 4.8.2 | pré-registrada; teste por desvio declarado (§5.2) |
| H3.2 | D2 reduz a dispersão em relação a D1 | idem | idem |
| H3.3 | D3 reduz a dispersão em relação a D2 | idem | idem |
| H3.4 | D4 elimina a dispersão | sustentada se os N `splat.ply` de D4 tiverem hash idêntico | pré-registrada (§6, §11.8) |
| H3.4b | D4b elimina a dispersão | idem, para D4b; expectativa declarada de refutação | pré-registrada (§11.12.6) |
| QD4b | D4b recupera a qualidade de D3 | \|mediana de PSNR de D4b − mediana de D3\| < 0,10 dB | pré-registrada (§11.12.6) |
| H3b | Repetibilidade não implica estabilidade | refutada se a dispersão sob perturbação de 1 bit for "substancialmente menor" que a de D0, isto é, Fligner com p < 0,05 e limite superior do intervalo da razão de IQRs < 1 | pré-registrada (§6), operacionalizada em §11.14 (DV-11, DV-12); aplicada a D4b, declarado não bit a bit idêntico |

Fonte: elaborado pelo autor (2026), a partir do pré-registro, §6, §11.8, §11.12.6 e §11.14.5.

O pré-registro não fixa magnitude para H3.1 a H3.4, apenas o sinal e o critério de comparação. Ele declara antes da medição que um resultado nulo seria resultado: se a dispersão fosse pequena, a conclusão de que o treino é reprodutível dentro de certa faixa nessa configuração seria válida.

H4, a reprodução em RDNA 4 dos valores publicados do VkSplat, foi cortada em 2026-10-16 sem nenhuma execução. O pré-registro (§8) já registrava que a comparação exigiria corrigir a convenção do LPIPS-VGG e o formato das imagens. Os autores usaram imagens PNG geradas a partir das originais, em vez dos JPEG de `images_4`.

## 4.10 Testes complementares

Depois da escada vieram cinco testes, com estatuto diferente das hipóteses principais. Todas as execuções instrumentadas desses testes leem *buffers* da GPU entre estágios ou entre passos. A leitura não altera a aritmética, mas sincroniza a GPU e muda a temporização. Se a fonte residual de D4 depender de temporização, a instrumentação pode alterá-la ou suprimi-la. Essas execuções não fazem parte das séries medidas e não entram nos critérios de H3.4 e H3.4b.

### 4.10.1 Medição de gradientes e medição densa da cônica

A medição esparsa, prevista no pré-registro (§10.3) com os desvios DV-1 e DV-2, leu em D3 os *buffers* de gradiente depois de 16 passos de cada uma de três repetições; a medição densa da cônica é exploratória e posterior a D4.

A medição densa leu o *buffer* da cônica e da opacidade em 3.316 passos por repetição, com três repetições em D3. Os passos lidos são todos os de 0 a 99 e um a cada 10 até o fim. Entram também as janelas de 50 passos depois de cada *reset* de opacidade (3.000, 6.000, 9.000 e 12.000) e depois do fim da densificação, e o passo 29.999. Por componente, a medição gravou o máximo exato e um histograma do expoente em base 2, que permite avaliar qualquer escala depois. Com escala $s$, um valor acumulado vira zero se $|g| < 2^{-(s+1)}$ e estoura o acumulador se $|g| \geq 2^{31-s}$. As duas medições leem só o gradiente já acumulado por gaussiana.

### 4.10.2 Rastreamento da divergência em D4

O rastreamento, exploratório, gravou em duas execuções instrumentadas de D4 o hash BLAKE2b de *buffers* agrupados por estágio: 21 *buffers* em 481 passos amostrados e, depois, cinco em todos os passos.

### 4.10.3 Teste de estágios em estado fixo

O teste de estágios em estado fixo, exploratório, tem regra de leitura fixada antes de cada fase. Em sete pontos do treino (passos 1.050, 5.050, 10.050, 14.050, 16.050, 20.050 e 29.950), com os parâmetros congelados, o teste repete K vezes forward, cálculo do gradiente da perda e backward, e conta os hashes distintos de seis *buffers*. Nenhuma dessas chamadas altera parâmetros ou momentos do otimizador. A fase 1 usou K = 20 em D3 e D4; D3 funciona como controle positivo, porque seu backward usa atômicos de `float32`. A fase 2, em D4, repetiu os passos 16.050 e 29.950 com K = 3.406, valor calculado por uma regra fixada antes da fase 1 a partir de um orçamento de três horas e do custo medido por repetição. Uma terceira execução, de captura, repetiu o passo 16.050 com K = 10.000, guardando a referência e relendo o *buffer* sempre que um hash divergisse, para separar erro de cálculo de erro de leitura.

Pela regra de leitura, mais de um hash distinto num *buffer* é evidência direta de não-determinismo daquele estágio a partir de entradas idênticas. Hash único em K repetições não refuta um evento raro; reporta-se o limite superior de 95% da taxa por repetição, $1 - 0{,}05^{1/K}$, que supõe repetições independentes e taxa constante. O binding Python recebeu dois métodos auxiliares, sem alteração de *shaders*.

### 4.10.4 Diagnóstico pareado dos modelos

O diagnóstico pareado, exploratório, operacionaliza uma grandeza secundária do §4 e decide entre permutação e diferença de valor. Em D3, D4 e D4b, ele compara os `splat.ply` de uma execução de referência com os das outras nove. Em D3, foram usadas as execuções `run020` a `run029`, que têm o mesmo kernel Linux e a mesma `libc6` de D4 e D4b (seção 4.4). O pareamento das gaussianas usa o índice e o vizinho mais próximo mútuo na posição. O diagnóstico mede a fração de valores diferentes por tipo de parâmetro e as distâncias (material suplementar S4).

### 4.10.5 H3b e controle placebo

H3b, pré-registrada (§6, §11.14), perturba a condição inicial de D4b; o controle placebo foi acrescentado depois do resultado (§11.15). O executor inverte o bit menos significativo da mantissa da coordenada x da posição de uma gaussiana inicial, imediatamente antes do passo 0, em cada uma das 10 execuções. A inversão leva o valor ao vizinho a uma unidade na última casa (ULP, do inglês *unit in the last place*). A gaussiana é a k-ésima válida da permutação `default_rng(20261016).permutation(138766)`; assim, as 10 execuções perturbam 10 gaussianas distintas. O executor relê o *buffer* e aborta se mais de um valor de 32 bits tiver mudado. Ele também grava o hash das posições antes da perturbação, que deve ser o mesmo nas 10 execuções. O fork não é modificado; a injeção usa o *setter* do binding Python.

A configuração-base é D4b; o §6 previa D4 (desvio DV-11). Em D4, a forma da maior parte das gaussianas parece não ser atualizada, o que o diagnóstico pareado corrobora sem demonstrar (seção 5.9), e a estabilidade medida seria a de outro objeto. O §6 foi escrito quando se esperava um degrau bit a bit repetível, e nenhum o foi. O adendo declara que D4b não é bit a bit idêntico; por isso, a dispersão de cada execução de H3b contém a resposta à perturbação mais o resíduo de D4b (§11.14). O critério primário compara H3b com D0 pelo procedimento da seção 4.8.2 (desvio DV-12). O secundário testa se H3b tem mais dispersão que D4b (Fligner com p < 0,05 e limite inferior do intervalo da razão de IQRs > 1). Esse teste separa a resposta à perturbação daquele resíduo. Pela redação do §6, H3b é sustentada por omissão quando não se demonstra dispersão menor. Com N = 10 contra N = 30, isso pode refletir falta de poder, e o critério secundário existe também para distinguir os dois casos.

H3b difere de D4b em duas coisas: o bit invertido e a regravação de todo o *buffer* de posições pelo *setter*, feita por outro executor. O placebo testa a explicação que enfraqueceria H3b: executa o mesmo caminho, sem inverter bit nenhum, em três execuções. A leitura foi fixada antes de rodar: o *setter* é inócuo se as três terminarem com o número de gaussianas de D4b e com a sequência de densificação idêntica à de D4b, que é única nas 10 execuções. Os hashes não servem a esse teste, porque as execuções de D4b já os têm distintos.

## 4.11 Desvios do pré-registro

O Apêndice A lista todos os desvios, declarados ou identificados nesta redação, e as correções datadas. Alguns desses desvios enfraquecem afirmações deste trabalho. As séries de D0 a D3 pararam em N = 30 (R-1), contra o §5.1, o que afeta H2 e H3.1 a H3.3. A série D4 parou em N = 10 (R-2), também contra o §5.1, o que reduz o poder da comparação D3 → D4. O teste de comparação de dispersão (§5.2) foi especificado depois de vistas as descritivas. Os parâmetros de D4, D4b e H3b foram fixados depois de vistas as séries anteriores. Por fim, o controle placebo de H3b foi acrescentado depois do resultado.
