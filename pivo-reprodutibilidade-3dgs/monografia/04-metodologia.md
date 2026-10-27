# 4 METODOLOGIA

Este capítulo descreve o experimento com detalhe suficiente para que um terceiro o repita e avalie a validade das conclusões. Ele segue a ordem em que as decisões foram tomadas e separa, em cada ponto, o que estava fixado antes dos dados do que foi decidido depois de observá-los.

## 4.1 Delineamento e estatuto das afirmações

O trabalho é um estudo experimental de uma única configuração de treino (uma cena, um conjunto de hiperparâmetros, uma máquina), organizado como uma escada de ablação cumulativa. Cada degrau remove uma fonte de não-determinismo identificada no código e é medido como uma série independente de execuções nominalmente idênticas. A pergunta não é se um degrau melhora a qualidade, e sim se ele reduz a dispersão entre execuções e a que custo.

Toda afirmação dos capítulos de resultados e discussão recebe um de três estatutos:

a) pré-registrada: hipótese, estatística e critério de decisão fixados em commit antes da série que os avalia;

b) exploratória: análise definida depois de observar algum dado, ainda que a regra de leitura tenha sido fixada antes da execução específica que a alimenta;

c) inferência: conclusão que não decorre diretamente de um teste, mas de leitura de código, de especificação ou de combinação de resultados.

Quando a ordem real dos eventos enfraquece uma afirmação, essa ordem é declarada no ponto em que a afirmação é feita. A escolha segue a recomendação de Hoefler e Belli (2015) de documentar o suficiente para que o leitor avalie por conta própria a certeza dos resultados.

Os documentos de trabalho citados por seção neste capítulo (o pré-registro, `pre-registro.md`, e o caderno de campo, `experimentos/caderno-de-campo.md`) estão no repositório do trabalho, junto com os dados e os scripts de análise. O repositório é privado na data de redação [CONFIRMAR: disponibilização pública do repositório do trabalho e do fork, ou depósito de cópia datada, para que a anterioridade do pré-registro seja verificável pela banca].

## 4.2 Pré-registro em estágios

O protocolo foi pré-registrado em commit, em estágios, cada um antes das execuções que governa. A Tabela 1 resume a cronologia, verificável pelo histórico do `git`.

Tabela 1 – Cronologia do pré-registro e das séries medidas

