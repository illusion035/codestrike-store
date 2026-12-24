"""Builds README.md from the public product list of CodeStrike.STORE."""
import datetime
import html
import json
import pathlib
import re
import sys
import urllib.request

SITE = "https://codestrike.store"
README = pathlib.Path(__file__).resolve().parent.parent / "README.md"
# Products with a documentation repository of their own
DOCS = {
    "amxx-gag-system-for-counter-strike-16": "gag-system-cs16",
    "amxx-advanced-advertisements-for-counter-strike-16": "advertisements-cs16",
    "amxx-admin-teleport-menu": "admin-teleport-menu-cs16",
    "amxx-ultimate-vip-easy-configuration": "ultimate-vip-system-cs16",
    "velora-premium-phpbb-33-style-control-panel": "velora-phpbb-style",
}


def text(value):
    return html.escape(" ".join(str(value or "").split()))


def anchor(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def price(p):
    return "Free" if float(p["price"]) == 0 else f"€{p['price']}"


def row(p):
    links = [f'<a href="{text(p["url"])}">{"Download" if price(p) == "Free" else "Details"}</a>']
    if p["demo"]:
        links.append(f'<a href="{text(p["demo"])}">Demo</a>')
    repo = DOCS.get(p["url"].rsplit("/", 1)[-1])
    if repo:
        links.append(f'<a href="https://github.com/illusion035/{repo}">Docs</a>')
    image = f'<a href="{text(p["url"])}"><img src="{text(p["image"])}" width="200" alt=""></a>' if p["image"] else ""
    return (
        f'<tr>\n<td width="210">{image}</td>\n'
        f'<td><b><a href="{text(p["url"])}">{text(p["title"])}</a></b><br>{text(p["summary"])}<br><br>'
        f'<b>{price(p)}</b> · v{text(p["version"].lstrip("v"))} · {" · ".join(links)}</td>\n</tr>'
    )


def table(products):
    return "<table>\n" + "\n".join(row(p) for p in products) + "\n</table>\n"


def build(products, today):
    free = [p for p in products if price(p) == "Free"]
    groups = {}
    for p in products:
        if price(p) != "Free":
            groups.setdefault(p["category"], []).append(p)
    # Biggest category first
    names = sorted(groups, key=lambda n: (-len(groups[n]), n))

    out = [
        "# CodeStrike.STORE – plugins, panels and templates for game servers\n",
        f'<p align="center"><a href="{SITE}"><img src="{SITE}/assets/img/brand/og.jpg" alt="CodeStrike.STORE" width="800"></a></p>\n',
        "Plugins for **Counter-Strike 1.6** and **CS2** servers, web panels, website templates and more. "
        f"Everything is made and sold at **[CodeStrike.STORE]({SITE})**.\n",
        "> This repository is a list of the products. The files are not here: each product links to its page on the site, "
        "where you can read the documentation and download it.\n",
        "**Jump to:** " + " · ".join(
            f'<a href="#{anchor(n)}">{text(n)}</a> ({c})'
            for n, c in ([("Free", len(free))] if free else []) + [(n, len(groups[n])) for n in names]
        ) + "\n",
        "## Newest\n",
        "\n".join(f"- [{text(p['title'])}]({p['url']}) – {price(p)}, {p['published']}" for p in products[:5]) + "\n",
    ]
    if free:
        out += ["## Free\n", "You need a free account on the site to download them.\n", table(free)]
    for n in names:
        out += [f'<a name="{anchor(n)}"></a>\n', f"## {text(n)}\n", table(groups[n])]
    out += [
        "## Need something else?\n",
        f"Plugins, websites and Discord bots are also made to order: [custom orders]({SITE}/custom-orders). "
        f"There are [free config generators]({SITE}/tools) for CS 1.6 and CS2 servers too.\n",
        f"[Website]({SITE}) · [Discord](https://discord.gg/hacD4ZGm3J) · [YouTube](https://www.youtube.com/@codestrikestore)\n",
        f"<sub>This list is built automatically from the site. Prices as of {today:%B %Y}; the price on the site is the valid one.</sub>\n",
    ]
    return "\n".join(out)


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else SITE + "/products.json"
    if source.startswith("https://"):
        # The site gives small WebP pictures only to clients that accept them
        headers = {"User-Agent": "codestrike-catalog", "Accept": "application/json, image/webp"}
        request = urllib.request.Request(source, headers=headers)
        data = json.load(urllib.request.urlopen(request, timeout=60))
    else:
        data = json.loads(pathlib.Path(source).read_text(encoding="utf-8"))
    products = data["products"]
    old = README.read_text(encoding="utf-8") if README.exists() else ""
    before = set(re.findall(re.escape(SITE) + r"/resource/[a-z0-9-]+", old))
    # A half-empty answer from the site must not wipe the list
    if len(products) < 5 or len(products) < len(before) / 2:
        sys.exit(f"Only {len(products)} products received, {len(before)} listed now - not changing anything")

    new = build(products, datetime.date.today())
    if new == old:
        print("Nothing changed")
        return
    README.write_text(new, encoding="utf-8", newline="\n")
    added = [p["title"] for p in products if p["url"] not in before]
    message = "Update the product list"
    if before and added:
        message = f"Add {added[0]}" if len(added) == 1 else f"Add {len(added)} products"
    (README.parent / ".git" / "CATALOG_MSG").write_text(message + "\n", encoding="utf-8")
    print(message)


if __name__ == "__main__":
    main()
