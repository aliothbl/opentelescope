# SPEC-20261208-1848: Núcleo do roman-explorer

**Status:** active
**Porte:** G
**Owner:** @aliothbl
**Criada:** 2026-12-08 18:48
**Ativada:** 2026-12-08 18:48
**Concluída:** —
**Pausada em:** —
**Commit final:** —
**Keywords:** roman, mast, asdf, fits, wfi, astroquery, roman_datamodels, preview
**Features:** archive, io, viz, cli
**Branch:** feat/roman-explorer-nucleo
**Programa:** —
**Workspace:** —
**Origem:** usuário em 2026-12-08 18:48
**Resumo:** Núcleo do pacote Python roman-explorer: buscar e baixar imagens WFI do Roman no MAST, abrir ASDF, gerar PNG e converter para FITS, por API e CLI.

## Objetivo

Os dados do Roman saem no MAST em ASDF, um formato pouco suportado pelas ferramentas de astronomia do dia a dia. O núcleo do roman-explorer resolve de ponta a ponta o caminho "ID do MAST → arquivo local → resumo → PNG → FITS que abre no DS9", por uma API Python simples e pela CLI `roman`. É a base sobre a qual entram depois os módulos de cores e de catálogos.

## Escopo

**DENTRO:**
- Pacote `src/roman_explorer/` com `pyproject.toml` (Python ≥ 3.11, uv), extras `color`/`catalog` declarados mas vazios.
- `ids.py`: parser do ID de dataset (`r0000101001001001001_0002_wfi01_f158`) para dataclass.
- `archive.py`: `search` (alvo, coordenadas, programa, filtro, nível) e `download` com cache, retry com backoff, timeout configurável, cache de buscas de 24 h e `MAST_API_TOKEN` opcional.
- `io.py`: `open_image` para L2 (`ImageModel`) e L3 (`MosaicModel`) expondo data/err/dq/wcs/meta; `summary`; L1 só metadados.
- `viz.py`: `preview` (asinh, percentis, eixos RA/Dec) e `save_png` (dq ruim = transparente).
- `convert.py`: `to_fits` com SCI/ERR/DQ, WCS SIP aproximado e metadados principais no cabeçalho.
- `cli.py` (typer): `search`, `download`, `info`, `preview`, `to-fits`.
- Testes offline com ASDF sintético (`maker_utils`), MAST simulado, `@pytest.mark.remote` para rede real; CI do projeto (ruff, mypy, pytest em 3.11 e 3.12); README e LICENSE.

**FORA:**
- `color.py` e `catalog.py` (SPECs próprias, depois do portão "ID real até FITS").
- Redução a partir de L1 (papel do `romancal`), espectroscopia (grism/prisma), interface web.
- Notebook de introdução (entra com a primeira imagem real usada como exemplo, se o PRD decidir).

## Invariantes

- NUNCA versionar dados: `data/`, `*.asdf` e `*.fits` ficam no `.gitignore`.
- NUNCA a suíte padrão de testes acessa a rede; só testes `remote`, rodados à mão.
- NUNCA gravar o token do MAST em disco, log ou repositório; só ler de `MAST_API_TOKEN`.
- SEMPRE funções públicas recebem e devolvem tipos simples (Path, ndarray, Table).

## Implementação

Layout `src/`, um módulo por responsabilidade. `archive` encapsula `astroquery.mast.Observations` com `obs_collection="ROMAN"` e `tenacity`; `io` encapsula `roman_datamodels.open`; `viz` usa `astropy.visualization` + matplotlib; `convert` usa `astropy.io.fits` + aproximação SIP do `gwcs`; `cli` é uma camada fina sobre as funções públicas. Detalhe e versões fixadas no techspec.md.

### Modelo de dados

| Entidade | Campos / mudança |
|---|---|
| DatasetId | programa, plano, pass, segmento, observação, visita, exposição, detector (wfi01–wfi18), filtro |
| RomanImage | data, err, dq, wcs, meta, nível (L1/L2/L3), unidade |
| Cache | diretório configurável; buscas com validade de 24 h; arquivos pulados se mesmo tamanho |

<!-- Alternativas: usar romancal para abrir arquivos — rejeitado: dependência pesada e o núcleo não reduz dados; FITS como formato interno — rejeitado: perde gwcs e metadados do ASDF. -->

## Riscos

- Busca do Roman no MAST dá timeout sob carga — mitigação: retry com backoff, timeout configurável e cache de buscas e arquivos.
- `roman_datamodels` e `asdf` mudam com frequência e quebram compatibilidade — mitigação: versões fixadas no primeiro commit de código e CI que acusa a quebra.
- A aproximação SIP do gwcs pode errar nas bordas do detector — mitigação: medir o erro no teste e registrar o limite no README.
- Pouco dado público no começo da missão (início científico em 2027-01-01) — mitigação: testes com ASDF sintético; um ID real escolhido no PRD para o teste manual.

## Sinais de sucesso

- Partindo de um ID real do MAST, você chega a um PNG e a um FITS que abre no DS9 com coordenadas corretas, sem escrever código.

## Critério de aceite

- [ ] `ids.parse_id` decompõe IDs válidos e rejeita inválidos com erro claro | verify: `uv run pytest tests/test_ids.py`
- [ ] `archive.search`/`download` aplicam filtros, cache e retry (MAST simulado) | verify: `uv run pytest tests/test_archive.py`
- [ ] `io.open_image` abre L2 e L3 sintéticos e expõe data/err/dq/wcs/meta | verify: `uv run pytest tests/test_io.py`
- [ ] `viz.save_png` gera PNG com dq ruim transparente | verify: `uv run pytest tests/test_viz.py`
- [ ] `convert.to_fits` grava SCI/ERR/DQ com WCS e metadados | verify: `uv run pytest tests/test_convert.py`
- [ ] CLI `search`, `download`, `info`, `preview`, `to-fits` funcionam sobre fixtures | verify: `uv run pytest tests/test_cli.py`
- [ ] Lint e tipos limpos | verify: `uv run ruff check . && uv run mypy src`
- [ ] A partir de um ID real, `download → info → preview → to-fits` rodam em sequência e o FITS abre no DS9 com coordenadas corretas | evidence: manual @aliothbl
