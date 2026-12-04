import feedparser
from ebooklib import epub
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape
from bs4 import BeautifulSoup

today = datetime.now(ZoneInfo("America/Chicago"))
date = today.strftime("%B %d, %Y")

sections = {
    "US News": "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml",
    "World News": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Military & Defense": "https://www.defensenews.com/arc/outboundfeeds/rss/",
    "Economy & Markets": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Illinois & Local News": "https://www.dailyherald.com/rss/",
    "Automotive & Motorsport": "https://www.autosport.com/rss/feed/all",
    "Technology & Gaming": "https://www.pcgamer.com/rss/"
}

verses = [
    "I can do all things through Christ which strengtheneth me. — Philippians 4:13",
    "Be strong and of a good courage. — Joshua 1:9",
    "For we walk by faith, not by sight. — 2 Corinthians 5:7",
    "The LORD is my shepherd; I shall not want. — Psalm 23:1",
    "Commit thy works unto the LORD, and thy thoughts shall be established. — Proverbs 16:3",
    "Watch ye, stand fast in the faith, quit you like men, be strong. — 1 Corinthians 16:13",
    "Let all your things be done with charity. — 1 Corinthians 16:14"
]

book = epub.EpubBook()
book.set_identifier("morning-brief-" + today.strftime("%Y-%m-%d"))
book.set_title("The Morning Brief — " + date)
book.set_language("en")
book.add_author("The Morning Brief")

chapters = []

intro = epub.EpubHtml(
    title="Front Page",
    file_name="front.xhtml",
    lang="en"
)

verse = verses[today.toordinal() % len(verses)]

intro.content = f"""
<h1>THE MORNING BRIEF</h1>
<hr/>
<p>DAILY EDITION</p>
<p>{escape(date)}</p>
<hr/>
<h2>Verse of the Day — KJV</h2>
<p>{escape(verse)}</p>
<hr/>
<h2>Today's Sections</h2>
<ul>
{''.join(f'<li><a href="section{i}.xhtml">{escape(name)}</a></li>' for i, name in enumerate(sections))}
</ul>
"""

book.add_item(intro)
chapters.append(intro)

for i, (name, url) in enumerate(sections.items()):
    print("Fetching:", name)
    chapter = epub.EpubHtml(
        title=name,
        file_name=f"section{i}.xhtml",
        lang="en"
    )

    content = f"<h1>{escape(name)}</h1><hr/>"

    try:
        feed = feedparser.parse(url)

        if not feed.entries:
            content += "<p>No stories available today.</p>"

        for article in feed.entries[:3]:
            title = escape(article.get("title", "Untitled"))
            summary = BeautifulSoup(
                article.get("summary", ""),
                "html.parser"
            ).get_text(" ", strip=True)

            source = escape(feed.feed.get("title", name))
            link = escape(article.get("link", ""), quote=True)

            content += f"""
            <h2>{title}</h2>
            <p><em>{source}</em></p>
            <p>{escape(summary)}</p>
            <p><a href="{link}">Original article</a></p>
            <hr/>
            """

    except Exception as error:
        print(error)
        content += "<p>News temporarily unavailable.</p>"

    chapter.content = content
    book.add_item(chapter)
    chapters.append(chapter)

book.toc = tuple(chapters)
book.add_item(epub.EpubNcx())
book.add_item(epub.EpubNav())
book.spine = ["nav"] + chapters

epub.write_epub("morning-brief.epub", book)
print("The Morning Brief generated successfully!")
