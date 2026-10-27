# APÊNDICE A – DESVIOS DO PRÉ-REGISTRO

Este apêndice lista todos os desvios em relação ao pré-registro (`pre-registro.md`), as correções datadas e os desvios identificados durante a redação desta monografia. A coluna "Momento" indica se o desvio foi fixado antes ou depois dos dados que afeta. Os códigos D-1 a D-13 são os do próprio pré-registro; R-1 e R-2 foram atribuídos nesta redação, para desvios que o pré-registro não declara.

Quadro A.1 – Desvios declarados no pré-registro

| Código | Data | O que o pré-registro dizia | O que valeu | Justificativa registrada | Momento |
|---|---|---|---|---|---|
| sem código (§3.2) | 2026-09-02 | laço de repetição em `run_series.sh`, dentro do commit de D0 | laço em `run_degree.sh`, no repositório do trabalho, com saída visível durante a execução | o redirecionamento interno deixava o terminal sem saída por 15 minutos; o executor `tcc_runner.py` e as três checagens de invalidação foram preservados literalmente | antes de qualquer execução medida |
| §5.2 | cabeçalho: 2026-09-09; commit: 2026-09-20 | comparação entre degraus por intervalos da mediana não sobrepostos e Kruskal-Wallis | Fligner-Killeen e IC 95% bootstrap da razão de IQRs, critério conjuntivo | os testes originais medem localização, e as hipóteses H3.x afirmam redução de dispersão | depois das descritivas de D0–D3 com N=10 e de D0–D2 com N=20; antes dos dados de D3 com N=20 |
| D-1 | 2026-09-25 | ler os gradientes após `rasterize_backward()` (§10.3) | lidos após `train_step` | o backward isolado não é exposto ao Python; os *buffers* só são zerados no início do backward seguinte | medição feita antes do adendo |
| D-2 | 2026-09-25 | degrau da medição não especificado | medição em D3 | D4 é cumulativo sobre D3; em D0 e D1 o escalonador mistura implementações com contagens de termos diferentes | idem |
| D-3 | 2026-09-25 | parâmetros de D4 fixados antes de observar D0–D3 (§3.2) | fixados depois | defesa: nenhum parâmetro tem grau de liberdade sobre a identidade de hash (§11.3) | depois de D0–D3 com N=10, 20 e 30 |
| D-4 | 2026-09-25 | contar e reportar saturação (§10.8) | `clamp` por termo exigido; saturação do acumulador proibida | sem `clamp`, a conversão fora da faixa é comportamento indefinido; o `clamp` por termo preserva a associatividade, e a saturação do acumulador a destrói | antes da série D4 |
| D-5 | 2026-09-25 | constantes e macro em `config.slang`; variante de `read_t3_float3` | arquivo novo `d4_fixed_point.slang`; `config.slang` e `utils.slang` intocados | evitar recompilar grupos de *shaders* alheios a D4 | antes da série D4 |
| D-6 | 2026-09-25 | recompilar com `compile_shaders.py` | `slangc` invocado diretamente, com o comando replicado | o script exige `glslc` e decide sozinho o que recompilar | antes da série D4 |
| D-7 | 2026-09-25 | *rebuild* de *shader* e C++ | só *shader* | D4 não altera C++; o orquestrador recompila o C++ de todo modo | antes da série D4 |
| D-8 | 2026-10-15 | escala pela regra do máximo de 16 amostras (§11.2) | escala da cônica pela regra de saturação ≤ 10⁻³ no regime, com `clamp` por termo em ±(2¹⁸ − 1) | o máximo esparso estava errado em cerca de três ordens de grandeza | depois de D4 e da medição densa |
| D-9 | 2026-10-15 | `clamp` por termo em ±L | ±(2¹⁸ − 1) na cônica; ±L nos outros componentes | garantia de ausência de estouro para grades de até 2¹³ *tiles* | idem |
| D-10 | 2026-10-15 | parâmetros fixados antes de observar o degrau anterior | fixados depois de observar D4 e a medição densa | defesa: a escala sai de uma regra, e a identidade de hash não depende dela | idem |
| D-11 | 2026-10-16 | H3b a partir de D4 (§6) | a partir de D4b | em D4 a forma de cerca de 76% das gaussianas fica congelada | depois de D0–D4b e do diagnóstico pareado |
| D-12 | 2026-10-16 | "substancialmente menor", sem operacionalização | critério conjuntivo do §5.2 contra D0 | reutilizar o procedimento do trabalho, sem limiar novo | idem |
| D-13 | 2026-10-16 | séries por `run_degree.sh` e `tcc_runner.py` | `run_h3b.sh` e `executar_h3b.py` | a perturbação exige um ponto de injeção, e o fork não é modificado | idem |
| §11.15 | 2026-10-16 | sem controle placebo | placebo com N=3 | testar se a regravação do *buffer* explicaria o aumento de dispersão | depois do resultado de H3b; leitura fixada antes da série placebo |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §3.2, §5.2, §11.7, §11.12.8, §11.14.7 e §11.15.

Quadro A.2 – Correções datadas, registros fora de ordem e desvios identificados na redação

| Código | O que ocorreu | Consequência |
|---|---|---|
| correção do §1 (2026-09-08) | o estágio 1 foi atribuído ao commit `879dc87`, que contém só o orquestrador; o commit correto é `f02183b` | nenhuma: nenhuma execução medida antecedeu `f02183b` |
| correção do §11.2 e do §11.9 (2026-10-15) | a folga de 2,1 a 2,8 vezes sobre o máximo das escalas de D4 estava errada; D4 estourou o acumulador de cônica e de opacidade numa fração dos passos | não afeta H3.4; afeta a qualidade de D4 e sua leitura como intervenção |
| §11.11 | o SHA de D4 e o resultado das verificações V1–V4 foram commitados depois da série D4 | o commit e a tag de D4 e o adendo vinculante já estavam no remoto antes da série |
| data do §5.2 | o cabeçalho diz 2026-09-09; o histórico só registra o texto em 2026-09-20 | a anterioridade comprovável é a de 2026-09-20; a ausência de testes de escala anteriores é declaração do autor |
| R-1 | D0–D3 pararam em N=30 sem atingir a largura-alvo de 0,02 dB (larguras de 0,042, 0,033, 0,034 e 0,028 dB); a regra mandava ir até N=50 | H2 foi avaliada em N=30; as H3.x foram reportadas como não estabelecidas por falta de poder |
| R-2 | D4 parou em N=10 com largura de 0,024 dB; a regra mandava ir a N=20 | H3.4 não depende de N; a precisão das descritivas e o poder de D3 → D4 ficam menores |
| sensibilidade D3 (`run020`–`029`) × D4 | o caderno registra IC de 0,021 a 0,481; o recálculo dá 0,020 a 0,473 | erro menor de transcrição, sem efeito sobre a conclusão; adotado o valor recalculado |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §1, §11.11 e §11.12.2, do histórico do `git` e do recálculo de 2026-10-18.

Duas análises previstas no pré-registro foram calculadas apenas nesta redação: o intervalo de confiança da mediana pela fórmula de Le Boudec (Tabela 4) e o diagnóstico de normalidade de Shapiro-Wilk (Apêndice C). Ambas estavam implementadas no script de análise versionado em 2026-09-09, mas seus resultados não haviam sido registrados. A configuração secundária com densificação MCMC, opcional no pré-registro (§3.2), não foi executada.
