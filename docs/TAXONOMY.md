# TAXONOMY.md — vocabulário canônico de áreas

> Orçamento-alvo: ≤1.600 bytes. Toda feature de `docs/features/` DEVE corresponder a uma área daqui (R.4).
> Área nova = confirmação explícita do usuário (R.13). Namespaces com `/` (ex.: `api/auth`).
> Formato por linha: `- <area> — definição 1 linha (aliases proibidos: x→area)`

## Áreas

- archive — busca, download e cache no MAST, mais o parser de ID de dataset (aliases proibidos: mast→archive, download→archive, ids→archive)
- io — abrir ASDF do Roman (L1/L2/L3) e converter para FITS (aliases proibidos: asdf→io, convert→io, fits→io)
- viz — stretch, normalização e pré-visualização PNG (aliases proibidos: preview→viz, png→viz)
- cli — linha de comando `roman` (aliases proibidos: comandos→cli)
