# 3 TRABALHOS RELACIONADOS

## 3.1 Reconhecimento do fenômeno em repositórios públicos

Em agosto de 2023, um usuário abriu no repositório oficial do 3DGS uma *issue* com 45 resultados obtidos "*under identical conditions: the same input, parameters, and a consistent random seed*", com PSNR de teste de 24,23 a 28,06 dB (Sjojok, 2023). Ele havia alterado hiperparâmetros e atribuiu a variação à densificação e à escolha aleatória da câmera de treino; a acumulação numérica não entrou na explicação.

Um colaborador do repositório, em comentário assinado "Bernhard", respondeu que "*due to the way that the differentiable rasterizer is implemented, there will always be SOME randomness caused by GPU scheduling*" (Snosixtyboo, 2023). A conta é provavelmente a de Bernhard Kerbl, primeiro autor do método, mas a identidade não foi confirmada. A *issue* foi fechada sem correção.

Em março de 2024, no nerfstudio, um colaborador explicou de onde vem essa aleatoriedade. Sobre resultados não reprodutíveis com semente fixa, ele escreveu que "*many of the operations, most importantly the gradient passes, use CUDA atomics to accumulate gradients. These are inherently nondeterministic*" e que "*floating-point addition which is in the gradient passes does not produce the same result when executed in a different order*" (Maturk, 2024).

Em junho de 2026, um engenheiro que declara vínculo com a AMD registrou, num *pull request* que porta a gsplat para ROCm e HIP, que "*the larger atomic count changes float accumulation order and pushed the v_viewmats gradient past gsplat's own test tolerance*" (Daily, 2026). ROCm é a plataforma de computação em GPU da AMD, e HIP (*Heterogeneous-compute Interface for Portability*), a sua interface de programação.

Em outubro de 2026, com as séries D0 a D4b já concluídas, um contribuidor externo propôs ao VkSplat a correção de um defeito no backward do SSIM, relatando efeito visível no treino com outra placa AMD e outro driver (Van Holland, 2026). A seção 6.4 discute esse defeito.

Nenhuma dessas fontes mede a dispersão na configuração padrão com intervalo de confiança; só o relato de 2023 traz números de repetições, obtidos com hiperparâmetros alterados e reportados apenas pelos extremos.

## 3.2 Trabalhos de 3DGS que reportam dispersão entre execuções

Três trabalhos próximos reportam dispersão entre execuções de forma quantitativa. O Quadro 2 compara o que cada um controla.

O artigo do VkSplat afirma que, "*since 3DGS training is stochastic*", cada cena foi treinada cinco vezes com cada método, e que as métricas foram reportadas com intervalo de confiança de 90% (Chen; Ibrahim; Liu, 2026, seção 5.1). O artigo não declara a semente. No código distribuído, a semente da GPU é fixa, e o embaralhamento das imagens no script Python não é semeado (seção 4.5.1). Se aquelas execuções usaram o código como distribuído, o intervalo publicado mistura a variação da ordem das imagens com o não-determinismo de execução.

O NerfBaselines mostra que pequenas diferenças de protocolo de avaliação podem inflar artificialmente o desempenho dos métodos (Kulhanek; Sattler, 2025). A primeira versão declarava: "*For all methods, we fix random seeds to match the official implementations*" (Kulhanek; Sattler, 2024, seção 3). A segunda passou a reportar "*the standard deviation computed over four independent trainings of each method*" (Kulhanek; Sattler, 2025, seção 5.1), com desvios de 0,02 a 0,03 dB no PSNR médio do 3DGS e da gsplat no Mip-NeRF 360, e não menciona sementes. Se essas execuções herdaram as sementes fixas da primeira versão, o NerfBaselines já mediu dispersão a semente fixa em 3DGS estático; o artigo não permite decidir.

O FreeTimeGS++, sobre 3DGS dinâmico (4DGS), relata dez execuções por cena com sementes diferentes (Lee et al., 2026, seção 4.4 e apêndice A). Para avaliar um módulo de correção de cor, os autores escrevem que "*we fix the initialization and repeat optimization under the same protocol*" (Lee et al., 2026, seção 5.3). A variação é atribuída a "*small stochastic differences*" (Lee et al., 2026, seção 4.4), sem investigação de mecanismo, e a intervenção é fotométrica. Nas versões consultadas, nem o NerfBaselines nem o FreeTimeGS++ mencionam operações atômicas, não-determinismo, determinismo, associatividade ou ponto flutuante.

