# 3 TRABALHOS RELACIONADOS

Este capítulo situa o trabalho na literatura e delimita o que ele pode alegar.

## 3.1 Reconhecimento do fenômeno em repositórios públicos

Em agosto de 2023, um usuário abriu no repositório oficial do 3DGS uma *issue* com 45 resultados obtidos "*under identical conditions: the same input, parameters, and a consistent random seed*", com PSNR de teste de 24,23 a 28,06 dB (Sjojok, 2023). Ele havia alterado hiperparâmetros e atribuiu a variação à densificação e à escolha aleatória da câmera de treino, e não à acumulação numérica.

Um colaborador do repositório, em comentário assinado "Bernhard", respondeu que "*due to the way that the differentiable rasterizer is implemented, there will always be SOME randomness caused by GPU scheduling*" (Snosixtyboo, 2023). A conta é provavelmente a de Bernhard Kerbl, primeiro autor do método, mas a identidade não foi confirmada. A *issue* foi fechada sem correção.

A explicação mecanística veio em março de 2024, no nerfstudio, quando um colaborador escreveu, sobre resultados não reprodutíveis com semente fixa, que "*many of the operations, most importantly the gradient passes, use CUDA atomics to accumulate gradients. These are inherently nondeterministic*" e que "*floating-point addition which is in the gradient passes does not produce the same result when executed in a different order*" (Maturk, 2024).

Em junho de 2026, num *pull request* que porta a gsplat para ROCm, a plataforma de computação em GPU da AMD, e HIP (*Heterogeneous-compute Interface for Portability*), a sua interface de programação, um engenheiro que declara vínculo com a AMD registrou que "*the larger atomic count changes float accumulation order and pushed the v_viewmats gradient past gsplat's own test tolerance*" (Daily, 2026).

Em outubro de 2026, com as séries D0 a D4b já concluídas, um contribuidor externo propôs ao VkSplat a correção de um defeito no backward do SSIM, relatando efeito visível no treino com outra placa AMD e outro driver (Van Holland, 2026); a seção 6.4 discute esse defeito.

Nenhuma dessas fontes mede a dispersão na configuração padrão com intervalo de confiança; só o relato de 2023 traz números de repetições, obtidos com hiperparâmetros alterados e reportados apenas pelos extremos.

## 3.2 Trabalhos de 3DGS que reportam dispersão entre execuções

Três trabalhos próximos reportam dispersão entre execuções de forma quantitativa. O Quadro 2 compara o que cada um controla.

O artigo do VkSplat afirma que, "*since 3DGS training is stochastic*", cada cena foi treinada cinco vezes com cada método, e que as métricas foram reportadas com intervalo de confiança de 90% (Chen; Ibrahim; Liu, 2026, seção 5.1). O artigo não declara a semente. No código distribuído, a semente da GPU é fixa e o embaralhamento das imagens no script Python não é semeado (seção 4.5.1), de modo que, se aquelas execuções usaram o código como distribuído, o intervalo publicado mistura a variação da ordem das imagens com o não-determinismo de execução. Essa leitura é inferência a partir do código e do texto. Os autores também usaram imagens PNG geradas a partir das originais, e não os JPEG de `images_4`.

O NerfBaselines mostra que pequenas diferenças de protocolo de avaliação podem inflar artificialmente o desempenho dos métodos (Kulhanek; Sattler, 2025). A primeira versão declarava: "*For all methods, we fix random seeds to match the official implementations*" (Kulhanek; Sattler, 2024, seção 3). A segunda passou a reportar "*the standard deviation computed over four independent trainings of each method*" (Kulhanek; Sattler, 2025, seção 5.1), com desvios de 0,02 a 0,03 dB no PSNR médio do 3DGS e da gsplat no Mip-NeRF 360, e não menciona sementes. Se essas execuções herdaram as sementes fixas da primeira versão, o NerfBaselines já mediu dispersão a semente fixa em 3DGS estático; o artigo não permite decidir.

O FreeTimeGS++, sobre 3DGS dinâmico (4DGS), reporta dez execuções por cena com sementes diferentes (Lee et al., 2026, seção 4.4 e apêndice A) e, para avaliar um módulo de correção de cor, escreve que "*we fix the initialization and repeat optimization under the same protocol*" (Lee et al., 2026, seção 5.3). A variação é atribuída a "*small stochastic differences*" (Lee et al., 2026, seção 4.4), sem investigação de mecanismo, e a intervenção é fotométrica. Nas versões consultadas, nem o NerfBaselines nem o FreeTimeGS++ mencionam operações atômicas, não-determinismo, determinismo, associatividade ou ponto flutuante.

Quadro 2 – Trabalhos de 3DGS que reportam dispersão entre execuções e este trabalho

