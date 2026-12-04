
import os
import time
import feedparser
import schedule

from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from openai import OpenAI

# Load API key
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Five technology news sources
RSS_FEEDS = {
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "Wired": "https://www.wired.com/feed/rss",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "MIT Technology Review": "https://www.technologyreview.com/feed/"
}


def collect_news():

    articles = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=48)

    print("\nCollecting technology news...")

    for source, url in RSS_FEEDS.items():

        try:
            feed = feedparser.parse(url)

            for entry in feed.entries:

                title = entry.get("title", "No title")
                link = entry.get("link", "")
                summary = entry.get("summary", "")

                published = entry.get(
                    "published_parsed"
                )

                # Keep recent articles
                if published:
                    published_date = datetime(
                        *published[:6],
                        tzinfo=timezone.utc
                    )

                    if published_date < cutoff:
                        continue

                articles.append({
                    "source": source,
                    "title": title,
                    "summary": summary[:1000],
                    "link": link
                })

            print(f"Collected from {source}")

        except Exception as error:
            print(f"Error reading {source}: {error}")

    # Remove duplicate links
    unique_articles = {}
    for article in articles:
        unique_articles[article["link"]] = article

    return list(unique_articles.values())[:30]


def generate_digest(articles):

    if not articles:
        return "No recent news articles were found today."

    news_text = ""

    for index, article in enumerate(articles, 1):

        news_text += f"""
        Article {index}
        Source: {article['source']}
        Title: {article['title']}
        Summary: {article['summary']}
        URL: {article['link']}
        """

    prompt = f"""
    You are an AI social media content strategist.

    Analyse these technology news articles:

    {news_text}

    Create a daily technology news digest.

    REQUIREMENTS:

    1. Generate exactly 5 bullet points.
    2. Select the 5 most interesting and relevant stories.
    3. Explain each story in simple English.
    4. Explain why each story matters to a technology brand.
    5. Suggest one creative social media post idea
       for each story.
    6. Include the original source name.
    7. Include the original article URL.
    8. Do not invent news, facts or links.
    9. If fewer than 5 suitable articles exist,
       clearly mention that instead of inventing stories.

    FORMAT:

    # Daily Technology News Digest

    Date: {datetime.now().strftime('%Y-%m-%d')}

    ## Top 5 Technology Stories

    For each story:

    - **News:** Explanation
    - **Why it matters:** Importance for brands
    - **Brand post idea:** Suggested social media content
    - **Source:** Source name
    - **Read more:** Original URL
    """

    response = client.responses.create(
       model="gpt-4.1-mini",
        input=prompt
    )

    return response.output_text


def save_digest(digest):

    os.makedirs("output", exist_ok=True)

    filename = datetime.now().strftime(
        "output/digest_%Y-%m-%d.md"
    )

    with open(filename, "w", encoding="utf-8") as file:
        file.write(digest)

    print(f"\nDigest saved: {filename}")


def run_agent():

    print("\n===== TECHTREND AI AGENT =====")

    articles = collect_news()

    print(f"\nTotal articles collected: {len(articles)}")

    digest = generate_digest(articles)

    print("\n===== DAILY NEWS DIGEST =====\n")
    print(digest)

    save_digest(digest)


# Run every day at 9 AM
schedule.every().day.at("09:00").do(run_agent)


if __name__ == "__main__":

    print("TechTrend AI Agent Started!")

    # Generate the first digest immediately
    run_agent()

    print("\nAgent is running. Waiting for the daily schedule...")

    while True:
        schedule.run_pending()
        time.sleep(60)
