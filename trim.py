import re

from lxml import html

KEEP = {"id", "class", "title", "datetime", "content", "itemprop", "property",
        "name", "aria-label", "data-testid", "value", "type"}
DROP = ("//style|//svg|//noscript|//iframe|//template|//link|//img|//source|//picture"
        "|//nav|//footer|//header[not(.//h1)]|//script[not(@type='application/ld+json')]")


def trim(page_html):
    """Remove scripts, styles, images, and menus. Keep JSON-LD and the attributes that hold data."""
    parser = html.HTMLParser(encoding="utf8", remove_comments=True, remove_pis=True)
    tree = html.fromstring(page_html.encode("utf8"), parser=parser)
    for element in tree.xpath(DROP):
        element.drop_tree()
    for element in tree.iter():
        for name in set(element.attrib) - KEEP:
            del element.attrib[name]
    return re.sub(r"\s+", " ", html.tostring(tree, encoding="unicode"))