| Documento ou evento | Commit | Data e hora (UTC−3) | Relação com os dados |
|---|---|---|---|
| Estágio 1: protocolo de D0 a D3 (§1–§9) | `f02183b` | 2026-09-08 21:57 | antes da primeira execução medida (D0, 22:52 do mesmo dia) |
| Desvio do teste entre degraus (§5.2) | `aa79cf9` | 2026-09-20 22:46 | depois das descritivas de D0–D3 com N=10 e de D0–D2 com N=20; antes de existirem os dados de D3 com N=20 (o segundo bloco de D3 começou às 22:42 e terminou às 01:15 do dia seguinte) |
| Adendo de D4 (§11.1–§11.9) | `02722af` | 2026-09-25 17:57 | antes do teste T0 (3 min 37 s depois) e da série D4 |
| Resultado de T0 e vinculação (§11.10) | `6bc589d` | 2026-09-30 19:03 | antes do commit de D4 no fork (19:09) e da série D4 |
| SHA de D4 e verificações V1–V4 (§11.11) | `b8b766d` | 2026-10-01 07:29 | depois da série D4, executada na noite de 2026-09-30; o commit e a tag de D4 já estavam no remoto antes dela |
| Adendo de D4b (§11.12) | `5a3b4a7` | 2026-10-15 19:34 | antes do commit de D4b (9 min 15 s depois) e da série |
| SHA de D4b e verificações V0–V5 (§11.13) | `5957879` | 2026-10-15 19:49 | 63 s antes do início da série D4b |
| Adendo de H3b (§11.14) | `8787bde` | 2026-10-16 11:02 | 17 min antes do início da série H3b |
| Controle placebo de H3b (§11.15) | `c138f67` | 2026-10-16 15:36 | depois do resultado de H3b; antes da série placebo |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` (§1, §5.2, §11.10–§11.15) e do caderno de campo (entradas de 2026-09-08 a 2026-10-18).

Uma versão anterior do pré-registro atribuía o estágio 1 ao commit `879dc87`, de 2026-09-04. A atribuição estava errada: aquele commit contém apenas o orquestrador de execução. A correção foi registrada no próprio documento (§1) em 2026-09-08 e não afeta a anterioridade, porque nenhuma execução medida ocorreu antes de `f02183b`. As execuções de bring-up de 2026-09-01 e as de validação do harness de 2026-09-08 foram declaradas como tais e descartadas (seção 4.6).

## 4.3 Objeto experimental

O código de treino é o VkSplat (Chen; Ibrahim; Liu, 2026), implementação do treino de *3D Gaussian Splatting* (3DGS) inteiramente em *compute shaders* Vulkan, distribuída sob a licença Apache-2.0. O trabalho usa um fork próprio (`github.com/fabio-gabriel/vksplatTCC`, ramo `tcc-base`) a partir do commit `b3ad2b0` do repositório original. Os *shaders* são escritos em Slang e versionados já compilados para SPIR-V; o módulo Python é compilado localmente. O README do commit-base lista como configurações testadas GPUs NVIDIA e Intel e a AMD Radeon RX 7800 XT, de arquitetura RDNA 3; a arquitetura RDNA 4, usada neste trabalho, não consta da lista (Vksplat, 2026).

A cena é `garden`, do conjunto Mip-NeRF 360 (Barron et al., 2022), na resolução `images_4`, com as imagens em JPEG tal como distribuídas. São 185 imagens de 1297 × 840 pixels, das quais 161 entram no treino e 24 na validação (`eval_interval = 8`). A inicialização parte de 138.766 pontos da reconstrução COLMAP que acompanha o conjunto.

O treino usa `TrainerConfig`, isto é, a densificação adaptativa do 3DGS original (*adaptive density control*, ADC), com 30.000 passos e todos os demais hiperparâmetros no valor padrão. A escolha da ADC em vez da densificação MCMC (*Markov chain Monte Carlo*), a outra estratégia disponível no VkSplat, foi registrada antes da primeira série: na ADC, as decisões de duplicar, dividir e podar gaussianas são comparações de limiar sobre gradientes acumulados, de modo que uma diferença numérica mínima pode inverter uma decisão e alterar o número de primitivas. Isso cria um segundo canal de observação, discreto, além das métricas de imagem. A MCMC com limite de primitivas fixa a contagem final e suprime esse canal por construção.

O VkSplat não tem leitura de argumentos de linha de comando; a configuração é a classe `TrainerConfig`, com caminhos codificados para a máquina dos autores. Por isso o fork acrescenta um executor, `tcc_runner.py`, que importa o módulo, fixa o dispositivo de treino em `TRAIN_DEVICE = 0`, ajusta os caminhos e grava, em cada execução, um `env.json` com o commit, o estado da árvore de trabalho, o kernel e a versão do Python. O commit de D0 contém apenas esse executor e um script auxiliar, sem alteração do comportamento do treino.

A avaliação é a do próprio VkSplat: PSNR, SSIM (Wang et al., 2004) e duas variantes de LPIPS (Zhang et al., 2018), calculadas pela biblioteca `torchmetrics` no processador central (CPU) sobre as 24 imagens de validação. As duas variantes de LPIPS não estão sob a mesma convenção. O LPIPS-VGG é calculado com `normalize=False` sobre imagens em [0, 1], quando a biblioteca espera [−1, 1]; o LPIPS-Alex usa `normalize=True`, a convenção pretendida. As duas são reportadas com a convenção declarada, e nenhuma é comparada a valores de terceiros.

## 4.4 Ambiente de execução

A Tabela 2 descreve o ambiente. Todas as 153 execuções das séries medidas registraram o mesmo dispositivo, `AMD Radeon RX 9070 XT (RADV GFX1201)`, nome que o RADV, driver Vulkan de código aberto do projeto Mesa, atribui à placa, com adição atômica em `float32` nativa e sem acionar os caminhos de emulação do VkSplat.

Tabela 2 – Ambiente de execução

| Item | Valor |
|---|---|
| Máquina | `fabio-desktop`; AMD Ryzen 7 5700X (8 núcleos, 16 *threads*); 15 GiB de RAM |
| GPU | AMD Radeon RX 9070 XT, arquitetura RDNA 4 (`gfx1201`), 16 GB |
| Sistema operacional | Ubuntu 24.04.4 LTS; kernel `7.0.0-30-generic` ou `7.0.0-31-generic` (HWE), conforme o estrato |
| Driver Vulkan | RADV, Mesa 25.2.8 (`mesa-vulkan-drivers` 25.2.8-0ubuntu0.24.04.2), compilador de *shaders* ACO; `RADV_DEBUG` não definido |
| Vulkan | *loader* de instância 1.3.275; versão da interface de programação (API) Vulkan do dispositivo 1.4.318 |
| Subgrupos | tamanho nativo 64; o VkSplat exige 32, obtido por `VK_EXT_subgroup_size_control` |
| Atômicos de ponto flutuante | `shaderBufferFloat32AtomicAdd` nativo; `USE_EMULATED_F32_ATOMIC` não acionado |
| Python e avaliação | Python 3.12.3 em ambiente virtual; PyTorch para CPU, usado só na avaliação |
| Compilador Slang (D4, D4b) | `slangc` 2026.2.1, pacote `slang-2026.2.1-linux-x86_64.tar.gz` (SHA-256 `c2a05fa8…dafe1927`) |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §2, dos `env.json`, `train.json` e `ambiente.json` das execuções e do caderno de campo (2026-08-25, 2026-09-01 e 2026-09-24).

Três aspectos do ambiente não são controláveis e foram declarados como tal no pré-registro (§2): a carga de fundo da máquina, a temperatura e os estados de energia da GPU. Eles afetam as latências e, por meio delas, o escalonador de *kernels* de D0 e D1 (seção 4.5.1).

O ambiente de software não ficou constante durante as séries D0 a D3. A atualização automática do Ubuntu instalou um kernel novo em 2026-09-09 e atualizou a `libc6` e o Python em 2026-09-21. O histórico de pacotes mostra que nenhum pacote do Mesa, do *loader* Vulkan ou da `libdrm` mudou na janela experimental, de modo que o driver foi o mesmo em todas as execuções. As atualizações automáticas foram desativadas em 2026-09-21; as séries posteriores correram com o ambiente congelado, e o orquestrador passou a gravar um `ambiente.json` por execução, com a versão do kernel, dos pacotes gráficos, da `libc6`, do Python e o identificador do boot. A consequência é a existência de cinco estratos de ambiente, identificados por execução no Apêndice B. D0, D1 e D2 têm dois estratos (20 e 10 execuções); D3 tem três (10, 10 e 10), porque seu segundo bloco foi executado onze dias depois dos demais. D4, D4b, H3b e o placebo correram cada um em um único boot com o ambiente congelado.

## 4.5 Escada de ablação

Duas auditorias de código do commit `b3ad2b0` identificaram quatro fontes de não-determinismo no treino, e a escada remove uma por degrau. As intervenções são cumulativas: cada degrau contém todas as anteriores. O Quadro 3 resume a escada, com os commits do fork.

Quadro 3 – Escada de ablação

| Degrau | Intervenção | Fonte de não-determinismo eliminada | Commit |
|---|---|---|---|
| D0 | nenhuma (código distribuído mais o executor) | nenhuma; todas as fontes ativas | `3a5c0d9` |
| D1 | semear o embaralhamento das imagens (`random.seed(step)` em `simple_trainer.py`) | ordem de visitação das imagens de treino | `4cb921a` |
| D2 | `RASTERIZE_BACKWARD_USE_SCHEDULING 0` em `src/config.h` | escolha do *kernel* de backward por latência medida | `b395759` |
| D3 | desligar as duas chamadas a `executeMortonSorting` em `src/gs_trainer.cpp` | reordenação Morton periódica (6 atômicos `float32` e a permutação resultante) | `d222c47` |
| D4 | acumulação em ponto fixo com atômicos inteiros nos 9 sítios do backward `per_splat` | acumulação `float32` não-associativa no backward da rasterização | `2256085` |
| D4b | como D4, com outra escala e limite por termo só nos 3 componentes da cônica | idem a D4; reduz o confundidor de quantização da cônica | `8942107` |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §3.1, §11.11 e §11.13.

### 4.5.1 Degraus D0 a D3

Em D0 o script de treino embaralha a ordem das imagens com o gerador do Python sem semente, enquanto o lado da GPU é sempre semeado com o valor 42 no código C++. A linha que semearia o embaralhamento existe, comentada; D1 a ativa. Como a ordem das imagens altera o conteúdo de cada gradiente, e não só a ordem das somas, essa fonte precede todas as outras.

Em AMD, o VkSplat escolhe entre implementações do backward da rasterização por amostragem de Thompson guiada pela latência medida de cada uma. Duas delas são sorteadas: `PerSplat` e `Tensor_0_8_8`. Elas não são numericamente equivalentes, porque agrupam os termos de forma diferente antes da acumulação e uma delas é compilada com outra formulação. Numa execução completa, o escalonador escolheu `Tensor_0_8_8` em 534 a 537 dos 30.000 passos (cerca de 1,8%) nas 60 execuções de D0 e D1. D2 desliga o escalonamento e fixa a implementação `PerSplat`; as contagens passam a zero em todos os degraus seguintes.

A terceira fonte foi encontrada numa auditoria de 2026-09-02, antes do pré-registro. A cada 100 passos o VkSplat reordena as gaussianas pela chave de Morton das posições, para melhorar a coalescência de acesso à memória. A fase que calcula a média e a variância das posições usa seis adições atômicas em `float32` entre grupos de trabalho. A chave é obtida quantizando a posição normalizada em 10 bits por eixo, uma função degrau: uma diferença no último bit da média pode mover uma gaussiana próxima de fronteira para a célula vizinha e alterar a permutação de todo o vetor. A permutação também muda os índices de destino das atômicas do backward. D3 desliga a reordenação.

Um inventário dos 18 arquivos de *shader* do commit-base encontrou 33 sítios de adição atômica em `float32`: 9 em cada uma das três implementações do backward e 6 na reordenação Morton. Foram lidos como determinísticos, dada a mesma entrada, o *radix sort* (atômicos apenas inteiros e desempate pelo índice anterior), a compactação da poda, o acréscimo de gaussianas na densificação e o gerador de números aleatórios da GPU, baseado em contador. Esse inventário é inferência por leitura de código.

### 4.5.2 Degrau D4: acumulação em ponto fixo com atômicos inteiros

O backward `per_splat` acumula, para cada gaussiana, um termo por *tile* de 16 × 16 pixels que ela toca. Os termos de um *tile* são somados em registrador numa ordem fixada pelo laço, de modo que a única soma em ordem indeterminada é a combinação final entre *tiles*, feita por `InterlockedAddF32`. São nove componentes por gaussiana: dois de posição projetada (`xy`), três da cônica (a inversa da covariância 2D), um de opacidade e três de cor (`rgb`).

D4 substitui essa adição pela transformação das Equações (4) e (5) da seção 2.4, aplicada a cada termo $t$ calculado em `float32`:

$$
q = \mathrm{int}\big(\mathrm{round}(\mathrm{clamp}(t \cdot 2^{s}, -L, L))\big), \qquad L = 2\,147\,483\,520
\tag{9}
$$

seguida de `InterlockedAdd` inteiro de 32 bits quando $q \neq 0$. Os consumidores do gradiente (o passo fundido de projeção e otimizador e a fase `UpdateState` da densificação) desquantizam o acumulado por $\hat{g} = 2^{-s} \cdot \mathrm{float}(q_{\text{acc}})$. $L$ é o maior `float32` abaixo de $2^{31}$. A mudança alcança quatro arquivos Slang e nenhum arquivo C++: os *buffers* têm 4 bytes por elemento nos dois tipos, e o zeramento por passo grava bytes nulos, que valem `0.0f` e o inteiro zero.

O fundamento do degrau é a semântica da adição inteira em SPIR-V. A especificação define `OpAtomicIAdd` como a obtenção de um novo valor "*by integer addition of Original Value and Value*" e define, para `OpIAdd`, que "*the resulting value equals the low-order N bits of the correct result R*" (Khronos Group, 2026, seções 3.3.18 e 3.3.13). A composição das duas cláusulas dá adição módulo $2^{32}$, que é associativa e comutativa. Logo, dado o mesmo multiconjunto de termos quantizados, o acumulado não depende da ordem das invocações, qualquer que seja a escala e mesmo que haja estouro. A conclusão vem da composição de duas cláusulas, e não de uma frase única; a especificação Vulkan, que pode acrescentar restrições, não foi conferida quanto a esse ponto.

Duas operações são obrigatórias por causa da mesma especificação. Sem `round`, a conversão `OpConvertFToS` arredonda em direção a zero, o que introduz viés sistemático na média acumulada que alimenta a densificação. Sem `clamp`, um termo fora da faixa produz comportamento indefinido: "*Behavior is undefined if Result Type is not wide enough to hold the converted value*" (Khronos Group, 2026, seção 3.3.11). O `clamp` é aplicado por termo, como função pura do termo, e preserva a independência de ordem; o que a destruiria seria saturar o acumulador, e isso foi proibido no adendo (desvio D-4, Apêndice A).

As escalas $s$ foram fixadas pela regra $s = \lfloor \log_2(2^{30}/m) \rfloor$, em que $m$ é o máximo observado do gradiente acumulado de cada componente numa medição em D3 com três repetições e 16 passos amostrados por repetição (seção 4.10.1). A Tabela 3 traz os valores, junto com os de D4b.

Tabela 3 – Escalas de ponto fixo por componente em D4 e D4b

| Componente | Máximo observado (16 amostras × 3) | $s$ em D4 | $s$ em D4b | Limite por termo em D4b |
|---|---|---|---|---|
| `xy` (2 componentes) | 4,703·10⁻⁵ e 5,508·10⁻⁵ | 44 | 44 | $L$ |
| cônica 0 e 1 | 3,702·10³ e 3,600·10³ | 18 | 30 | $2^{18} - 1$ |
| cônica 2 | 9,067·10² | 20 | 30 | $2^{18} - 1$ |
| opacidade | 4,482·10⁻² | 34 | 34 | $L$ |
| `rgb` (3 componentes) | 6,326·10⁻³; 5,635·10⁻³; 3,679·10⁻³ | 37; 37; 38 | 37; 37; 38 | $L$ |

Fonte: elaborado pelo autor (2026), a partir de `dados/gradientes/` e de `pre-registro.md` §11.2 e §11.12.3.

A amostragem esparsa subestimou o máximo da cônica em cerca de três ordens de grandeza e o da opacidade em cerca de seis vezes. A medição densa feita depois da série (seção 4.10.1) mostrou que, com essas escalas, D4 zerou a maior parte do gradiente de cônica e estourou o acumulador numa fração dos passos. A folga de 2,1 a 2,8 vezes sobre o máximo, declarada no adendo de D4, estava errada; a correção foi registrada em entrada datada (§11.12.2), sem editar o texto original. O estouro não afeta o critério de H3.4, porque a soma modular continua independente da ordem, mas afeta a qualidade de D4 e a sua leitura como intervenção limpa (seções 5.5 e 5.6).

Os `.spv` de D4 foram gerados pelo `slangc` 2026.2.1, e não pelo compilador desconhecido do repositório original, cujo cabeçalho registra versão zero. Para afastar o compilador como segundo fator, o teste T0 recompilou as fontes inalteradas de D3 nos 41 *jobs* Slang com as opções originais (`-O -fp-mode fast -line-directive-mode none`). Os 41 binários saíram idênticos byte a byte aos versionados, o que fixou o caminho A do adendo: D4 difere de D3 apenas nas fontes alteradas. As opções de compilação são as do repositório original também em D4 e D4b, de modo que o tratamento de números desnormalizados fica no modo padrão do Slang, documentado como "*implementation defined*" (Shader-Slang, 2026, opção `-denorm-mode-fp32`), igual nos seis degraus. As verificações V1 a V4 antes da série conferiram a árvore limpa, o conjunto exato de arquivos alterados em relação a D3 (três `.slang`, um arquivo novo e três `.spv`) e o perfil de instruções: nove `OpAtomicIAdd`, nenhum `OpAtomicFAddEXT`, e nove instruções de arredondamento, de `clamp` e de conversão a mais no produtor (Apêndice D).

D4 converte apenas a implementação `per_splat`. A conversão basta porque D2, cumulativo, fixa essa implementação; se D2 fosse removido, D4 ficaria incompleto. Também por isso a extensão `VK_EXT_shader_atomic_float` continua exigida pelo VkSplat: as outras implementações do backward e a reordenação Morton ainda a usam.

### 4.5.3 Degrau D4b: escala da cônica pelo regime, com limite por termo

D4b foi acrescentado depois da série D4 para separar o efeito da acumulação inteira do efeito de zerar o gradiente de cônica. Ele mantém a acumulação inteira e as escalas de `xy`, opacidade e `rgb` de D4, e muda apenas os três componentes da cônica: escala $s = 30$ e `clamp` por termo em $\pm L_c$, com $L_c = 2^{18} - 1 = 262\,143$.

A escala saiu de uma regra decidida antes do cálculo: $s$ é o maior inteiro para o qual a fração de valores acumulados não nulos com $|g| \geq 2^{18-s}$ (um indicador aproximado de saturação) não passa de $10^{-3}$ no regime, entre os passos 3.051 e 30.000, somando as três repetições da medição densa. A regra dá $s = 30$ nos três componentes, e dá o mesmo valor com o regime definido a partir do passo 5.000 e em cada repetição isolada.

O limite por termo elimina o estouro do acumulador de cônica por construção; os outros componentes mantêm os limites de D4. No backward `per_splat`, o acumulador de uma gaussiana recebe exatamente um termo por *tile* tocado, e o número de *tiles* não passa do tamanho da grade. Para as 185 imagens de 1297 × 840 pixels, a grade tem 82 × 53 = 4.346 *tiles*, e o adendo garante a ausência de estouro para grades de até $2^{13} = 8.192$ *tiles*: $8.192 \times 262.143 = 2.147.475.456 < 2^{31} - 1$. O valor $L/2^{13}$ não foi usado porque o arredondamento o leva a 262.144, e $2^{13} \times 262.144 = 2^{31}$ estouraria por uma unidade.

As verificações V0 a V5 conferiram a dimensão das imagens, o commit e a tag, o conjunto de arquivos alterados em relação a D4 (dois `.slang` e dois `.spv`, com o terceiro `.spv` idêntico a D4, como previsto), o perfil de instruções e as constantes de ponto flutuante embutidas nos binários (Apêndice D).

## 4.6 Procedimento de execução e critérios de invalidação

O módulo compilado do VkSplat não é versionado, de modo que trocar de degrau com `git checkout` não troca o binário. Executar uma série sem recompilar rodaria o código C++ de um degrau com o rótulo de outro, e nada no `env.json` denunciaria o erro. Para eliminar essa classe de falha, cada série é orquestrada por `run_degree.sh`, que confere a árvore limpa do fork, faz o checkout da tag, recompila o módulo incondicionalmente e só então executa as repetições.

O orquestrador aborta a série se o log de uma execução não indicar o dispositivo 0, se a GPU esperada não for enumerada como viável ou se aparecer qualquer menção a caminho emulado. Os logs do VkSplat contêm códigos de escape ANSI em torno do índice do dispositivo, e a extração é feita depois de removê-los. Pelo pré-registro (§9), também invalidam uma série a alteração de parâmetro no meio dela, a árvore de trabalho suja, o uso de outro dispositivo e o descarte de execuções sem justificativa.

As séries D0 a D3 foram executadas em blocos intercalados de 10 execuções por degrau, para que fatores que variam no tempo não se confundam com o efeito do degrau. A ordem dos degraus não estava pré-registrada. O segundo bloco de D3 ficou pendente e foi executado onze dias depois dos demais, sob outro kernel, de modo que a proteção do intercalamento não valeu para esse bloco. D4, D4b, H3b e o placebo foram executados depois, cada um em série única.

Quatro execuções completas feitas antes de o harness estar validado (uma em 2026-09-01 e três em 2026-09-08) não são dados e foram declaradas como descartadas. Nenhuma execução das séries medidas foi descartada, e nenhum valor extremo foi removido. Ao todo há 153 execuções medidas: 30 em cada degrau de D0 a D3, 10 em D4, 10 em D4b, 10 em H3b e 3 no placebo.

## 4.7 Grandezas medidas

As grandezas primárias, fixadas no pré-registro (§4), são PSNR, SSIM, LPIPS-VGG e LPIPS-Alex, em precisão total do `eval.json`, e o número final de gaussianas. As secundárias são o hash SHA-256 do `splat.ply`, as diferenças por parâmetro entre execuções, o tempo de treino e o tempo por estágio registrados pelo próprio VkSplat com *timestamp queries* do Vulkan, as contagens do escalonador e a sequência dos 144 eventos de densificação, que permite localizar onde as trajetórias se separam. Os 144 eventos ocorrem nos passos 600, 700, …, 14.900.

O hash do `splat.ply` mede identidade bit a bit do modelo final. Os registros do arquivo seguem a ordem do *buffer* da GPU, de modo que hashes distintos não implicam, por si sós, modelos distintos: uma permutação das mesmas gaussianas também mudaria o hash. Essa possibilidade é examinada pelo diagnóstico pareado (seção 4.10.4).

## 4.8 Plano estatístico

### 4.8.1 Descritivas e intervalo da mediana

O plano é não paramétrico por decisão a priori. Hoefler e Belli (2015, p. 5) registram que as 30 a 40 amostras indicadas em alguns livros-texto não bastam para supor normalidade, e recomendam não assumi-la sem diagnóstico (Regra 6). A justificativa que eles dão para a assimetria das medições de desempenho, a de que os efeitos de sistema aumentam o tempo de execução, não se transfere para a acumulação não-associativa, que não tem direção privilegiada a priori; o trabalho adota a regra sem herdar essa justificativa.

Para cada série são reportados mediana, primeiro e terceiro quartis, mínimo, máximo, amplitude, intervalo interquartil (IQR) e desvio absoluto mediano (MAD). O intervalo de confiança de 95% da mediana segue a fórmula de ranks de Le Boudec (2011 apud Hoefler; Belli, 2015), dada na Equação (6). A normalidade foi verificada por Shapiro-Wilk e gráficos Q-Q apenas para documentar a checagem (Apêndice C). Nenhum valor extremo foi removido.

### 4.8.2 Comparação de dispersão entre degraus

O plano original (§5) comparava degraus por intervalos da mediana não sobrepostos e pelo teste de Kruskal-Wallis. Os dois testam localização, enquanto as hipóteses H3.x afirmam redução de dispersão; o plano era incapaz, em princípio, de estabelecer o que o trabalho afirma. O erro foi corrigido por desvio declarado (§5.2), que fixou o procedimento abaixo:

a) teste de homogeneidade de escala de Fligner-Killeen (Fligner; Killeen, 1976), não paramétrico, par a par;

b) intervalo de confiança de 95% bootstrap percentílico para a razão de IQRs entre o degrau e o anterior (Equação (8)), com 10.000 reamostragens e semente `20260909`;

c) critério conjuntivo: a redução é sustentada se o teste rejeitar a homogeneidade ao nível α = 0,05 e se o limite superior do intervalo ficar abaixo de 1.

O desvio é mais fraco do que um pré-registro limpo, por três razões. Ele foi especificado depois de observadas as descritivas de dispersão de D0 a D3 com N=10 e de D0 a D2 com N=20, quando a direção esperada do efeito já era conhecida. O cabeçalho do §5.2 traz a data de 2026-09-09, mas o texto só entrou no histórico do `git` no commit `aa79cf9`, de 2026-09-20 às 22:46; é essa a data que o histórico comprova. E a afirmação de que nenhum teste de escala foi calculado antes da especificação é declaração do autor, que o histórico não permite verificar: o script de análise versionado em 2026-09-09 calcula descritivas, o intervalo da mediana e o teste de Shapiro-Wilk, mas não testes de escala, e o primeiro código versionado com Fligner-Killeen é de 2026-10-05. O que o histórico comprova é que o commit antecede a existência dos dados de D3 com N=20. O bootstrap não pode ser ancorado em Hoefler e Belli, que o excluem do escopo do artigo (Hoefler; Belli, 2015, p. 10); a referência metodológica é Efron e Tibshirani (1993).

Nas comparações H3.1 a H3.3 e D0 × D3, um único gerador pseudoaleatório é usado em sequência, na ordem D0D1, D1D2, D2D3 e D0D3, como no cálculo original. Nas comparações com D4, D4b e H3b, cada comparação recebe um gerador novo com a mesma semente. Os testes foram calculados em Python com SciPy (Virtanen et al., 2020); os scripts de análise foram reexecutados em 2026-10-18, com NumPy 1.26.4 e SciPy 1.13.1, e reproduziram todos os valores registrados no caderno de campo, com uma exceção menor de transcrição numa análise de sensibilidade (seção 5.5).

### 4.8.3 Estatística de H2 e limiar de relevância

A estatística de H2, fixada a priori, é a fração dos pares de execuções de D0 cuja diferença de PSNR é de pelo menos 0,10 dB (Equação (7)). A amplitude foi descartada como estatística de teste porque cresce com N e não admite limiar fixo; a fração de pares é uma estatística U, cujo valor esperado não depende de N quando as execuções vêm da mesma distribuição.

O limiar de 0,10 dB saiu de um levantamento, anterior ao pré-registro, das diferenças que trabalhos de sistemas sobre 3DGS no Mip-NeRF 360 apresentam como resultado. A biblioteca gsplat declara paridade com a implementação original com 29,00 dB contra 28,95 dB, uma diferença de 0,05 dB, e apresenta recursos com ganhos de 0,03, 0,11 e 0,18 dB (Ye et al., 2024, Tabelas 1 e 2); o Mip-Splatting reporta 27,79 dB contra 27,70 dB do 3DGS retreinado pelos próprios autores, 0,09 dB (Yu et al., 2024, Tabela 4). Esses valores são médias sobre as cenas do conjunto, enquanto este trabalho mede uma única cena; a comparação é de ordem de grandeza.

### 4.8.4 Regra de parada

O pré-registro (§5.1) fixou $N_{\min} = 10$, reavaliação a cada 10 execuções, $N_{\max} = 50$ por degrau e largura-alvo de 0,02 dB para o intervalo de 95% da mediana de PSNR. A regra não foi seguida em duas séries, e isso só foi identificado na auditoria feita para esta redação (seção 4.11).

## 4.9 Hipóteses e critérios de refutação

O Quadro 4 reúne as hipóteses, os critérios e o estatuto de cada um. As formulações vinculantes estão no pré-registro (§6, §11.8, §11.12.6 e §11.14.5).

Quadro 4 – Hipóteses, critérios de decisão e estatuto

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
| H3b | Repetibilidade não implica estabilidade | refutada se a dispersão sob perturbação de 1 bit for "substancialmente menor" que a de D0, isto é, Fligner com p < 0,05 e limite superior do intervalo da razão de IQRs < 1 | pré-registrada (§6), operacionalizada em §11.14 (D-11, D-12) |
| H4 | Os valores publicados do VkSplat se reproduzem em RDNA 4 | dentro da faixa de dispersão de H1 | não executada |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §6, §11.8, §11.12.6 e §11.14.5.

O pré-registro não fixa magnitude para H3.1 a H3.4, apenas o sinal e o critério de comparação. Ele declara antes da medição que um resultado nulo seria resultado: se a dispersão fosse pequena, a conclusão de que o treino é reprodutível dentro de certa faixa nessa configuração seria válida.

H4 foi cortada em 2026-10-16, sem nenhuma execução feita para ela. O plano já a listava entre os cortes de escopo, e o pré-registro (§8) registrava que a comparação com os valores do artigo do VkSplat não é válida sem duas correções: os autores usaram imagens PNG geradas a partir das originais, e não os JPEG de `images_4`, e a convenção do LPIPS-VGG difere.

## 4.10 Testes complementares

Depois da escada vieram cinco testes, com estatuto diferente das hipóteses principais. O Quadro 5 resume o propósito e o estatuto de cada um.

Quadro 5 – Testes complementares e estatuto

| Teste | Propósito | Estatuto |
|---|---|---|
| Medição de gradientes (esparsa) e medição densa da cônica | dimensionar as escalas de D4 e D4b | a esparsa, prevista no pré-registro (§10.3), com desvios D-1 e D-2; a densa, exploratória, posterior a D4 |
| Rastreamento da divergência em D4 | localizar o passo em que duas execuções de D4 se separam | exploratório |
| Teste de estágios em estado fixo | localizar o estágio não determinístico, em D3 e D4 | exploratório, com regra de leitura fixada antes de cada fase |
| Diagnóstico pareado dos `.ply` | decidir entre permutação e diferença de valor; comparar D3, D4 e D4b | exploratório; operacionaliza grandeza secundária do §4 |
| H3b e controle placebo | testar estabilidade sob perturbação mínima | H3b pré-registrada (§6, §11.14); placebo acrescentado depois do resultado (§11.15) |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` e do caderno de campo (2026-09-23 a 2026-10-18).

