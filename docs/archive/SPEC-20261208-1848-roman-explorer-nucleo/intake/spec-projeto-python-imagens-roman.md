# Spec: projeto Python para imagens do Roman

Dec 8, 2026 · @Alioth

## Visão geral

O projeto é um pacote Python, provisoriamente chamado `roman-explorer`, que busca, baixa, abre, visualiza e converte imagens do Nancy Grace Roman Space Telescope. O núcleo resolve o fluxo básico de ponta a ponta; composições coloridas e catálogos de fontes entram como módulos opcionais depois.

Objetivos do núcleo:

- Buscar observações do Roman no MAST por alvo, coordenadas, programa ou filtro, e baixar os arquivos com cache local.
- Abrir arquivos ASDF do Roman (níveis L1, L2 e L3) e expor dados, máscara de qualidade, incerteza e WCS de forma simples.
- Gerar pré-visualizações PNG com bom contraste, a partir do Python ou da linha de comando.
- Converter imagens ASDF para FITS, para uso em DS9, Aladin, SAOImage ou outras ferramentas.

Fora do escopo inicial: redução de dados a partir do nível L1 (isso é o papel do pipeline oficial `romancal`), espectroscopia (grism e prisma) e interface web.

## Contexto dos dados

O Roman foi lançado em 30 de agosto de 2026, as primeiras imagens saíram em 7 de dezembro e a operação científica começa em 1º de janeiro de 2027. Os dados do instrumento WFI ficam no MAST, em formato ASDF, com toda a informação sob o atributo `roman` no topo do arquivo ([Roman Data Handbook](https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast)).

| Nível | Conteúdo | Prazo no MAST | Uso no projeto |
| --- | --- | --- | --- |
| L1 | Rampas brutas, sem calibração | até 24 h | Só leitura de metadados |
| L2 | Imagens de taxa calibradas, por detector | até 48 h | Principal: visualizar e converter |
| L3 | Mosaicos | versão prompt em até 5 dias | Principal: imagens grandes e coloridas |
| L4 | Catálogos de fontes | versão prompt em até 7 dias | Comparação no módulo de catálogos |

Formas de acesso: o formulário Roman WFI Search do MAST (com limite de download), o `astroquery.mast` em Python, a API REST do MAST para consultas grandes e buckets na nuvem ([Cloud Access](https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast/cloud-access)).

IDs de dataset seguem o padrão `r0000101001001001001_0002_wfi01_f158`: programa, plano, pass, segmento, observação, visita, exposição, detector (`wfi01` a `wfi18`) e filtro (`f158`). O programa 1004 é o Galactic Plane Survey. O projeto deve ter um parser para esse ID.

Risco conhecido: a busca do Roman no MAST está no ar, mas dá timeout sob carga alta nesta fase inicial. O cliente precisa de retry com backoff, timeout configurável e cache local de resultados de busca e de arquivos.

## Stack e dependências

Python 3.11 ou mais novo, empacotado com `pyproject.toml` e gerenciado com `uv` (ou `pip` + `venv`).

| Pacote | Papel | Onde entra |
| --- | --- | --- |
| `roman_datamodels` | Abre e valida arquivos ASDF do Roman (`ImageModel`, `MosaicModel`) | Núcleo |
| `asdf`, `asdf-astropy` | Leitura ASDF de baixo nível e tipos do Astropy | Núcleo |
| `gwcs` | WCS geral usado pelo Roman | Núcleo |
| `astroquery` | Busca e download no MAST | Núcleo |
| `astropy` | Coordenadas, unidades, FITS, `visualization` (stretch e normalização) | Núcleo |
| `numpy` | Arrays | Núcleo |
| `matplotlib` | Pré-visualizações PNG | Núcleo |
| `typer` | Linha de comando | Núcleo |
| `tenacity` | Retry com backoff para o MAST | Núcleo |
| `reproject` | Reprojetar filtros na mesma grade para cores | Opcional: cores |
| `photutils`, `sep` | Detecção e fotometria de fontes | Opcional: catálogos |
| `pytest`, `ruff`, `mypy` | Testes, lint, tipos | Desenvolvimento |

