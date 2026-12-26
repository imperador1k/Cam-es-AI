"""PYTHONPATH=src python scripts/guide.py"""

from html import escape
from pathlib import Path

from camoes.guide import PAGES


def build():
    sections = []
    for page, options in PAGES.items():
        items = "".join(f"<li>{escape(text)}</li>" for text in options)
        sections.append(
            f"<details open><summary>{escape(page)}</summary><ol>{items}</ol></details>"
        )
    return (
        """<!doctype html>
<html lang="pt-PT"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CAMÕES · Comandos</title>
<style>
*{box-sizing:border-box}body{margin:auto;background:#0b1626;color:#edf6ff;font:17px/1.5 system-ui;max-width:48rem;padding:1.2rem}
header{color:#64e3c2;letter-spacing:.14em;font-weight:800;font-size:.8rem}h1{line-height:1.15;font-size:1.8rem}
p{color:#bccedf}strong,li::marker{color:#ffcf72}
details{margin:.8rem 0;background:#182b41;border-radius:1rem;padding:1rem}summary{cursor:pointer;font-weight:700;color:#64e3c2}
ol{margin-bottom:0;padding-left:1.6rem}li{padding:.45rem 0;border-top:1px solid #31445b}
input{width:100%;padding:.9rem;border:2px solid #64e3c2;border-radius:.9rem;font:inherit;background:#0b1626;color:white}
</style>
<header>CAMÕES &nbsp; / &nbsp; GUIA OFFLINE</header>
<h1>«Camões, dá-me a lista de comandos»</h1>
<p>Usa <strong>Falar</strong> no painel da TV e diz a frase. Também podes escolher com as setas e OK. Se falhar, escolhe <strong>Corrigir</strong>.</p>
<p>Este guia serve para consulta. Não envia pedidos ao Acer. Os números na TV seguem a ordem de cada categoria.</p>
<input type="search" aria-label="Pesquisar comandos" placeholder="Pesquisar, por exemplo, música">
<p id="empty" hidden>Sem resultados. Experimenta outra palavra.</p>
"""
        + "\n".join(sections)
        + """
<script>
const plain=s=>s.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g,"");
document.querySelector("input").oninput=e=>{
 const q=plain(e.target.value.trim());
 for(const group of document.querySelectorAll("details")){
   const all=plain(group.querySelector("summary").textContent).includes(q);
   for(const li of group.querySelectorAll("li"))li.hidden=!all&&!plain(li.textContent).includes(q);
   group.hidden=!group.querySelector("li:not([hidden])");
   group.open=true;
 }
 document.querySelector("#empty").hidden=!!document.querySelector("details:not([hidden])");
};
</script></html>
"""
    )


if __name__ == "__main__":
    (Path(__file__).resolve().parents[1] / "docs/comandos.html").write_text(
        build(), encoding="utf-8"
    )