Todas as execuções instrumentadas desses testes leem *buffers* da GPU entre estágios ou entre passos. A leitura não altera a aritmética, mas sincroniza a GPU e muda a temporização. Se a fonte residual de D4 depender de temporização, a instrumentação pode alterá-la ou suprimi-la. Essas execuções não fazem parte das séries medidas e não entram nos critérios de H3.4 e H3.4b.

### 4.10.1 Medição de gradientes e medição densa da cônica

O binding Python do VkSplat expõe os três *buffers* de gradiente do backward. A medição esparsa, feita em D3 com três repetições, leu esses *buffers* depois de 16 passos de cada treino e registrou o máximo e percentis por componente, além da distribuição do número de *tiles* por gaussiana. O ponto de leitura é depois de `train_step`, e não depois do backward, como dizia o plano, porque o backward isolado não é exposto ao Python; os *buffers* só são zerados no início do backward seguinte (desvio D-1). A medição foi feita em D3, e não em D0, porque D4 é cumulativo sobre D3 (desvio D-2).

A medição densa, feita depois da série D4, leu o *buffer* da cônica e da opacidade em 3.316 passos por repetição, com três repetições em D3: todos os passos de 0 a 99, um a cada 10 até o fim, as janelas de 50 passos depois de cada *reset* de opacidade (3.000, 6.000, 9.000 e 12.000) e depois do fim da densificação, e o passo 29.999. Por componente, gravou o máximo exato e um histograma do expoente em base 2, que permite avaliar qualquer escala depois: com escala $s$, um valor acumulado vira zero se $|g| < 2^{-(s+1)}$ e estoura o acumulador se $|g| \geq 2^{31-s}$. As duas medições leem o gradiente já acumulado por gaussiana, e não os termos individuais.

