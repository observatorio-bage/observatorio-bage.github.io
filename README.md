# Observatório Bagé

Site do Observatório Bagé – Geointeligência e Sustentabilidade (antes BAGÉ+), programa de pesquisa, ensino e extensão da Unipampa sobre o município de Bagé (RS).

## Como atualizar

O conteúdo fica em arquivos de texto na pasta `dados/`. Não é preciso mexer em HTML.

| Para mudar | Edite |
| --- | --- |
| Projetos | `dados/projetos.yml` |
| Publicações | `dados/publicacoes.yml` |
| Notícias | `dados/noticias/`, um arquivo por notícia (veja abaixo) |
| Equipe, história, notas curtas, parceiros e contato | `dados/site.yml` |
| Textos dos eixos | `dados/eixos.yml` |
| Indicadores | `dados/indicadores.yml` |
| Eventos climáticos extremos e maiores chuvas | `dados/eventos.yml` (todo evento precisa de fonte) |
| Arquivos para baixar e explicação dos campos | `dados/camadas.yml` e `estatico/dados/` (as planilhas são geradas sozinhas) |
| Imagem de abertura | `estatico/img/abertura.jpg` |

O aviso que aparece junto aos botões de um projeto vem do campo `aviso`, em `dados/projetos.yml`. O arquivo de verificação do Google Search Console é gerado a partir de `google_verificacao`, em `dados/site.yml`.

As imagens ficam em `estatico/img/` (o site gera sozinho as versões leves), os modelos das páginas em `modelos/` e os ícones em `icones/`.

A cada envio para o ramo `main`, o GitHub gera e publica o site. Em Settings > Pages, a opção Source deve estar em "GitHub Actions".

O endereço vem do repositório. Um repositório chamado `<organização>.github.io` publica em `https://<organização>.github.io/`. Com outro nome, o nome do repositório entra no fim do endereço.

## Publicar uma notícia

Crie um arquivo em `dados/noticias/`. O nome do arquivo vira o endereço da página: `chuva-25-dezembro-2026.md` aparece em `noticias/chuva-25-dezembro-2026.html`. A página de notícias e a página inicial, que mostra as três mais recentes, são atualizadas sozinhas, pela data.

```
---
titulo: Título da notícia
data: 2027-01-15
autor: {nome: Nome de quem escreveu, papel: professor da Unipampa, email: nome@unipampa.edu.br}
resumo: Uma ou duas frases para a lista de notícias.
foto: nome-da-foto.jpg
---

Texto da notícia. Deixe uma linha em branco entre os parágrafos.
```

Só `titulo`, `data` e `resumo` são obrigatórios. Se o título ou o resumo tiver dois-pontos, ponha o texto entre aspas. Campos opcionais: `autor` (aparece junto da data e no fim do texto; `papel` e `email` podem faltar), `foto` (aparece na lista), `subtitulo`, `descricao` (para os buscadores), `abre` (parágrafo de abertura), `numeros` (faixa de destaques), `eixos`, `projeto` e `ficha` (coluna ao lado). O arquivo `chuva-25-dezembro-2026.md` usa todos.

No texto:

- Subtítulo: `## Subtítulo`
- Link: `[texto](projetos/geovias.html)` ou `[texto](https://...)`
- Imagem, guardada em `estatico/img/`: `![descrição para quem não vê](arquivo.png "Legenda com fonte e autoria")`
- Nota pequena ou quadro de aviso: escreva `{: .nota }` ou `{: .aviso }` na linha logo abaixo do parágrafo.

## Ver no computador

```bash
pip install -r requirements.txt
python build.py --servir
```

Depois, abra http://localhost:8000.

## Regras de conteúdo

- Só entram publicações já publicadas. Artigos em avaliação ficam de fora.
- Toda camada de dados traz fonte e licença.

## Fontes e licenças

- Vias: GeoVias Bagé-RS, com dados © colaboradores do OpenStreetMap, sob ODbL 1.0.
- Limites e indicadores do município: IBGE.
- Leaflet (BSD-2), ícones Lucide (ISC), fontes Montserrat e Open Sans (OFL).

A primeira versão do site foi feita por Lucas Moura Costa Alves em 2026.