Quadro 2 – Trabalhos de 3DGS que reportam dispersão entre execuções e este trabalho

| Trabalho | Objeto | Execuções | Estatística reportada | Semente | Causa atribuída | Intervenção sobre a variação |
|---|---|---|---|---|---|---|
| Chen, Ibrahim e Liu (2026) | 3DGS estático | 5 por cena e método | IC de 90% | não declarada | "treino estocástico" | nenhuma |
| Kulhanek e Sattler (2025) | NeRF e 3DGS estáticos | 4 por método | média ± desvio-padrão sobre a média das cenas | não declarada na versão 2; fixa na versão 1 | não discutida; o foco é o protocolo de avaliação | nenhuma |
| Lee et al. (2026) | 4DGS dinâmico | 10 por cena | média ± desvio-padrão, distribuição | variável (a execução $r$ usa a semente $S + r$), com inicialização fixa num experimento | "*small stochastic differences*" | correção de cor (fotométrica) |
| Este trabalho | 3DGS estático, uma cena | 10 a 30 por degrau | mediana, IQR, amplitude, IC da mediana, fração de pares | fixa na GPU; ordem das imagens semeada a partir de D1 | acumulação atômica em `float32`, por ablação | acumulação inteira em ponto fixo (numérica) |

Fonte: elaborado pelo autor (2026), a partir de Chen, Ibrahim e Liu (2026), Kulhanek e Sattler (2024, 2025) e Lee et al. (2026).

## 3.3 Determinismo e variância em aprendizado de máquina

A documentação do PyTorch adverte que resultados completamente reprodutíveis não são garantidos entre versões ou plataformas e oferece um modo determinístico, ressalvando que "*deterministic operations are often slower than nondeterministic operations*" (PyTorch Contributors, 2026). O rasterizador do 3DGS, um *kernel* próprio, fica fora do alcance desse modo.

Zhuang et al. (2021) mediram, no treino de redes neurais, o não-determinismo que vem das ferramentas, e não do algoritmo. A acurácia média quase não muda, mas o desempenho em partes da distribuição dos dados varia bem mais, e garantir o determinismo chegou a custar 746% de sobrecarga de tempo numa das GPUs estudadas. Para Summers e Dinneen (2021), mudar um bit dos parâmetros iniciais já leva a modelos muito diferentes. Bouthillier et al. (2021) mostraram que a variância da amostragem dos dados, da inicialização e dos hiperparâmetros pode mudar as conclusões de *benchmarks*.

Em computação de alto desempenho, Hoefler e Belli (2015) levantaram 95 artigos e encontraram que a maioria reporta dados não determinísticos, mas "*only 15 mention some measure of variance*" e "*only two out of 95 papers report confidence intervals around the mean*" (Hoefler; Belli, 2015, p. 4). O levantamento é de outra área, mas mostra que reportar médias sem dispersão é prática comum em campos vizinhos.

## 3.4 Posicionamento deste trabalho

O fenômeno foi reconhecido publicamente em 2023 e atribuído à acumulação atômica em 2024 (seção 3.1), e o VkSplat, o NerfBaselines e o FreeTimeGS++ já relatam a dispersão entre execuções de 3DGS com estatística declarada. O trabalho não descobriu o fenômeno e não é o primeiro a quantificar essa dispersão.

Nenhuma das fontes localizadas declara fazer o que a seção 1.3 lista como contribuição. Elas não separam o código como distribuído de uma configuração com a ordem das imagens semeada, não contam os pares de execuções acima de um limiar tirado da literatura e não removem as fontes de não-determinismo uma a uma. Também não intervêm no mecanismo numérico nem testam a estabilidade do treino com uma perturbação controlada. A acumulação em ponto fixo usada na intervenção, por sua vez, não é uma contribuição algorítmica: é uma versão simplificada de técnicas já conhecidas (seção 2.3).

Em comparação com o FreeTimeGS++, este trabalho trata de 3DGS estático, e não dinâmico, mantém a semente fixa, com a ordem das imagens semeada a partir de D1, investiga uma causa numérica e faz uma intervenção também numérica, e não fotométrica. Quanto ao NerfBaselines, não é possível saber se as sementes estavam fixas, e por isso não se sabe se a dispersão que ele publica é a de semente fixa. D0 é a série mais próxima dos intervalos publicados pelo VkSplat, porque, pela leitura do código, os dois misturam a ordem das imagens com o não-determinismo de execução. Mesmo assim, não é uma replicação: as imagens, o hardware e o número de execuções são outros (seções 3.2 e 4.3).
