"""Haber kaynakları. Her okuyucu {id, caption, url, extra, when} sözlükleri döndürür.
url ana fotoğraf, extra aynı haberin diğer fotoğraflarıdır.

config.json > sources içindeki "type" değerleri:
  wordpress : WordPress sitesi (url = sitenin kök adresi)
  rss       : RSS akışı (url = akış adresi)
  adana_bel : Adana Büyükşehir Belediyesi haberleri
Instagram okuyucusu main.py içindedir (type: instagram).
"""
import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (haber-botu)"}
TR = timezone(timedelta(hours=3))
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def get(url):
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.raise_for_status()
    return r


def plain(markup):
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>|<!--.*?-->|<[^>]+>", " ", markup or "")
    return " ".join(html.unescape(text).split())


def first_image(markup, base):
    m = re.search(r"""<img[^>]+src=["']([^"']+)""", markup or "")
    return urljoin(base, html.unescape(m.group(1))) if m else None


def others(images, main):
    """Ana fotoğraf dışındakiler; aynı dosyanın farklı boyutu ikinci kez alınmaz."""
    seen, out = {(main or "").rsplit("/", 1)[-1]}, []
    for url in images:
        name = url.rsplit("/", 1)[-1]
        if name not in seen:
            seen.add(name)
            out.append(url)
    return out


def item(link, title, body, image, when, extra=()):
    return {"id": link, "caption": f"{title}\n\n{body}", "url": image, "when": when,
            "extra": others(extra, image)}


def parse_article(link, page):
    """Haber sayfasından tam metni ve haberin içindeki ek fotoğrafları çıkarır."""
    text = ""
    for block in re.findall(r'(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>', page):
        try:
            data = json.loads(block, strict=False)
        except ValueError:
            continue
        nodes = data if isinstance(data, list) else data.get("@graph", [data])
        for node in nodes:
            if isinstance(node, dict) and "Article" in str(node.get("@type")):
                text = text or plain(node.get("articleBody"))
    images = []
    for tag in re.findall(r"<img[^>]+>", page):
        src = re.search(r'\ssrc="([^"]+)"', tag)
        if "detail-photo" in tag and src:
            images.append(urljoin(link, html.unescape(src.group(1))))
    return text, images


def enrich(entry):
    """RSS özeti kısaysa haber sayfasını okuyup metni ve fotoğrafları tamamlar."""
    link = entry["id"]
    if not link.startswith("http"):
        return entry
    text, images = parse_article(link, get(link).text)
    title, _, body = entry["caption"].partition("\n\n")
    if len(text) > len(body):
        body = text
    extra = others(entry.get("extra", []) + images, entry["url"])
    return dict(entry, caption=f"{title}\n\n{body}", extra=extra)


def wordpress(source):
    base = source["url"].rstrip("/")
    r = get(f"{base}/wp-json/wp/v2/posts?per_page=10&_embed=1")
    r.encoding = "utf-8-sig"
    out = []
    for post in r.json():
        media = (post.get("_embedded", {}).get("wp:featuredmedia") or [{}])[0]
        content = post["content"]["rendered"]
        image = media.get("source_url") or first_image(content, post["link"])
        when = datetime.fromisoformat(post["date_gmt"]).replace(tzinfo=timezone.utc)
        inside = [urljoin(post["link"], html.unescape(u))
                  for u in re.findall(r"""<img[^>]+src=["']([^"']+)""", content)]
        out.append(item(post["link"], plain(post["title"]["rendered"]), plain(content), image, when,
                        inside))
    return out


def rss(source):
    out = []
    for node in ET.fromstring(get(source["url"]).content).iter("item"):
        link = (node.findtext("link") or "").strip()
        content = (node.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
                   or node.findtext("description") or "")
        image = None
        for tag in ("enclosure", "{http://search.yahoo.com/mrss/}content"):
            el = node.find(tag)
            if el is not None and el.get("url") and "video" not in (el.get("type") or ""):
                image = el.get("url")
                break
        image = image or first_image(content, link)
        date = node.findtext("pubDate")
        if link and date:
            when = parsedate_to_datetime(date)
            when = when if when.tzinfo else when.replace(tzinfo=TR)
            out.append(item(link, plain(node.findtext("title")), plain(content), image, when))
    return out


def parse_adana_article(link, page):
    title = re.search(r'(?s)class="title-main">\s*<h4>(.*?)</h4>', page)
    date = re.search(r'class="item-time">\s*<small[^>]*>\s*(\d{1,2}) (\w+) \w+ (\d{4})', page)
    images = re.findall(r'src="(https://www\.adana\.bel\.tr/panel/uploads/slides_v/haber/[^"]+)"', page)
    if not (title and date and date.group(2) in AYLAR):
        return None
    body = page.split('class="item-time">', 1)[1].split("</small>", 1)[1]
    body = body.split("slides_v/haber")[0].rsplit("<", 1)[0]
    # Sitede yalnızca gün bilgisi var: gün sonu kabul edilir.
    when = datetime(int(date.group(3)), AYLAR.index(date.group(2)) + 1, int(date.group(1)),
                    23, 59, tzinfo=TR)
    return item(link, plain(title.group(1)), plain(body)[:5000],
                images[0] if images else None, when, images[1:])


def adana_bel(source):
    listing = get("https://www.adana.bel.tr/tr/haberler").text
    links = re.findall(r'href="(https://www\.adana\.bel\.tr/tr/haber/[^"]+)"', listing)
    out = []
    for link in list(dict.fromkeys(links))[:10]:
        parsed = parse_adana_article(link, get(link).text)
        if parsed:
            out.append(parsed)
    return out


READERS = {"wordpress": wordpress, "rss": rss, "adana_bel": adana_bel}