As versões exatas devem ser fixadas no primeiro commit, conferindo a compatibilidade entre `roman_datamodels` e `asdf`, que muda com frequência. Os módulos opcionais ficam como extras: `pip install roman-explorer[color,catalog]`.

## Estrutura do repositório

Layout `src/`, um módulo por responsabilidade, para que cada parte seja testada isoladamente.

```
roman-explorer/
├── pyproject.toml
├── README.md
├── LICENSE
├── .github/workflows/ci.yml
├── src/roman_explorer/
│   ├── __init__.py
│   ├── config.py        # diretório de cache, timeouts, token do MAST
│   ├── ids.py           # parser do ID de dataset
│   ├── archive.py       # busca e download no MAST, retry e cache
│   ├── io.py            # abrir ASDF, extrair data/err/dq/wcs/meta
│   ├── viz.py           # stretch, normalização, PNG
│   ├── convert.py       # ASDF para FITS
│   ├── cli.py           # comandos `roman ...`
│   ├── color.py         # opcional: composições RGB
│   └── catalog.py       # opcional: detecção e fotometria
├── tests/
│   ├── conftest.py      # gera ASDF sintético pequeno
│   └── test_*.py
├── notebooks/
│   └── 01_primeiras_imagens.ipynb
└── data/                # ignorado no git; cache local
```

O diretório `data/` e qualquer `*.asdf` ou `*.fits` entram no `.gitignore`, porque um único arquivo L2 tem dezenas de MB.

## Núcleo

O núcleo tem cinco módulos e uma linha de comando. Cada função pública recebe e devolve tipos simples (caminhos, arrays, `astropy.table.Table`), para funcionar tanto em notebook quanto em script.

### archive.py: busca e download

- `search(target=None, ra=None, dec=None, radius="3 arcmin", program=None, filter=None, level="L2") -> Table`: consulta o MAST via `astroquery.mast.Observations`, filtrando `obs_collection="ROMAN"`.
- `download(products, dest=None) -> list[Path]`: baixa para o cache e pula arquivos que já existem com o mesmo tamanho.
- Retry com backoff exponencial (3 a 5 tentativas, de 2 s a 60 s) em timeout e em erros HTTP 5xx.
- Cache de resultados de busca em disco por 24 h, para não repetir consultas pesadas.
- Token do MAST opcional, lido de `MAST_API_TOKEN`, para dados com período exclusivo.

### ids.py: parser de ID

- `parse_id("r0000101001001001001_0002_wfi01_f158")` devolve um dataclass com programa, visita, exposição, detector e filtro.
- Usado para nomear arquivos de saída e agrupar exposições por filtro.

### io.py: abrir arquivos

- `open_image(path) -> RomanImage`: usa `roman_datamodels.open` e expõe `data`, `err`, `dq`, `wcs` e `meta`, para L2 (`ImageModel`) e L3 (`MosaicModel`).
- Converte `Quantity` para array com unidade registrada, e aplica a máscara de `dq` quando pedido.
- `summary(path)`: imprime filtro, detector, tempo de exposição, coordenadas do centro e tamanho.

### viz.py: visualização

- `preview(image, stretch="asinh", percentiles=(0.5, 99.5), cmap="gray") -> Figure`, com eixos em RA e Dec pelo WCS quando disponível.
- `save_png(image, path, size=2048)`: PNG reduzido para compartilhar, sem eixos.
- Pixels marcados como ruins em `dq` aparecem como transparentes.

### convert.py: ASDF para FITS

- `to_fits(path, out=None)`: grava extensões SCI, ERR e DQ, com o WCS aproximado como cabeçalho FITS (o gwcs gera uma aproximação SIP).
- Copia para o cabeçalho os metadados principais: filtro, detector, tempo de exposição, programa e data de observação.

### cli.py: linha de comando

