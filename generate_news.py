
import feedparser
from ebooklib import epub
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape
from bs4 import BeautifulSoup
from difflib import SequenceMatcher
from urllib.request import Request, urlopen
from itertools import zip_longest
import re
import trafilatura

today = datetime.now(ZoneInfo("America/Chicago"))
date = today.strftime("%B %d, %Y")

sections = {
    "US News": [
        "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml",
        "https://www.npr.org/rss/rss.php?id=1003"
    ],
    "World News": [
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://www.npr.org/rss/rss.php?id=1004",
        "https://www.aljazeera.com/xml/rss/all.xml"
    ],
    "Military & Defense": [
        "https://www.defensenews.com/arc/outboundfeeds/rss/",
        "https://www.twz.com/feed"
    ],
    "Economy & Markets": [
        "https://feeds.bbci.co.uk/news/business/rss.xml",
        "https://www.npr.org/rss/rss.php?id=1006"
    ],
    "Illinois & Local News": [
        "https://www.dailyherald.com/rss/",
        "https://www.lakemchenryscanner.com/feed/",
        "https://capitolnewsillinois.com/feed/"
    ],
    "Automotive & Motorsport": [
        "https://www.autosport.com/rss/feed/all",
        "https://www.motor1.com/rss/news/all/"
    ],
    "Technology & Gaming": [
        "https://www.pcgamer.com/rss/",
        "https://arstechnica.com/feed/",
        "https://traxion.gg/feed/"
    ]
}

verses = [
    "I can do all things through Christ which strengtheneth me. — Philippians 4:13",
    "Be strong and of a good courage. — Joshua 1:9",
    "For we walk by faith, not by sight. — 2 Corinthians 5:7",
    "The LORD is my shepherd; I shall not want. — Psalm 23:1",
    "Commit thy works unto the LORD, and thy thoughts shall be established. — Proverbs 16:3",
    "Watch ye, stand fast in the faith, quit you like men, be strong. — 1 Corinthians 16:13",
    "Let all your things be done with charity. — 1 Corinthians 16:14",
    "Pray without ceasing. — 1 Thessalonians 5:17",
    "We love him, because he first loved us. — 1 John 4:19",
    "Thy word is a lamp unto my feet, and a light unto my path. — Psalm 119:105",
    "For with God nothing shall be impossible. — Luke 1:37",
    "The LORD is my strength and my shield. — Psalm 28:7",
    "Be not overcome of evil, but overcome evil with good. — Romans 12:21",
    "Let every man be swift to hear, slow to speak, slow to wrath. — James 1:19"
]

MAX_STORIES = 3
MAX_WORDS = 650

seen_titles = []
seen_links = set()

def clean_text(html):
    soup = BeautifulSoup(html or "", "html.parser")

    for tag in soup(["script", "style", "iframe"]):
        tag.decompose()

    paragraphs = [
        p.get_text(" ", strip=True)
        for p in soup.find_all("p")
    ]

    paragraphs = [p for p in paragraphs if p]

    if not paragraphs:
        text = soup.get_text(" ", strip=True)
        paragraphs = [text] if text else []

    return paragraphs

def duplicate(title, link):
    normalized = re.sub(
        r"[^a-z0-9 ]", "", title.lower()
    )

    if link and link in seen_links:
        return True

    for previous in seen_titles:
        if SequenceMatcher(
            None, normalized, previous
        ).ratio() > 0.72:
            return True

    seen_titles.append(normalized)

    if link:
        seen_links.add(link)

    return False

def fetch_feed(url):
    try:
        request = Request(
            url,
            headers={"User-Agent": "MorningBrief/2.0 RSS Reader"}
        )

        with urlopen(request, timeout=20) as response:
            feed = feedparser.parse(response.read())

        print(url, ":", len(feed.entries), "stories")
        return feed

    except Exception as error:
        print("Feed unavailable:", url, error)
        return None