### 4.10.2 Rastreamento da divergência em D4

Duas execuções instrumentadas de D4 gravaram, depois de passos amostrados, o hash BLAKE2b de 21 *buffers*, agrupados pelo estágio que os escreve: projeção, *binning*, forward, perda, backward e parâmetros. Na primeira rodada foram 481 amostras, nenhuma em passo múltiplo de 100 fora do passo 0, para evitar ler memória recém-alocada pela densificação. Na segunda, todo passo foi amostrado, com cinco *buffers*: a imagem renderizada, o número de contribuições por pixel, o gradiente da perda, as posições e as opacidades.

### 4.10.3 Teste de estágios em estado fixo

Em sete pontos do treino (passos 1.050, 5.050, 10.050, 14.050, 16.050, 20.050 e 29.950), com os parâmetros congelados, o teste repete K vezes forward, cálculo do gradiente da perda e backward, e conta os hashes distintos de seis *buffers*. Nenhuma dessas chamadas altera parâmetros ou momentos do otimizador. A fase 1 usou K = 20 em D3 e D4; D3 funciona como controle positivo, porque seu backward usa atômicos de `float32`. A fase 2, em D4, repetiu os passos 16.050 e 29.950 com K = 3.406, valor calculado por uma regra fixada antes da fase 1 a partir de um orçamento de três horas e do custo medido por repetição. Uma terceira execução, de captura, repetiu o passo 16.050 com K = 10.000, guardando a referência e relendo o *buffer* sempre que um hash divergisse, para separar erro de cálculo de erro de leitura.

