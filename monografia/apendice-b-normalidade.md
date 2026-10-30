# APÊNDICE B – DIAGNÓSTICO DE NORMALIDADE

O pré-registro (§5) previa o teste de Shapiro-Wilk e gráficos Q-Q do PSNR, em apêndice, apenas para documentar que a suposição de normalidade foi checada, e não assumida. A análise principal é não paramétrica de antemão e não depende deste diagnóstico. Os valores abaixo foram calculados em 2026-10-18 por `monografia/figuras/gerar_figuras.py`.

Tabela B.1 – Teste de Shapiro-Wilk sobre o PSNR de cada série

| Série | N | W | p |
|---|---|---|---|
| D0 | 30 | 0,9771 | 0,7446 |
| D1 | 30 | 0,9681 | 0,4883 |
| D2 | 30 | 0,9571 | 0,2602 |
| D3 | 30 | 0,9550 | 0,2293 |
| D4 | 10 | 0,7197 | 0,0015 |
| D4b | 10 | 0,9660 | 0,8515 |
| H3b | 10 | 0,9186 | 0,3451 |
| Placebo | 3 | 0,9706 | 0,6707 |

Fonte: elaborado pelo autor (2026), a partir de `dados/<série>/run*/eval.json`.

Ao nível de 0,05, o teste não rejeita a normalidade em nenhuma série, exceto D4. A rejeição em D4 é produzida por uma única execução, `run001`, com PSNR de 27,0165 dB, contra 26,9922 a 26,9999 dB das outras nove (material suplementar S1). Com N = 10 e N = 3, o teste tem pouco poder, e a não rejeição não é evidência de normalidade.

Figura B.1 – Gráficos Q-Q do PSNR contra a distribuição normal

![Gráficos Q-Q](figuras/fig07_qq_normalidade.png)

Fonte: elaborado pelo autor (2026), a partir de `dados/<série>/run*/eval.json`.

Nota: em cada painel, a reta é o ajuste de mínimos quadrados dos quantis; o título traz o valor p do teste de Shapiro-Wilk.
