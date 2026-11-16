# APÊNDICE A – DESVIOS DO PRÉ-REGISTRO

Este apêndice reúne os desvios do pré-registro que afetam alguma afirmação deste trabalho, tanto os que o próprio pré-registro declara quanto os identificados depois das séries, na revisão das análises. A coluna "Momento" diz se o desvio foi fixado antes ou depois dos dados que afeta.

Quadro A.1 – Desvios do pré-registro que afetam afirmações

| Desvio | Previsto | O que valeu | Momento | Consequência |
|---|---|---|---|---|
| Teste de comparação entre degraus | intervalos da mediana não sobrepostos e Kruskal-Wallis | Fligner-Killeen e IC 95% bootstrap da razão de IQRs, com critério conjuntivo (seção 4.9.2) | commit de 2026-09-20, embora o cabeçalho diga 2026-09-09; depois das descritivas de D0 a D3 com N = 10 e de D0 a D2 com N = 20, antes dos dados de D3 com N = 20 | os testes previstos mediam localização, e as H3.x afirmam redução de dispersão. O teste novo foi escolhido com a direção do efeito já conhecida, e a ausência de testes de escala anteriores é declaração do autor |
| Parada de D0 a D3 | continuar até N = 50 enquanto o IC 95% da mediana de PSNR fosse mais largo que 0,02 dB | parada em N = 30, com larguras de 0,042, 0,033, 0,034 e 0,028 dB | identificado depois das séries, na revisão das análises | H2 foi avaliada em N = 30; as H3.x foram reportadas como não estabelecidas por falta de poder |
| Parada de D4 | continuar até N = 20, já que a largura em N = 10 era de 0,024 dB | parada em N = 10 | identificado depois das séries, na revisão das análises | H3.4 não depende de N, mas as descritivas ficam menos precisas e a comparação D3 → D4 perde poder |
| Parâmetros de D4 | fixados antes de observar D0 a D3 | fixados depois de D0 a D3 com N = 30 | antes da série D4 | defesa registrada: nenhum parâmetro tem grau de liberdade sobre a identidade de hash, que é o critério de H3.4 |
| Escalas de D4 | folga de 2,1 a 2,8 vezes sobre o máximo de 16 amostras | a amostragem subestimou o máximo da cônica em cerca de três ordens de grandeza; D4 zerou a maior parte desse gradiente e estourou acumuladores de cônica e de opacidade numa fração dos passos | correção registrada em 2026-10-15, depois da série D4 | não afeta H3.4; afeta a qualidade de D4 e sua leitura como intervenção (seções 5.5 e 5.6) |
| Parâmetros de D4b | escala pela regra do máximo de 16 amostras e `clamp` por termo em ±L | escala da cônica pela regra de saturação ≤ 10⁻³ no regime e `clamp` por termo em ±(2¹⁸ − 1) na cônica | antes da série D4b, depois de D4 e da medição densa | defesa registrada: a escala sai de uma regra, e a identidade de hash não depende dela |
| Configuração-base e critério de H3b | H3b a partir de D4, com critério "substancialmente menor" sem operacionalização | H3b a partir de D4b, com o critério conjuntivo da seção 4.9.2 contra D0 | antes da série H3b, depois de D0 a D4b e do diagnóstico pareado | em D4, a forma das gaussianas parece não ser atualizada (seção 5.9). Como D4b não é bit a bit idêntico, a dispersão de H3b inclui o resíduo de D4b |
| Controle placebo de H3b | não previsto | placebo com N = 3 | depois do resultado de H3b; leitura fixada antes da série placebo | a explicação alternativa testada, a regravação do *buffer*, foi escolhida depois de ver o resultado |

Fonte: elaborado pelo autor (2026), a partir do pré-registro e do histórico do `git`.

Os desvios operacionais estão declarados no pré-registro e não afetam as afirmações. São eles o laço de repetição fora do commit de D0, o degrau e o ponto de leitura da medição de gradientes (seção 4.10.1), o procedimento de compilação de D4 (material suplementar S2), o `clamp` por termo exigido no lugar da contagem de saturação (seção 4.5.2) e o executor próprio de H3b (seção 4.10.5).

Duas análises previstas no pré-registro só foram calculadas depois das séries: o intervalo de confiança da mediana pela fórmula de Le Boudec (Tabela 4) e o diagnóstico de normalidade de Shapiro-Wilk (Apêndice B). Ambas estavam implementadas no script de análise versionado em 2026-09-09, mas seus resultados não haviam sido registrados. A configuração secundária com densificação MCMC não foi executada.