A regra de leitura foi fixada antes de cada fase. Mais de um hash distinto num *buffer* é evidência direta de não-determinismo daquele estágio a partir de entradas idênticas. Hash único em K repetições não refuta um evento raro; reporta-se o limite superior de 95% da taxa por repetição, $1 - 0{,}05^{1/K}$, que supõe repetições independentes e taxa constante. Uma primeira tentativa da fase 1 travou por uso incorreto da API do binding Python do fork (chamadas a estágios isolados fora de um lote de comandos); o redesenho acrescentou dois métodos auxiliares ao binding Python, sem tocar em *shaders*, e o script confere esse patch antes de treinar.

### 4.10.4 Diagnóstico pareado dos modelos

O diagnóstico compara o `splat.ply` de uma execução de referência com o das outras nove, em D3 (execuções `run020` a `run029`, mesmo estrato de ambiente de D4 e D4b), D4 e D4b. Ele combina dois instrumentos. O primeiro pareia gaussianas por vizinho mais próximo mútuo na posição e mede, nos pares, a distância e as diferenças de opacidade, escala, rotação e coeficientes de cor. O segundo, onde o número de gaussianas é igual, compara as gaussianas pelo índice e mede a diferença em unidades na última casa de `float32` (ULP, do inglês *unit in the last place*). Em D4 e D4b, em que a correspondência pelo índice é conhecida, ela valida o pareamento. A calibração do instrumento, com deslocamentos artificiais da própria referência, e a verificação de que a referência não é atípica foram fixadas antes de calcular, com regra de leitura.

