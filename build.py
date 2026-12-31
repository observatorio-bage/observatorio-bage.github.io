"""Gera o site do Observatório de Bagé em site/ a partir de dados/ e modelos/.

Uso:  python build.py            gera o site
      python build.py --servir   gera e abre em http://localhost:8000
"""
import csv, json, os, re, shutil, sys
from pathlib import Path
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup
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


def conferir(eixos, projetos, pubs):
    """Para a geração quando um cadastro aponta para algo que não existe."""
    ids_e, ids_p = {e["id"] for e in eixos}, {p["id"] for p in projetos}
    erros = []
    for p in projetos:
        for e in [p["eixo"], *p.get("outros_eixos", [])]:
            if e not in ids_e:
                erros.append(f"projeto {p['id']}: eixo desconhecido '{e}'")
        if p.get("imagem") and not (RAIZ / "estatico/img" / p["imagem"]).exists():
            erros.append(f"projeto {p['id']}: imagem não encontrada '{p['imagem']}'")
    for b in pubs:
        if b.get("projeto") and b["projeto"] not in ids_p:
            erros.append(f"publicação '{b['titulo']}': projeto desconhecido '{b['projeto']}'")
        if not b.get("projeto") and b.get("eixo") not in ids_e:
            erros.append(f"publicação '{b['titulo']}': informe um projeto ou um eixo válido")
    if erros:
        sys.exit("Corrija os dados antes de gerar o site:\n- " + "\n- ".join(erros))


def reduzir(origem, destino, largura, qualidade=75):
    """Grava uma versão WebP leve de uma imagem de estatico/img."""
    with Image.open(RAIZ / "estatico/img" / origem) as im:
        im = im.convert("RGB")
        largura = min(largura, im.width)
        im.resize((largura, round(im.height * largura / im.width)), Image.LANCZOS).save(SAIDA / "estatico/img" / destino, quality=qualidade, method=6)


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
             "distribution": {"@type": "DataDownload", "encodingFormat": c["formato"], "contentUrl": f"{site['endereco']}estatico/dados/{c['arquivo']}"}}
        if c.get("licenca_url"):
            d["license"] = c["licenca_url"]
        itens.append(d)
    return {"@context": "https://schema.org", "@graph": itens}


def gravar_dados(ind):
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
    (pasta / "camadas.js").write_text("window.CAMADAS=" + json.dumps(camadas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def gerar():
    site, eixos, projetos, pubs = ler("site"), ler("eixos"), ler("projetos"), ler("publicacoes")
    ind, camadas = ler("indicadores"), ler("camadas")
    conferir(eixos, projetos, pubs)
    site["endereco"] = endereco_publico(site["endereco"])
    por_eixo = {e["id"]: e for e in eixos}
    for p in projetos:
        p["e"] = por_eixo[p["eixo"]]
        p["pubs"] = [b for b in pubs if b.get("projeto") == p["id"]]
        for l in p.get("links", []):
            l["externo"] = l["url"].startswith("http")
    por_projeto = {p["id"]: p for p in projetos}
    for b in pubs:
        b["p"] = por_projeto.get(b.get("projeto"))
        b["e"] = b["p"]["e"] if b["p"] else por_eixo[b["eixo"]]
    for e in eixos:
        e["projetos"] = [p for p in projetos if e["id"] in [p["eixo"], *p.get("outros_eixos", [])]]
        e["pubs"] = [b for b in pubs if b["e"] is e]

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "estatico", SAIDA / "estatico")
    (SAIDA / ".nojekyll").write_text("")
    gravar_dados(ind)
    for largura in (900, 1600):
        reduzir("bage-aerea.jpg", f"abertura-{largura}.webp", largura, 68)
    for p in projetos:
        if p.get("imagem"):
            p["miniatura"] = "mini-" + Path(p["imagem"]).stem + ".webp"
            reduzir(p["imagem"], p["miniatura"], 640)

    env = Environment(loader=FileSystemLoader(RAIZ / "modelos"), autoescape=select_autoescape(), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(site=site, eixos=eixos, projetos=projetos, pubs=pubs, ind=ind, camadas=camadas, icone=icone, conjuntos=conjuntos_de_dados(site, camadas))
    env.filters.update(num=num, data=lambda d: f"{d.day} {MESES[d.month-1]} {d.year}")

    def pagina(modelo, destino, **ctx):
        alvo = SAIDA / destino
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(env.get_template(modelo).render(raiz="../" * destino.count("/"), pagina=destino, **ctx), encoding="utf-8")

    for n in "index sobre eixos projetos mapas indicadores dados-e-sistemas publicacoes equipe contato 404".split():
        pagina(f"{n}.html", f"{n}.html")
    for e in eixos:
        pagina("eixo.html", f"eixos/{e['id']}.html", e=e)
    for p in projetos:
        pagina("projeto.html", f"projetos/{p['id']}.html", p=p)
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
