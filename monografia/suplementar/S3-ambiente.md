# MATERIAL SUPLEMENTAR S3 – AMBIENTE DE EXECUÇÃO

## S3.1 Máquina, sistema e driver

A máquina, o sistema e o driver estão descritos na Tabela 2 (seção 4.4). A enumeração de dispositivos do VkSplat, registrada no início de cada log, lista a RX 9070 XT como viável e o rasterizador por software `llvmpipe` como não viável, por ter subgrupos de 8 invocações, abaixo das 32 exigidas. O próprio VkSplat, portanto, não seleciona o `llvmpipe`; ainda assim, o dispositivo foi fixado no executor e conferido em todas as execuções.

O RADV emite, ao ser carregado, o aviso de que não é uma implementação Vulkan conformante, ao mesmo tempo em que reporta versão de conformidade 1.4.0.0. O aviso indica que aquela compilação do driver não passou pela certificação formal da Khronos, e não que o driver esteja incorreto.

Tabela S3.1 – Versões de pacotes registradas no `ambiente.json` (estratos C, D e E)

| Pacote | Versão |
|---|---|
| `mesa-vulkan-drivers`, `libgl1-mesa-dri`, `mesa-libgallium`, `libegl-mesa0`, `libglx-mesa0` | 25.2.8-0ubuntu0.24.04.2 |
| `libvulkan1` | 1.3.275.0-1build1 |
| `libdrm-amdgpu1`, `libdrm2` | 2.4.125-1ubuntu0.1~24.04.2 |
| `libc6` | 2.39-0ubuntu8.9 |
| `python3.12`, `libpython3.12t64` | 3.12.3-1ubuntu0.17 |
| kernel | `7.0.0-31-generic` |

Fonte: elaborado pelo autor (2026), a partir de `dados/D4b/run000/ambiente.json`; os mesmos valores constam de todos os `ambiente.json` dos estratos C, D e E.

## S3.2 Cronologia do ambiente de software

A sequência abaixo foi reconstruída em 2026-09-21 a partir do histórico de pacotes (`/var/log/dpkg.log`, `/var/log/apt/history.log`) e da lista de boots do sistema, registrada no caderno de campo:

a) em 2026-08-25, o inventário de ambiente registra `mesa-vulkan-drivers` 25.2.8-0ubuntu0.24.04.2 e kernel `7.0.0-30-generic`;

b) em 2026-09-09 às 11:28, a atualização automática instalou o kernel `7.0.0-31-generic`; o kernel novo só passou a valer no boot seguinte;

c) o boot que durou de 2026-09-08 21:24 a 2026-09-10 07:47 contém 70 das primeiras 80 execuções (D0, D1 e D2 até `run019`, e D3 até `run009`), todas com o kernel `-30`;

d) o boot iniciado em 2026-09-20 22:24 já usava o kernel `-31`; nele correram D3 `run010` a `run019`;

e) em 2026-09-21 às 06:36, a atualização automática atualizou `libc6` (de 8.8 para 8.9) e o Python 3.12 (da revisão 0.15 para 0.17), entre outros pacotes sem relação com o *pipeline* gráfico;

f) no mesmo dia, as unidades de atualização automática foram desativadas com `systemctl mask` (`unattended-upgrades.service`, `apt-daily.timer` e `apt-daily-upgrade.timer`), e o orquestrador passou a gravar `ambiente.json` por execução;

g) na janela de 2026-09-09 a 2026-09-21, o histórico não registra nenhuma transação de pacotes do Mesa, do *loader* Vulkan, da `libdrm` ou das bibliotecas GL.

Quadro S3.1 – Estratos de ambiente por série

| Estrato | Definição | D0 | D1 | D2 | D3 | D4 | D4b | H3b | Placebo |
|---|---|---|---|---|---|---|---|---|---|
| A | kernel `-30`, `libc6` 8.8, sem `ambiente.json` | 20 | 20 | 20 | 10 | — | — | — | — |
| B | kernel `-31`, `libc6` 8.8, sem `ambiente.json` | — | — | — | 10 | — | — | — | — |
| C | kernel `-31`, `libc6` 8.9, boot `1a08d41c` | 10 | 10 | 10 | 10 | — | — | — | — |
| D | idem, boot `8d0e782c` | — | — | — | — | 10 | — | — | — |
| E | idem, boot `d6ccf370` | — | — | — | — | — | 10 | 10 | 3 |

Fonte: elaborado pelo autor (2026), a partir dos `env.json` e `ambiente.json` das execuções e do caderno de campo (2026-09-21 e 2026-09-22).

Nota: a versão da `libc6` nos estratos A e B vem do histórico de pacotes, e não de registro por execução.

## S3.3 Itens de ambiente não registrados

Três itens não foram registrados por execução e ficam declarados: a versão da biblioteca GLM usada na compilação do módulo (o `setup.py` usa a do sistema, se houver, ou clona uma versão fixa); as versões do PyTorch e do `torchmetrics` instaladas no ambiente virtual e usadas na avaliação [CONFIRMAR: versões instaladas no ambiente virtual da máquina de execução]; e o hash do arquivo `360_v2.zip`, previsto no pré-registro (§3) e não preenchido. O arquivo baixado tem 12.535.427.936 bytes, com data de modificação de 2022-03-28 no servidor de origem.
