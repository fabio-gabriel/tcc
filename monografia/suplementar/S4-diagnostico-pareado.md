# MATERIAL SUPLEMENTAR S4 – DIAGNÓSTICO PAREADO DOS MODELOS

## S4.1 Instrumento

O diagnóstico, feito por `experimentos/diagnosticar_ply_pareado.py`, lê cada `splat.ply` inteiro, confere o seu SHA-256 contra o `manifest.tsv` da série e compara a referência com as outras nove execuções do degrau. Cada registro do arquivo tem 59 valores `float32` por gaussiana: posição, 48 coeficientes de cor, opacidade, três escalas e quatro componentes de rotação, gravados na ordem do *buffer* da GPU.

O pareamento usa o vizinho mais próximo mútuo na posição, por árvore k-d. Nos pares, mede a distância e as diferenças de opacidade (após a sigmoide), de escala (em logaritmo), de rotação (ângulo entre os quatérnios, com q e −q equivalentes) e dos coeficientes de cor de ordem zero (`f_dc`) e superiores (`f_rest`). A escala local é a distância de cada gaussiana da referência à vizinha mais próxima no próprio modelo. Quando os dois modelos têm o mesmo número de gaussianas, a comparação por índice mede, além disso, a fração de gaussianas e de valores diferentes e a diferença em ULP de `float32`. Em D4 e D4b, onde a correspondência pelo índice é conhecida, ela valida o pareamento: o acerto é a fração dos pares mútuos que ligam índices iguais, e a cobertura, a fração das gaussianas cujo par é a de mesmo índice.

O instrumento foi testado antes do uso com modelos sintéticos de resposta conhecida: cópia idêntica, deslocamento mínimo, permutação, deslocamento maior que o espaçamento local, número diferente de gaussianas e quatérnio negado. Os testes revelaram e corrigiram dois erros antes de qualquer dado real: o ângulo de rotação saía pela metade, e um quantil podia passar do máximo exato.

## S4.2 Resultados complementares

A Tabela 9 (seção 5.9) resume os resultados principais. A Tabela S4.1 traz a fração de valores diferentes por tipo de parâmetro na comparação por índice.

Tabela S4.1 – Fração de valores diferentes entre execuções, por tipo de parâmetro, na comparação por índice (mediana entre pares)

| Parâmetro | D4 (4 pares) | D4b (9 pares) |
|---|---|---|
| posição | 0,997 | 0,997 |
| opacidade | 0,998 | 0,998 |
| escala | 0,235 | 0,990 |
| rotação | 0,243 | 0,991 |
| cor (harmônicos esféricos) | 0,959 | 0,961 |
| gaussianas com pelo menos um valor diferente | 0,998 | 0,9991 |

Fonte: elaborado pelo autor (2026), a partir de `dados/diag_pareado/D4.json` e `D4b.json`.

Em D4, a medida por índice reproduz, nos quatro pares de mesmo número de gaussianas, os dez campos do diagnóstico anterior de `dados/D4/diagnostico_ply.json`, o que serve de conferência do instrumento.

## S4.3 Verificação da referência e calibração

As duas verificações foram definidas, com regra de leitura, antes do cálculo. A primeira compara um par sem a referência. A razão entre a distância mediana desse par e a mediana dos pares com a referência foi de 0,997 em D4b (`run001` × `run002`) e de 1,000 em D3 (`run021` × `run022`), dentro da faixa de 0,8 a 1,25 fixada para "referência não atípica".

A segunda desloca artificialmente a própria referência, com deslocamento isotrópico gaussiano de mediana igual a um valor-alvo e semente `20261016`, e pareia o modelo deslocado com o original, cuja correspondência é conhecida. A regra fixada antes considerava a calibração crível se a cobertura calibrada ficasse a até 0,05 da cobertura observada em D4 e D4b; nesse caso, a cobertura calibrada no alvo de D3 seria uma cota superior da fração de correspondência correta em D3.

Tabela S4.2 – Calibração do pareamento por deslocamento isotrópico

| Deslocamento mediano (alvo) | Razão com o espaçamento local | Cobertura calibrada, geometria de D4b | Cobertura calibrada, geometria de D3 | Cobertura observada |
|---|---|---|---|---|
| 1·10⁻⁵ | 0,007 | 0,999 | 0,999 | — |
| 6,9·10⁻⁵ | 0,048 | 0,973 | 0,971 | 0,896 (D4b) |
| 2,0·10⁻⁴ | 0,138 | 0,904 | 0,902 | 0,809 (D4, `run005`) |
| 2,5·10⁻⁴ | 0,173 | 0,878 | 0,877 | 0,750 a 0,757 (D4, `run002`, `run008`, `run009`) |
| 4,0·10⁻⁴ | 0,276 | 0,809 | 0,808 | — |
| 1,1·10⁻³ | 0,76 | 0,561 | 0,562 | — (alvo de D3) |
| 3·10⁻³ | 2,07 | 0,249 | 0,249 | — |

Fonte: elaborado pelo autor (2026), a partir de `dados/diag_pareado/D4b_calib.json` e `D3_calib.json`.

A calibração superestimou a cobertura observada nos três pontos conferíveis, por 0,077, 0,095 e cerca de 0,12, acima da tolerância. Pela regra, ela é otimista, e a fração de correspondência em D3 fica sem número. As curvas nas geometrias de D3 e de D4b são praticamente iguais, com diferença de no máximo 0,002 na cobertura, o que indica que a dificuldade do pareamento vem do deslocamento, e não da geometria da cena. Um refinamento possível, reamostrar os deslocamentos reais de D4b, não foi feito, porque seria mais uma escolha posterior aos dados e a regra mandava parar.
