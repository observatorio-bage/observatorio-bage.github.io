# Observatório de Bagé

Site do Observatório de Bagé – Geointeligência e Sustentabilidade (antes BAGÉ+), programa de pesquisa, ensino e extensão da Unipampa sobre o município de Bagé (RS).

## Como atualizar

O conteúdo fica em arquivos de texto na pasta `dados/`. Não é preciso mexer em HTML.

| Para mudar | Edite |
| --- | --- |
| Projetos | `dados/projetos.yml` |
| Publicações | `dados/publicacoes.yml` |
| Equipe, história, novidades, parceiros e contato | `dados/site.yml` |
| Textos dos eixos | `dados/eixos.yml` |
| Indicadores | `dados/indicadores.yml` |
| Eventos climáticos extremos e maiores chuvas | `dados/eventos.yml` (todo evento precisa de fonte) |
| Arquivos para baixar e explicação dos campos | `dados/camadas.yml` e `estatico/dados/` (as planilhas são geradas sozinhas) |
| Imagem de abertura | `estatico/img/abertura.png` |

O aviso que aparece junto aos botões de um projeto vem do campo `aviso`, em `dados/projetos.yml`. O arquivo de verificação do Google Search Console é gerado a partir de `google_verificacao`, em `dados/site.yml`.

As imagens ficam em `estatico/img/` (o site gera sozinho as versões leves), os modelos das páginas em `modelos/` e os ícones em `icones/`.

A cada envio para o ramo `main`, o GitHub gera e publica o site. Em Settings > Pages, a opção Source deve estar em "GitHub Actions".

O endereço vem do repositório. Um repositório chamado `<organização>.github.io` publica em `https://<organização>.github.io/`. Com outro nome, o nome do repositório entra no fim do endereço.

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
