import logging
from typing import List, Dict
from deep_translator import GoogleTranslator
import wikipedia

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import arxiv
    HAS_ARXIV = True
except ImportError:
    HAS_ARXIV = False
    logger.warning("arxiv library not found. Using fallback.")

def get_papers(topic: str, limit: int = 5) -> List[Dict]:
    """
    Fetches papers/articles.
    1. Translates topic to English.
    2. Tries Arxiv (Academic).
    3. If Arxiv fails, Tries Wikipedia (General Knowledge).
    """
    english_topic = topic
    
    # Step 1: Translate to English
    try:
        translator = GoogleTranslator(source='auto', target='en')
        english_topic = translator.translate(topic)
        logger.info(f"🔎 Translated Topic: '{topic}' -> '{english_topic}'")
        print(f"🔎 Searching for: {english_topic}")
    except Exception as e:
        logger.error(f"Translation failed: {e}")

    papers = []

    # Step 2: Search Arxiv
    if HAS_ARXIV:
        try:
            client = arxiv.Client()
            search = arxiv.Search(
                query = english_topic,
                max_results = limit,
                sort_by = arxiv.SortCriterion.Relevance
            )
            
            results = list(client.results(search))
            if results:
                logger.info(f"📄 Found {len(results)} papers on Arxiv.")
                for item in results:
                    summary_clean = item.summary.replace('\n', ' ')
                    paper = {
                        "title": item.title,
                        "abstract": summary_clean,
                        "year": item.published.year,
                        "authors": [author.name for author in item.authors],
                        "source": "Arxiv",
                        "url": item.pdf_url if item.pdf_url else item.entry_id
                    }
                    papers.append(paper)
                return papers
            else:
                logger.warning(f"⚠️ Arxiv empty for '{english_topic}'. Switching to Wikipedia...")
                print("⚠️ Arxiv empty. Switching to Wikipedia...")

        except Exception as e:
            logger.error(f"Error fetching from Arxiv: {e}")

    # Step 3: Search Wikipedia (Fallback)
    try:
        wikipedia.set_lang("en")
        search_results = wikipedia.search(english_topic, results=limit)
        
        if search_results:
            logger.info(f"📖 Found {len(search_results)} articles on Wikipedia.")
            print(f"📖 Found {len(search_results)} articles on Wikipedia")
            
            for res in search_results:
                try:
                    page = wikipedia.page(res, auto_suggest=False)
                    paper = {
                        "title": page.title,
                        "abstract": page.summary[:1000] + "...", # Limit length
                        "year": 2025, # Wiki updates constantly
                        "authors": ["Wikipedia Contributors"],
                        "source": "Wikipedia",
                        "url": page.url
                    }
                    papers.append(paper)
                except (wikipedia.exceptions.DisambiguationError, wikipedia.exceptions.PageError) as e:
                    logger.warning(f"Skipping wiki page '{res}': {e}")
                    continue
            
            if papers:
                return papers
    except Exception as e:
        logger.error(f"Error fetching from Wikipedia: {e}")

    # Fallback only if EVERYTHING fails
    return _get_fallback_error_data(topic)

def _get_fallback_error_data(topic: str) -> List[Dict]:
    """Error data if no sources found."""
    return [
        {
            "title": f"Error: No sources found for '{topic}'",
            "abstract": "Could not find papers on Arxiv or articles on Wikipedia. Please try a different topic.",
            "year": 2024,
            "authors": ["System"],
            "source": "System",
            "url": "https://google.com"
        }
    ]
