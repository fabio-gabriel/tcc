# MATERIAL SUPLEMENTAR S2 – TOOLCHAIN, COMMITS E VERIFICAÇÕES

## S2.1 Commits do código experimental

Os degraus vivem no fork `github.com/fabio-gabriel/vksplatTCC`, ramo `tcc-base`, em cadeia linear a partir do commit do repositório original, cada um com uma tag leve. A coincidência entre cada tag e o campo `vksplat_commit` de todos os `env.json` da série correspondente foi conferida (material suplementar S1).

Quadro S2.1 – Commits do repositório original e do fork

| Identificação | Commit completo | Conteúdo |
|---|---|---|
| repositório original (`harry7557558/vksplat`) | `b3ad2b048918496616e0e9346e35c606d813ab55` | base auditada |
| D0 | `3a5c0d97a6790e07ebd011a116d4d016c957ab9f` | executor `tcc_runner.py` e script auxiliar; nenhuma alteração do treino |
| D1 | `4cb921a82f686c68578978bdeb215057935ae048` | semente do embaralhamento das imagens |
| D2 | `b395759efaeff12846aca49af1e8c9ca1aab02ac` | escalonamento do backward desligado |
| D3 | `d222c47182f5917be0cc209f19d3257e1ebad17e` | reordenação Morton desligada |
| D4 | `22560858b0f23586176ea3bf03907c607d8c944f` | acumulação inteira em ponto fixo no backward `per_splat` (2026-09-30 19:09) |
| D4b | `8942107f13e70e2cad6bcf9fe29630568a6565d7` | escala e limite por termo da cônica (2026-10-15 19:43) |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §3.1, §11.11 e §11.13 e do clone do fork.

O teste de estágios usou dois commits de diagnóstico, um sobre D3 e outro sobre D4, que acrescentam apenas dois métodos ao binding Python (`experimentos/patches/estagios_bindings.patch`, SHA-256 iniciado por `f44cd7c9`); nenhum `.slang` nem `.spv` difere das tags.

## S2.2 Compilador de *shaders*

Os `.spv` de D4 e D4b foram compilados com o Slang 2026.2.1: tag `v2026.2.1`, publicada em 2026-02-12, commit `ae33f43e4c23c683895888b997150a7a2a1c9161`; pacote `slang-2026.2.1-linux-x86_64.tar.gz`, com 70.742.686 bytes e SHA-256 `c2a05fa8643d45acf4662d7d18925ee239b16ba934da310c6cfece77dafe1927`, conferido contra o resumo publicado na página da versão (Shader-Slang, 2026). O README do commit-base informa que os *shaders* foram testados com essa versão (Vksplat, 2026). A instalação ficou fora dos diretórios do sistema, e a biblioteca carregada pelo compilador foi conferida, sem `LD_LIBRARY_PATH` definido. As opções foram as do repositório original: `-stage compute -O -fp-mode fast -line-directive-mode none`, com `-target spirv`.

O teste T0 (relatório em `dados/toolchain/reproducao.json`, gerado em 2026-09-25T21:01:26Z) recompilou as fontes inalteradas de D3 nos 41 *jobs* Slang. Os 41 binários saíram idênticos byte a byte aos versionados, incluindo os 16 dos grupos alterados por D4, com tamanhos de 1.624 a 148.488 bytes, código de retorno 0 e nenhuma saída do compilador. O resultado mostra que o compilador usado gera os mesmos bytes que os versionados para essas fontes; não mostra que o repositório original usou a mesma versão.

## S2.3 Verificações de D4 e D4b

As verificações foram feitas por `experimentos/compilar_d4.py` e `experimentos/compilar_d4b.py`, que inspecionam os binários SPIR-V com `experimentos/inspecionar_spirv.py`. Os códigos de instrução usados pelo inspetor foram conferidos na especificação SPIR-V 1.6, revisão 8, e na especificação do conjunto estendido GLSL.std.450.

Quadro S2.2 – Verificações antes das séries D4 e D4b