### 4.10.5 H3b e controle placebo

H3b perturba a condição inicial de D4b. Em cada uma das 10 execuções, imediatamente antes do passo 0, o executor inverte o bit menos significativo da mantissa da coordenada x da posição de uma gaussiana inicial, o que leva o valor ao vizinho a 1 ULP. A gaussiana é a k-ésima válida da permutação `default_rng(20261016).permutation(138766)`, de modo que as 10 execuções perturbam 10 gaussianas distintas. O executor relê o *buffer* e aborta se mais de um valor de 32 bits tiver mudado, e grava o hash das posições antes da perturbação, que deve ser o mesmo nas 10 execuções. O fork não é modificado; a injeção usa o *setter* do binding Python.

A configuração-base é D4b, e não D4 como dizia o §6 (desvio D-11), porque em D4 a forma de cerca de três quartos das gaussianas fica congelada e a estabilidade medida seria a de outro objeto. O critério primário compara H3b com D0 pelo procedimento da seção 4.8.2 (desvio D-12); o secundário testa se H3b tem mais dispersão que D4b (Fligner com p < 0,05 e limite inferior do intervalo da razão de IQRs > 1). Pela redação do §6, H3b é sustentada por omissão quando não se demonstra dispersão menor; com N = 10 contra N = 30, isso pode refletir falta de poder, e o critério secundário existe para distinguir os dois casos.