| Trabalho | Objeto | Execuções | Estatística reportada | Semente | Causa atribuída | Intervenção sobre a variação |
|---|---|---|---|---|---|---|
| Chen, Ibrahim e Liu (2026) | 3DGS estático | 5 por cena e método | IC de 90% | não declarada | "treino estocástico" | nenhuma |
| Kulhanek e Sattler (2025) | NeRF e 3DGS estáticos | 4 por método | média ± desvio-padrão sobre a média das cenas | não declarada na versão 2; fixa na versão 1 | não discutida; o foco é o protocolo de avaliação | nenhuma |
| Lee et al. (2026) | 4DGS dinâmico | 10 por cena | média ± desvio-padrão, distribuição | variável ($S + r$), com inicialização fixa num experimento | "*small stochastic differences*" | correção de cor (fotométrica) |
| Este trabalho | 3DGS estático, uma cena | 10 a 30 por degrau | mediana, IQR, amplitude, IC da mediana, fração de pares | fixa na GPU; ordem das imagens semeada a partir de D1 | acumulação atômica em `float32`, por ablação | acumulação inteira em ponto fixo (numérica) |

Fonte: elaborado pelo autor (2026), a partir de Chen, Ibrahim e Liu (2026), Kulhanek e Sattler (2024, 2025) e Lee et al. (2026).

## 3.3 Determinismo e variância em aprendizado de máquina

A documentação do PyTorch adverte que resultados completamente reprodutíveis não são garantidos entre versões ou plataformas e oferece um modo determinístico, ressalvando que "*deterministic operations are often slower than nondeterministic operations*" (PyTorch Contributors, 2026); o rasterizador do 3DGS, um *kernel* próprio, fica fora do alcance desse modo.

Zhuang et al. (2021) mediram o não-determinismo introduzido pelas ferramentas, e não pelo algoritmo, no treino de redes neurais: a acurácia agregada quase não muda, o desempenho em partes da distribuição dos dados é muito mais sensível, e garantir determinismo chegou a custar 746% de sobrecarga numa das GPUs estudadas. Summers e Dinneen (2021) mostraram que mudar um bit dos parâmetros iniciais leva a modelos muito diferentes. Bouthillier et al. (2021) mostraram que a variância da amostragem dos dados, da inicialização e dos hiperparâmetros altera de forma marcante as conclusões de *benchmarks*.

Em computação de alto desempenho, Hoefler e Belli (2015) levantaram 95 artigos e encontraram que a maioria reporta dados não determinísticos, mas "*only 15 mention some measure of variance*" e "*only two out of 95 papers report confidence intervals around the mean*" (Hoefler; Belli, 2015, p. 4). O levantamento é de outra área, mas mostra que reportar médias sem dispersão é prática comum em campos vizinhos.

## 3.4 Posicionamento deste trabalho

À luz dessas fontes, três alegações estão excluídas. O trabalho não descobre o fenômeno, reconhecido publicamente desde 2023 e atribuído à acumulação atômica em 2024 (seção 3.1). Não é o primeiro a quantificar a dispersão entre execuções de 3DGS, porque o VkSplat, o NerfBaselines e o FreeTimeGS++ a reportam com estatística declarada. E não alega ineditismo: a busca de originalidade feita no projeto cobriu o arXiv, os repositórios de código e as duas obras mais próximas, mas não consultou IEEE Xplore, ACM Digital Library, Eurographics Digital Library nem OpenReview, e encontrou o Semantic Scholar e o DBLP inacessíveis por limitação de acesso automatizado.

O que o trabalho faz, e as fontes localizadas não declaram fazer, é medir a dispersão no código como distribuído e, a partir de D1, com a semente fixa e a ordem das imagens semeada, numa implementação aberta, com distribuição, intervalo e a fração de pares acima de um limiar tirado da literatura; atribuí-la por uma escada de ablação que remove as fontes uma a uma; intervir no mecanismo numérico com uma acumulação determinística e medir seu custo; e separar a repetição das decisões discretas do treino da sua estabilidade, com uma perturbação de um bit e um controle placebo. A acumulação em ponto fixo usada na intervenção é uma simplificação das técnicas de somatório reprodutível discutidas na seção 2.3 e não constitui contribuição algorítmica.

Em relação ao FreeTimeGS++, o trabalho difere no objeto (3DGS estático), na fonte de variação (semente fixa, com a ordem das imagens semeada a partir de D1), na causa (mecanismo numérico) e na intervenção (numérica, e não fotométrica). Em relação ao NerfBaselines, a dimensão da semente fica em aberto. D0 é a série mais próxima dos intervalos do artigo do VkSplat, porque, pela leitura do código, ambos misturam a ordem das imagens com o não-determinismo de execução, mas não é replicação: as imagens, o hardware e o número de execuções são outros (seção 4.9).