| Comando | O que faz |
| --- | --- |
| `roman search --target "M31" --filter f158` | Lista observações |
| `roman search --program 1004 --level L3` | Lista mosaicos do Galactic Plane Survey |
| `roman download <ID ou tabela>` | Baixa para o cache |
| `roman info <arquivo>` | Mostra o resumo do arquivo |
| `roman preview <arquivo> -o img.png` | Gera PNG |
| `roman to-fits <arquivo>` | Converte para FITS |

Critério de pronto do núcleo: a partir de um ID real do MAST, os comandos `download`, `info`, `preview` e `to-fits` rodam em sequência, e o FITS abre no DS9 com coordenadas corretas.

## Módulos opcionais

Os dois módulos abaixo dependem do núcleo e só entram depois que ele estiver pronto. A ordem entre eles depende do seu objetivo (ver perguntas em aberto).

### color.py: composições coloridas

- `rgb(red, green, blue, stretch="asinh", Q=8) -> ndarray`: combina três filtros (por exemplo F184, F146 e F106, do mais vermelho para o mais azul) com `astropy.visualization.make_rgb` ou `make_lupton_rgb`.
- Antes de combinar, reprojeta as imagens na mesma grade com `reproject`, usando o WCS da imagem de referência.
- Prefere mosaicos L3, porque imagens L2 cobrem só um detector e têm bordas desalinhadas entre filtros.
- Comando: `roman color r.asdf g.asdf b.asdf -o rgb.png`.
- Critério de pronto: uma composição de três filtros de uma mesma região sem desalinhamento visível entre as cores.

### catalog.py: catálogos de fontes

- `detect(image, nsigma=5) -> Table`: estima o fundo e detecta fontes com `photutils` (ou `sep`, mais rápido).
- `photometry(image, sources, radius="0.3 arcsec")`: fotometria de abertura, com RA e Dec pelo WCS e magnitudes AB a partir das unidades do arquivo.
- `crossmatch(table, other)`: compara com o catálogo L4 oficial do MAST ou com Gaia via `astroquery`.
- Saída em ECSV ou Parquet, mais um PNG com as fontes marcadas.
- Critério de pronto: posições batem com Gaia em menos de 0,05 arcsec de mediana em um campo de teste.

## Qualidade

Os testes rodam sem rede e sem arquivos grandes; o acesso real ao MAST fica num grupo separado, rodado só à mão.

- Testes unitários com `pytest`, usando arquivos ASDF sintéticos pequenos (por exemplo 256 × 256 pixels) gerados em `conftest.py` com as fábricas de modelos do `roman_datamodels` (`roman_datamodels.maker_utils`).
- Chamadas ao MAST simuladas com respostas gravadas; testes com rede real marcados `@pytest.mark.remote`.
- GitHub Actions: lint com `ruff`, tipos com `mypy` e testes em Python 3.11 e 3.12, a cada push e pull request.
- README com instalação, um exemplo de 10 linhas e a lista de comandos; um notebook de introdução com uma imagem real.
- Licença sugerida: BSD-3-Clause, a mesma do ecossistema Astropy e STScI.

## Roadmap

O trabalho vai em quatro fases, sem datas fixas. As fases 1 e 2 formam o núcleo; as fases 3 e 4 só começam depois que um ID real roda do download até o FITS.

&#91;embedded content: roadmap · 4 fases, 1 portão\]

Cores e catálogos são independentes entre si: a ordem depende da resposta sobre o objetivo principal.

## Perguntas em aberto

- [ ] Qual é o objetivo principal: imagens coloridas para divulgação, catálogos de estrelas ou análise científica? Isso define a ordem das fases 2 e 3.
- [ ] Há um alvo ou programa preferido (por exemplo o Galactic Plane Survey, programa 1004) para usar como dado de teste?
- [ ] O nome `roman-explorer` serve, ou prefere outro?
- [ ] O pacote será publicado no PyPI ou fica só para uso próprio?
- [ ] Vai rodar no seu computador ou no Roman Research Nexus (ambiente em nuvem do STScI, com acesso direto aos buckets)?
- [ ] Repo público ou privado, e qual licença?
