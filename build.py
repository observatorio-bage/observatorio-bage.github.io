"""Gera o site do Observatório Bagé em site/ a partir de dados/ e modelos/.

Uso:  python build.py            gera o site
      python build.py --servir   gera e abre em http://localhost:8000
"""
import csv, json, os, re, shutil, sys
from datetime import date
from functools import partial
from pathlib import Path
import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image

RAIZ = Path(__file__).parent
SAIDA = RAIZ / "site"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def ler(nome):
    return yaml.safe_load((RAIZ / "dados" / f"{nome}.yml").read_text(encoding="utf-8"))


def icone(nome):
    svg = (RAIZ / "icones" / f"{nome}.svg").read_text(encoding="utf-8")
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
    return Markup(svg.replace("<svg", '<svg aria-hidden="true"', 1))


def num(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def endereco_publico(definido):
    """Endereço do site: o de dados/site.yml ou, no GitHub Actions, o do próprio repositório."""
    if definido:
        return definido.rstrip("/") + "/"
    dono, _, repo = os.environ.get("GITHUB_REPOSITORY", "").lower().partition("/")
    if not repo:
        return ""
    base = f"https://{dono}.github.io/"
    return base if repo == f"{dono}.github.io" else f"{base}{os.environ['GITHUB_REPOSITORY'].split('/')[1]}/"


def ler_noticias():
    """Notícias de dados/noticias/: cabeçalho com os dados e, depois, o texto em Markdown."""
    itens = []
    for arq in sorted((RAIZ / "dados/noticias").glob("*.md")):
        partes = re.split(r"^---[ \t]*$", arq.read_text(encoding="utf-8-sig"), maxsplit=2, flags=re.M)
        if len(partes) < 3 or partes[0].strip():
            sys.exit(f"Notícia {arq.name}: o arquivo deve começar com o cabeçalho entre duas linhas ---")
        # O número não se separa da unidade na quebra de linha.
        partes = [re.sub(r"(\d) (mm|cm|m|km|ha)(?![\w])", "\\1\u00a0\\2", p) for p in partes]
        itens.append({**(yaml.safe_load(partes[1]) or {}), "id": arq.stem, "texto": partes[2], "link": f"noticias/{arq.stem}.html"})
    return itens


def corpo_da_noticia(texto, raiz):
    """Converte o texto da notícia em HTML, com figuras, tabelas e links internos no padrão do site."""
    html = markdown.markdown(texto, extensions=["tables", "attr_list", "sane_lists"])
    html = html.replace("<table>", '<div class="rolagem"><table class="campos">').replace("</table>", "</table></div>").replace("<th>", '<th scope="col">')

    def figura(m):
        attr = dict(re.findall(r'(\w+)="([^"]*)"', m[1]))
        with Image.open(RAIZ / "estatico/img" / attr["src"]) as im:
            largura, altura = im.size
        legenda = f"<figcaption>{attr['title']}</figcaption>" if attr.get("title") else ""
        return f'<figure><img src="{raiz}estatico/img/{attr["src"]}" width="{largura}" height="{altura}" loading="lazy" alt="{attr["alt"]}">{legenda}</figure>'

    html = re.sub(r'href="(?!https?:|mailto:|#)', f'href="{raiz}', html)
    return Markup(re.sub(r"<p><img ([^>]*?)/?></p>", figura, html))


def conferir(eixos, projetos, pubs, eventos, noticias):
    """Para a geração quando um cadastro aponta para algo que não existe."""
    ids_e, ids_p = {e["id"] for e in eixos}, {p["id"] for p in projetos}
    erros = []
    for p in projetos:
        if p.get("dentro_de") and p["dentro_de"] not in ids_p:
            erros.append(f"projeto {p['id']}: projeto desconhecido em dentro_de '{p['dentro_de']}'")
        for e in [p["eixo"], *p.get("outros_eixos", [])]:
            if e not in ids_e:
                erros.append(f"projeto {p['id']}: eixo desconhecido '{e}'")
        if p.get("imagem") and not (RAIZ / "estatico/img" / p["imagem"]).exists():
            erros.append(f"projeto {p['id']}: imagem não encontrada '{p['imagem']}'")
    for e in eixos:
        if e.get("imagem") and not (RAIZ / "estatico/img" / e["imagem"]).exists():
            erros.append(f"eixo {e['id']}: imagem não encontrada '{e['imagem']}'")
    galerias = [{"id": "eventos", **g} for g in [*eventos["eventos"], *eventos.get("galerias", [])]] + [{"id": e["id"], **g} for e in eixos for g in e.get("galerias", [])]
    for d in [*projetos, *eixos, *galerias]:
        for f in [*d.get("fotos", []), *(f for g in d.get("registros", []) for s in g["grupos"] for f in s["fotos"])]:
            if not (RAIZ / "estatico/img" / f["imagem"]).exists():
                erros.append(f"{d['id']}: foto não encontrada '{f['imagem']}'")
    for b in pubs:
        if b.get("projeto") and b["projeto"] not in ids_p:
            erros.append(f"publicação '{b['titulo']}': projeto desconhecido '{b['projeto']}'")
        if not b.get("projeto") and b.get("eixo") not in ids_e:
            erros.append(f"publicação '{b['titulo']}': informe um projeto ou um eixo válido")
        for e in b.get("outros_eixos", []):
            if e not in ids_e:
                erros.append(f"publicação '{b['titulo']}': eixo desconhecido '{e}'")
    for v in eventos["eventos"]:
        if not v.get("fontes"):
            erros.append(f"evento '{v['titulo']}': informe pelo menos uma fonte")
    for n in noticias:
        faltam = [c for c in ("titulo", "data", "resumo") if not n.get(c)]
        if faltam:
            erros.append(f"notícia {n['id']}: falta preencher {', '.join(faltam)}")
        elif not isinstance(n["data"], date):
            erros.append(f"notícia {n['id']}: escreva a data como 2027-01-15")
        if n.get("autor") and not (isinstance(n["autor"], dict) and n["autor"].get("nome")):
            erros.append(f"notícia {n['id']}: escreva o autor como {{nome: ..., papel: ..., email: ...}}")
        for e in n.get("eixos", []):
            if e not in ids_e:
                erros.append(f"notícia {n['id']}: eixo desconhecido '{e}'")
        if n.get("projeto") and n["projeto"] not in ids_p:
            erros.append(f"notícia {n['id']}: projeto desconhecido '{n['projeto']}'")
        for img in [n.get("foto"), *re.findall(r"!\[[^\]]*\]\(([^\s)]+)", n["texto"])]:
            if img and not (RAIZ / "estatico/img" / img).exists():
                erros.append(f"notícia {n['id']}: imagem não encontrada '{img}'")
    if erros:
        sys.exit("Corrija os dados antes de gerar o site:\n- " + "\n- ".join(erros))


def gravar_planilha(camada, abas, endereco):
    """Planilha Excel com uma aba de explicação e as abas de dados."""
    livro = Workbook()
    aba = livro.active
    aba.title = "Leia-me"
    linhas = [(camada["nome"], ""), ("Descrição", camada["descricao"]), ("Fonte", camada["fonte"]), ("Data dos dados", camada["data"]), ("Licença", camada["licenca"]),
              ("Cuidados", camada["limites"]), ("Como citar", camada["citar"]), ("Site", endereco or "Observatório Bagé"), ("", ""), ("Campos", "")]
    for linha in linhas + list(camada["campos"].items()):
        aba.append(linha)
    for celulas in aba.iter_rows():
        celulas[0].font = Font(bold=True)
        celulas[0].alignment = Alignment(vertical="top")
        celulas[1].alignment = Alignment(wrap_text=True, vertical="top")
    aba["A1"].font = Font(bold=True, size=14)
    aba.column_dimensions["A"].width, aba.column_dimensions["B"].width = 24, 90
    for nome, cabecalho, dados in abas:
        aba = livro.create_sheet(nome)
        aba.append(cabecalho)
        for linha in dados:
            aba.append(linha)
        for c in aba[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0F6B5C")
        aba.freeze_panes, aba.auto_filter.ref = "A2", aba.dimensions
        for coluna in aba.columns:
            aba.column_dimensions[coluna[0].column_letter].width = min(60, max(len(str(c.value or "")) for c in coluna) + 4)
    livro.save(SAIDA / "estatico/dados" / camada["planilha"])


def reduzir(origem, destino, largura, qualidade=75, miniatura=False):
    """Grava uma versão WebP leve de uma imagem de estatico/img, com a autoria gravada no original. A miniatura sai sem a faixa da marca d'água."""
    with Image.open(RAIZ / "estatico/img" / origem) as im:
        autoria = {k: im.info[k] for k in ("exif", "xmp")} if im.info.get("xmp") else {}
        im = im.convert("RGB")
        if miniatura and autoria:
            im = im.crop((0, 0, im.width, round(im.height * .84)))
        largura = min(largura, im.width)
        im.resize((largura, round(im.height * largura / im.width)), Image.LANCZOS).save(SAIDA / "estatico/img" / destino, quality=qualidade, method=6, **autoria)


def gravar_mapa_do_site(endereco):
    """sitemap.xml e robots.txt, que ajudam os buscadores a achar as páginas."""
    paginas = sorted(p.relative_to(SAIDA).as_posix() for p in SAIDA.rglob("*.html") if p.name != "404.html")
    urls = "".join(f"<url><loc>{endereco}{'' if p == 'index.html' else p}</loc></url>\n" for p in paginas)
    (SAIDA / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n", encoding="utf-8")
    (SAIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {endereco}sitemap.xml\n", encoding="utf-8")


def conjuntos_de_dados(site, camadas):
    """Descrição dos arquivos no formato do Google Dataset Search (schema.org)."""
    itens = []
    for c in camadas:
        d = {"@type": "Dataset", "name": f"{c['nome']} - Bagé (RS)", "description": f"{c['descricao']} Fonte: {c['fonte']}",
             "creator": {"@type": "Organization", "name": site["nome"], "url": site["endereco"]}, "isAccessibleForFree": True, "spatialCoverage": "Bagé, Rio Grande do Sul, Brasil",
             "distribution": [{"@type": "DataDownload", "encodingFormat": f, "contentUrl": f"{site['endereco']}estatico/dados/{c[k]}"} for k, f in (("planilha", "XLSX"), ("csv", "CSV"), ("mapa", "GeoJSON")) if c.get(k)]}
        if c.get("licenca_url"):
            d["license"] = c["licenca_url"]
        itens.append(d)
    return {"@context": "https://schema.org", "@graph": itens}


def ler_chuva():
    """Chuva mensal das duas estações do INMET em Bagé e a média de cada mês de 1991 a 2020, só com meses sem falha."""
    with open(RAIZ / "estatico/dados/chuva_mensal_bage.csv", encoding="utf-8-sig", newline="") as f:
        linhas = [[l["estacao"], int(l["ano"]), int(l["mes"]), float(l["chuva_mm"].replace(",", ".")), int(l["dias_com_dado"]), int(l["dias_do_mes"])] for l in csv.DictReader(f, delimiter=";")]
    medias = {}
    for m, nome in enumerate(MESES, 1):
        v = [l[3] for l in linhas if l[0] == "83980" and l[2] == m and 1991 <= l[1] <= 2020 and l[4] == l[5]]
        medias[nome.capitalize()] = sum(v) / len(v)
    return {"linhas": linhas, "medias": medias, "ano": sum(medias.values())}


def gravar_dados(ind, camadas_info, eventos, chuva, endereco):
    pasta = SAIDA / "estatico/dados"
    linhas = [("indicador", "ano_ou_categoria", "valor", "unidade", "fonte")]
    linhas += [("População residente", a, v, "pessoas", "IBGE, Censos (SIDRA 202 e 4714)") for a, v in ind["populacao"].items()]
    linhas += [("População urbana", 2022, ind["urbana_2022"], "pessoas", "IBGE, SIDRA 9923"), ("População rural", 2022, ind["rural_2022"], "pessoas", "IBGE, SIDRA 9923")]
    linhas += [("Área territorial", 2022, ind["area_km2"], "km²", "IBGE, SIDRA 4714"), ("Densidade demográfica", 2022, ind["densidade"], "hab./km²", "IBGE, SIDRA 4714")]
    linhas += [("População por distrito", d, v, "pessoas", "IBGE, SIDRA 9923 (2022)") for d, v in ind["distritos"].items()]
    linhas += [("PIB a preços correntes", a, v, "mil reais", "IBGE, SIDRA 5938") for a, v in ind["pib_mil_reais"].items()]
    linhas += [("Extensão de vias urbanas", t, v, "km", "GeoVias Bagé-RS") for t, v in ind["pavimento_km"].items()]
    with open(pasta / "indicadores_bage.csv", "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows(linhas)
    # Os mapas leem os dados como script para funcionar também com o arquivo aberto do computador.
    camadas = {n: json.loads((pasta / a).read_text(encoding="utf-8")) for n, a in
               {"distritos": "distritos_bage_2022.geojson", "limite": "limite_municipal_bage_2025.geojson", "vias": "geovias_pavimentacao.geojson"}.items()}
    info = {c["id"]: c for c in camadas_info}
    props = lambda n: [f["properties"] for f in camadas[n]["features"]]
    tipos = ["asfalto", "paralelepipedo", "intertravado", "sem_pavimento"]
    ruas = {}
    for p in props("vias"):
        km = ruas.setdefault(p["via"], dict.fromkeys(tipos, 0))
        km[p["pavimento"]] += p["trecho_km"]
    gravar_planilha(info["vias"], [
        ("Ruas", ["Via", "Asfalto (km)", "Paralelepípedo (km)", "Bloco intertravado (km)", "Sem pavimento (km)", "Total (km)"],
         [[v, *(round(km[t], 3) for t in tipos), round(sum(km.values()), 3)] for v, km in sorted(ruas.items())]),
        ("Trechos", ["via", "pavimento", "trecho_km"], sorted([p["via"], p["pavimento"], p["trecho_km"]] for p in props("vias")))], endereco)
    gravar_planilha(info["distritos"], [("Distritos", list(info["distritos"]["campos"]), [[p[c] for c in info["distritos"]["campos"]] for p in props("distritos")])], endereco)
    gravar_planilha(info["indicadores"], [("Indicadores", list(linhas[0]), linhas[1:])], endereco)
    gravar_planilha(info["eventos"], [
        ("Eventos", list(info["eventos"]["campos"]), [[v["inicio"], v["quando"], v["tipo"], v["titulo"], v["texto"], "; ".join(f["nome"] for f in v["fontes"]), " ".join(f["url"] for f in v["fontes"])] for v in eventos["eventos"]]),
        ("Maiores chuvas", ["Dia", "Chuva (mm)"], [[d, mm] for d, mm in eventos["chuvas"].items()])], endereco)
    gravar_planilha(info["chuva"], [("Chuva mensal", list(info["chuva"]["campos"]), chuva["linhas"])], endereco)
    agua = {n: json.loads((pasta / a).read_text(encoding="utf-8")) for n, a in {"arroios": "arroios_bage.geojson", "bacias": "bacias_urbanas_bage.geojson"}.items()}
    (pasta / "agua.js").write_text("window.AGUA=" + json.dumps(agua, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (pasta / "camadas.js").write_text("window.CAMADAS=" + json.dumps(camadas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def gerar():
    site, eixos, projetos, pubs = ler("site"), ler("eixos"), ler("projetos"), ler("publicacoes")
    ind, camadas, eventos = ler("indicadores"), ler("camadas"), ler("eventos")
    chuva = ler_chuva()
    noticias = ler_noticias()
    conferir(eixos, projetos, pubs, eventos, noticias)
    site["endereco"] = endereco_publico(site["endereco"])
    por_eixo = {e["id"]: e for e in eixos}
    for p in projetos:
        p["e"] = por_eixo[p["eixo"]]
        p["pubs"] = [b for b in pubs if b.get("projeto") == p["id"]]
        for l in p.get("links", []):
            l["externo"] = l["url"].startswith("http")
    por_projeto = {p["id"]: p for p in projetos}
    for p in projetos:
        p["pai"] = por_projeto.get(p.get("dentro_de"))
        p["partes"] = [q for q in projetos if q.get("dentro_de") == p["id"]]
    for b in pubs:
        b["p"] = por_projeto.get(b.get("projeto"))
        b["e"] = b["p"]["e"] if b["p"] else por_eixo[b["eixo"]]
    for n in noticias:
        n["e"] = [por_eixo[e] for e in n.get("eixos", [])]
        n["p"] = por_projeto.get(n.get("projeto"))
        n["cor"] = n["e"][0]["cor"] if n["e"] else ""
        n["corpo"] = partial(corpo_da_noticia, n["texto"])
    completas = noticias
    noticias = sorted(completas + [{**n, "resumo": n["texto"]} for n in site["novidades"]], key=lambda n: n["data"], reverse=True)
    for e in eixos:
        e["projetos"] = [p for p in projetos if e["id"] in [p["eixo"], *p.get("outros_eixos", [])]]
        e["pubs"] = [b for b in pubs if b["e"] is e or e["id"] in b.get("outros_eixos", [])]

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "estatico", SAIDA / "estatico")
    (SAIDA / ".nojekyll").write_text("")
    gravar_dados(ind, camadas, eventos, chuva, site["endereco"])
    for largura in (900, 1600):
        reduzir("abertura.jpg", f"abertura-{largura}.webp", largura, 68)
    for p in projetos:
        if p.get("imagem"):
            p["miniatura"] = "mini-" + Path(p["imagem"]).stem + ".webp"
            reduzir(p["imagem"], p["miniatura"], 640, miniatura=True)

    for n in completas:
        if n.get("foto"):
            n["miniatura"] = "mini-" + Path(n["foto"]).stem + ".webp"
            reduzir(n["foto"], n["miniatura"], 640, miniatura=True)

    arroios = {f["properties"]["arroio"]: f["properties"]["extensao_km"] for f in json.loads((RAIZ / "estatico/dados/arroios_bage.geojson").read_text(encoding="utf-8"))["features"]}
    env = Environment(loader=FileSystemLoader(RAIZ / "modelos"), autoescape=select_autoescape(), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(site=site, eixos=eixos, projetos=projetos, pubs=pubs, noticias=noticias, ind=ind, camadas=camadas, eventos=eventos, chuva=chuva, arroios=arroios, icone=icone, conjuntos=conjuntos_de_dados(site, camadas))
    env.filters.update(num=num, data=lambda d: f"{d.day} {MESES[d.month-1]} {d.year}")

    def pagina(modelo, destino, **ctx):
        alvo = SAIDA / destino
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(env.get_template(modelo).render(raiz=site["endereco"] if destino == "404.html" else "../" * destino.count("/"), pagina=destino, **ctx), encoding="utf-8")

    for n in "index sobre eixos projetos dados mapas agua indicadores dados-e-sistemas publicacoes noticias equipe contato 404".split():
        pagina(f"{n}.html", f"{n}.html")
    for e in eixos:
        pagina("eixo.html", f"eixos/{e['id']}.html", e=e)
    for p in projetos:
        pagina("projeto.html", f"projetos/{p['id']}.html", p=p)
    for n in completas:
        pagina("noticia.html", n["link"], n=n)
    if site["endereco"]:
        gravar_mapa_do_site(site["endereco"])
    if site["google_verificacao"]:
        (SAIDA / site["google_verificacao"]).write_text(f"google-site-verification: {site['google_verificacao']}", encoding="utf-8")
    print(f"Site gerado em {SAIDA}: {len(list(SAIDA.rglob('*.html')))} páginas.")


if __name__ == "__main__":
    gerar()
    if "--servir" in sys.argv:
        import functools, http.server
        print("Abra http://localhost:8000 (Ctrl+C encerra)")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SAIDA))).serve_forever()