O controle placebo foi acrescentado depois de ver o resultado de H3b, na direção que poderia enfraquecê-lo. H3b difere de D4b em duas coisas: o bit invertido e a regravação de todo o *buffer* de posições pelo *setter*, feita por outro executor. O placebo executa o mesmo caminho, sem inverter bit nenhum, em três execuções. A leitura foi fixada antes de rodar: o *setter* é inócuo se as três terminarem com o número de gaussianas de D4b e com a sequência de densificação idêntica à de D4b, que é única nas 10 execuções. Os hashes não servem a esse teste, porque as execuções de D4b já os têm distintos.

## 4.11 Desvios do pré-registro

O Apêndice A lista todos os desvios, com o que o pré-registro dizia, o que valeu e por quê. Em resumo:

a) desvios declarados antes dos dados que afetam: a mudança do laço de repetição para o orquestrador do repositório do trabalho (2026-09-02); os desvios D-1, D-2 e D-4 a D-7 do adendo de D4; D-8 e D-9 do adendo de D4b; D-11 a D-13 do adendo de H3b;

b) ordem real dos eventos que enfraquece o pré-registro: o teste entre degraus (§5.2) foi especificado depois de observadas as descritivas de dispersão (seção 4.8.2); os parâmetros de D4 (D-3), de D4b (D-10) e de H3b (§11.14.1) foram fixados depois de observar as séries anteriores. A defesa registrada é que nenhum deles tem grau de liberdade sobre a identidade de hash, critério de H3.4 e H3.4b, e que o procedimento de comparação de dispersão é o mesmo do §5.2; ainda assim, são pré-registros mais fracos do que o estágio 1;