| Verificação | D4 (`dados/toolchain/verificacao_d4.json`) | D4b (`dados/toolchain/verificacao_d4b.json`) |
|---|---|---|
| V0: grade de *tiles* | não se aplica | 185 imagens de 1297 × 840; 82 × 53 = 4.346 *tiles* ≤ 8.192 |
| V1: árvore e commit | árvore do fork limpa; commit e tag no remoto | idem; pai = D4 |
| V2: arquivos alterados | em relação a D3: 3 `.slang`, o arquivo novo `d4_fixed_point.slang` e 3 `.spv` (`rasterize_backward_1`, `fused_projection_backward_optimizer`, `default_update_state`); os outros 13 `.spv` recompilados idênticos a D3 | em relação a D4: 2 `.slang` e 2 `.spv`; `default_update_state.spv` idêntico a D4 |
| V3: produtor (`rasterize_backward_1.spv`) | 9 `OpAtomicIAdd`, 0 `OpAtomicFAddEXT`, sem `SPV_EXT_shader_atomic_float_add`; em relação a D3, +9 `Round`, +9 `FClamp`, +9 `OpConvertFToS` | atômicos, `Round`, `FClamp` e `OpConvertFToS` iguais a D4 |
| V4: consumidores | sem atômico novo; `OpConvertSToF` de 8 para 17 no otimizador e de 1 para 3 em `UpdateState` | otimizador com atômicos e `OpConvertSToF` iguais a D4 |
| V5: constantes | não se aplica | produtor: saem 2¹⁸ e 2²⁰, entram 2³⁰ e ±262.143; otimizador: saem 2⁻¹⁸ e 2⁻²⁰, entra 2⁻³⁰; nenhuma outra constante muda |
| Compilação | 16 *jobs*, 0 falhas, 0 avisos | 16 *jobs*, 0 falhas, 0 avisos |

Fonte: elaborado pelo autor (2026), a partir de `dados/toolchain/` e de `pre-registro.md` §11.11 e §11.13.

O compilador emitiu `Round`, e não `RoundEven`, para o arredondamento. A especificação GLSL.std.450 deixa a direção do desempate em 0,5 a critério da implementação, o que é irrelevante para a identidade de hash, porque qualquer regra fixa é determinística. Os SHA-256 dos dois `.spv` de D4b no commit são `9f1977b9…09d773880` (`rasterize_backward_1.spv`) e `498ec669…f1ad651c` (`fused_projection_backward_optimizer.spv`), iguais aos aprovados pelo verificador antes do commit.

Uma conferência independente, feita a partir de outra máquina sobre os objetos commitados no remoto, reproduziu V2 a V5 para D4b e confirmou, para D4, que as fontes eram idênticas às do rascunho e os binários tinham os SHA-256 aprovados.

## S2.4 Desvios operacionais de compilação (DV-5 a DV-7)

O Apêndice A só os menciona, porque reúne os desvios que afetam afirmações. No pré-registro, eles têm os códigos D-5 a D-7, renomeados aqui para não se confundirem com os degraus. Todos foram fixados em 2026-09-25, antes da série D4, e não alteram o código medido.

Quadro S2.3 – Desvios DV-5 a DV-7

| Código | O que o pré-registro dizia | O que valeu | Justificativa registrada |
|---|---|---|---|
| DV-5 | constantes e macro em `config.slang`; variante de `read_t3_float3` | arquivo novo `d4_fixed_point.slang`; `config.slang` e `utils.slang` intocados | evitar recompilar grupos de *shaders* alheios a D4 |
| DV-6 | recompilar com `compile_shaders.py` | `slangc` invocado diretamente, com o comando replicado | o script exige `glslc` e decide sozinho o que recompilar |
| DV-7 | *rebuild* de *shader* e C++ | só *shader* | D4 não altera C++; o orquestrador recompila o C++ de todo modo |

Fonte: elaborado pelo autor (2026), a partir de `pre-registro.md` §11.7.
