# APÊNDICE A – DESVIOS DO PRÉ-REGISTRO

Este apêndice lista todos os desvios em relação ao pré-registro, as correções datadas e os desvios identificados durante a redação desta monografia. A coluna "Momento" indica se o desvio foi fixado antes ou depois dos dados que afeta. Os códigos DV-1 a DV-13 correspondem aos desvios D-1 a D-13 do próprio pré-registro, renomeados aqui para não se confundirem com os degraus D1 a D4b; R-1 e R-2 foram atribuídos nesta redação, para desvios que o pré-registro não declara. O Quadro A.1 traz os desvios declarados no pré-registro, e o Quadro A.2, as correções datadas, os registros fora de ordem e os desvios identificados na redação.

Quadro A.1 – Desvios declarados no pré-registro

| Código | Data | O que o pré-registro dizia | O que valeu | Justificativa registrada | Momento |
|---|---|---|---|---|---|
| sem código (§3.2) | 2026-09-02 | laço de repetição num script dentro do commit de D0 | laço num script do repositório do trabalho, com saída visível durante a execução | o redirecionamento interno deixava o terminal sem saída por 15 minutos; o executor e as três checagens de invalidação foram preservados literalmente | antes de qualquer execução medida |
| §5.2 | cabeçalho: 2026-09-09; commit: 2026-09-20 | comparação entre degraus por intervalos da mediana não sobrepostos e Kruskal-Wallis | Fligner-Killeen e IC 95% bootstrap da razão de IQRs, critério conjuntivo | os testes originais medem localização, e as hipóteses H3.x afirmam redução de dispersão | depois das descritivas de D0–D3 com N=10 e de D0–D2 com N=20; antes dos dados de D3 com N=20 |
| DV-1 | 2026-09-25 | ler os gradientes após `rasterize_backward()` (§10.3) | lidos após `train_step` | o backward isolado não é exposto ao Python; os *buffers* só são zerados no início do backward seguinte | medição feita antes do adendo |
| DV-2 | 2026-09-25 | degrau da medição não especificado | medição em D3 | D4 é cumulativo sobre D3; em D0 e D1 o escalonador mistura implementações com contagens de termos diferentes | idem |
| DV-3 | 2026-09-25 | parâmetros de D4 fixados antes de observar D0–D3 (§3.2) | fixados depois | defesa: nenhum parâmetro tem grau de liberdade sobre a identidade de hash (§11.3) | depois de D0–D3 com N=10, 20 e 30 |
| DV-4 | 2026-09-25 | contar e reportar saturação (§10.8) | `clamp` por termo exigido; saturação do acumulador proibida | sem `clamp`, a conversão fora da faixa é comportamento indefinido; o `clamp` por termo preserva a associatividade, e a saturação do acumulador a destrói | antes da série D4 |
| DV-5 a DV-7 | 2026-09-25 | procedimento de compilação dos *shaders* de D4 (arquivos, script e *rebuild*) | arquivo de *shader* novo, `slangc` invocado diretamente, só *shader* recompilado | desvios operacionais, sem efeito sobre o código medido; detalhes no material suplementar S2 | antes da série D4 |
| DV-8 | 2026-10-15 | escala pela regra do máximo de 16 amostras (§11.2) | escala da cônica pela regra de saturação ≤ 10⁻³ no regime, com `clamp` por termo em ±(2¹⁸ − 1) | o máximo esparso estava errado em cerca de três ordens de grandeza | depois de D4 e da medição densa |
| DV-9 | 2026-10-15 | `clamp` por termo em ±L | ±(2¹⁸ − 1) na cônica; ±L nos outros componentes | garantia de ausência de estouro para grades de até 2¹³ *tiles* | idem |
| DV-10 | 2026-10-15 | parâmetros fixados antes de observar o degrau anterior | fixados depois de observar D4 e a medição densa | defesa: a escala sai de uma regra, e a identidade de hash não depende dela | idem |
| DV-11 | 2026-10-16 | H3b a partir de D4 (§6) | a partir de D4b | a estabilidade de D4 seria a de um treino com a forma das gaussianas congelada (§11.14.2); o diagnóstico pareado corrobora essa leitura, sem demonstrá-la (seção 5.9) | depois de D0–D4b e do diagnóstico pareado |
| DV-12 | 2026-10-16 | "substancialmente menor", sem operacionalização | critério conjuntivo do §5.2 contra D0 | reutilizar o procedimento do trabalho, sem limiar novo | idem |
| DV-13 | 2026-10-16 | séries pelo orquestrador e pelo executor das outras séries | orquestrador e executor próprios de H3b | a perturbação exige um ponto de injeção, e o fork não é modificado | idem |
| §11.15 | 2026-10-16 | sem controle placebo | placebo com N=3 | testar se a regravação do *buffer* explicaria o aumento de dispersão | depois do resultado de H3b; leitura fixada antes da série placebo |

Fonte: elaborado pelo autor (2026), a partir do pré-registro (§3.2, §5.2, §11.7, §11.12.8, §11.14.7 e §11.15).

Quadro A.2 – Correções datadas, registros fora de ordem e desvios identificados na redação

| Código | O que ocorreu | Consequência |
|---|---|---|
| correção do §1 (2026-09-08) | o estágio 1 foi atribuído ao commit `879dc87`, que contém só o orquestrador; o commit correto é `f02183b` | nenhuma: nenhuma execução medida antecedeu `f02183b` |
| correção do §11.2 e do §11.9 (2026-10-15) | a folga de 2,1 a 2,8 vezes sobre o máximo das escalas de D4 estava errada; D4 estourou o acumulador de cônica e de opacidade numa fração dos passos | não afeta H3.4; afeta a qualidade de D4 e sua leitura como intervenção |
| §11.11 | o SHA de D4 e o resultado das verificações V1–V4 foram commitados depois da série D4 | o commit e a tag de D4 e o adendo vinculante já estavam no remoto antes da série |
| data do §5.2 | o cabeçalho diz 2026-09-09; o histórico só registra o texto em 2026-09-20 | a anterioridade comprovável é a de 2026-09-20; a ausência de testes de escala anteriores é declaração do autor |
| R-1 | D0–D3 pararam em N=30 sem atingir a largura-alvo de 0,02 dB (larguras de 0,042, 0,033, 0,034 e 0,028 dB); a regra mandava ir até N=50 | H2 foi avaliada em N=30; as H3.x foram reportadas como não estabelecidas por falta de poder |
| R-2 | D4 parou em N=10 com largura de 0,024 dB; a regra mandava ir a N=20 | H3.4 não depende de N; a precisão das descritivas e o poder de D3 → D4 ficam menores |

Fonte: elaborado pelo autor (2026), a partir do pré-registro (§1, §11.11 e §11.12.2) e do histórico do git.

Duas análises previstas no pré-registro foram calculadas apenas nesta redação: o intervalo de confiança da mediana pela fórmula de Le Boudec (Tabela 4) e o diagnóstico de normalidade de Shapiro-Wilk (Apêndice B). Ambas estavam implementadas no script de análise versionado em 2026-09-09, mas seus resultados não haviam sido registrados. A configuração secundária com densificação MCMC, opcional no pré-registro (§3.2), não foi executada.