c) correções e datas: o commit do estágio 1 (`879dc87` → `f02183b`); a folga das escalas de D4 (§11.12.2); o registro do SHA de D4 (§11.11), commitado depois da série; a data do §5.2, que o histórico situa em 2026-09-20, e não em 2026-09-09, como diz o cabeçalho;

d) controle acrescentado depois do resultado: o placebo de H3b (§11.15);

e) desvios identificados nesta redação e não declarados no pré-registro:
   – R-1: as séries D0 a D3 pararam em N = 30 por decisão de 2026-09-22, tomada depois de um cálculo de poder, sem que o intervalo da mediana atingisse a largura-alvo (larguras de 0,042, 0,033, 0,034 e 0,028 dB). A regra do §5.1 mandava continuar até $N_{\max} = 50$, e o script de análise versionado em 2026-09-09 já implementava a regra e indicava a continuação; a parada foi decisão consciente, motivada pela falta de poder das H3.x, mas não declarada como desvio. H2 foi avaliada em N = 30, e não no ponto de parada pré-registrado;
   – R-2: o §11.8 manda aplicar o §5.1 a D4 sem mudança, e a largura do intervalo da mediana de D4 em N = 10 é de 0,024 dB, acima da largura-alvo. A série deveria ter continuado até N = 20. O critério de H3.4, identidade de hash, não depende de N: com 10 hashes distintos ele está decidido. O que fica afetado é a precisão das descritivas e o poder da comparação D3 → D4. D4b atingiu a largura-alvo em N = 10 (0,009 dB). H3b tem N = 10 fixado no próprio adendo (§11.14.4), e o placebo, N = 3 (§11.15).