def article_body(article):
    candidates = [
        article.get("summary", ""),
        article.get("description", "")
    ]

    for item in article.get("content", []):
        candidates.append(item.get("value", ""))

    versions = [clean_text(c) for c in candidates]

    paragraphs = max(
        versions,
        key=lambda p: len(" ".join(p)),
        default=[]
    )

    link = article.get("link", "")

    if len(" ".join(paragraphs).split()) < 250:
        if link.startswith(("https://", "http://")):
            try:
                print("Fetching article:", link)

                request = Request(
                    link,
                    headers={
                        "User-Agent": "MorningBrief/3.0"
                    }
                )

                with urlopen(request, timeout=15) as response:
                    html = response.read()

                extracted = trafilatura.extract(
                    html,
                    include_comments=False,
                    include_tables=False,
                    include_links=False,
                    favor_precision=True
                )

                if extracted:
                    full_paragraphs = [
                        p.strip()
                        for p in extracted.splitlines()
                        if p.strip()
                    ]

                    if len(" ".join(full_paragraphs).split()) > len(" ".join(paragraphs).split()):
                        paragraphs = full_paragraphs

            except Exception as error:
                print("Using RSS fallback:", error)

    if not paragraphs:
        return "<p>No description supplied.</p>"

    result = []
    remaining = MAX_WORDS

    for paragraph in paragraphs:
        words = paragraph.split()

        if remaining <= 0:
            break

        selected = words[:remaining]
        text = " ".join(selected)

        if len(words) > remaining:
            text += "..."

        result.append(f"<p>{escape(text)}</p>")
        remaining -= len(selected)

    return "".join(result)


book = epub.EpubBook()
book.set_identifier(
    "morning-brief-" + today.strftime("%Y-%m-%d")
)
book.set_title("The Morning Brief — " + date)
book.set_language("en")
book.add_author("The Morning Brief")

style = """
body {
    font-family: serif;
    line-height: 1.4;
    margin: 4%;
}
h1 {
    font-size: 1.6em;
    margin-bottom: 0.5em;
}
h2 {
    font-size: 1.2em;
    margin-top: 1em;
}
p {
    margin: 0.6em 0;
}
hr {
    border: 0;
    border-top: 1px solid;
    margin: 1em 0;
}
.source {
    font-size: 0.85em;
    font-style: italic;
}
.masthead {
    text-align: center;
}
li {
    margin-bottom: 0.6em;
}
"""

css = epub.EpubItem(
    uid="style",
    file_name="style/news.css",
    media_type="text/css",
    content=style.encode("utf-8")
)

book.add_item(css)

chapters = []

intro = epub.EpubHtml(
    title="Front Page",
    file_name="front.xhtml",
    lang="en"
)

verse = verses[today.toordinal() % len(verses)]

section_links = "".join(
    f'<li><a href="section{i}.xhtml">{escape(name)}</a></li>'
    for i, name in enumerate(sections)
)

intro.content = f"""
<div class="masthead">
<h1>THE MORNING BRIEF</h1>
<hr/>
<p>DAILY EDITION</p>
<p>{escape(date)}</p>
</div>
<hr/>
<h2>Verse of the Day — KJV</h2>
<p>{escape(verse)}</p>
<hr/>
<h2>Today's Sections</h2>
<ul>{section_links}</ul>
<hr/>
<p>Your daily news, without the endless scroll.</p>
"""

intro.add_item(css)
book.add_item(intro)
chapters.append(intro)

total_stories = 0

for i, (name, urls) in enumerate(sections.items()):
    print("Fetching:", name)

    chapter = epub.EpubHtml(
        title=name,
        file_name=f"section{i}.xhtml",
        lang="en"
    )

    content = f"<h1>{escape(name)}</h1><hr/>"
    feed_groups = []

    for url in urls:
        feed = fetch_feed(url)

        if feed and feed.entries:
            source = feed.feed.get("title", name)

            feed_groups.append([
                (article, source)
                for article in feed.entries[:12]
            ])

    count = 0

    for group in zip_longest(*feed_groups):
        for item in group:
            if item is None:
                continue

            article, source = item

            title = article.get("title", "Untitled")
            link = article.get("link", "")

            if duplicate(title, link):
                continue

            body = article_body(article)

            content += f"""
            <h2>{escape(title)}</h2>
            <p class="source">{escape(source)}</p>
            {body}
            """

            if link.startswith(("https://", "http://")):
                content += (
                    f'<p><a href="{escape(link, quote=True)}">'
                    'Original article</a></p>'
                )

            content += "<hr/>"
            count += 1
            total_stories += 1

            if count >= MAX_STORIES:
                break

        if count >= MAX_STORIES:
            break

    if count == 0:
        content += "<p>No stories available today.</p>"

    content += '<p><a href="front.xhtml">Back to Front Page</a></p>'

    chapter.content = content
    chapter.add_item(css)

    book.add_item(chapter)
    chapters.append(chapter)

book.toc = tuple(chapters)
book.add_item(epub.EpubNcx())
book.add_item(epub.EpubNav())
book.spine = ["nav"] + chapters

epub.write_epub("morning-brief.epub", book)

print("The Morning Brief generated successfully!")
print("Total stories:", total_stories)
