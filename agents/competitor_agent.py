import os
import json
import asyncio
import httpx
from bs4 import BeautifulSoup
from openai import OpenAI
from pydantic import ValidationError
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from utils.logger import get_logger
from utils.schemas import CompetitorOutput
from utils.prompts import COMPETITOR_SYSTEM_PROMPT_V1, get_competitor_user_prompt_v1

load_dotenv()
logger = get_logger(__name__)

client = OpenAI(
    api_key=os.getenv("MERCURY_API_KEY"),
    base_url=os.getenv("MERCURY_BASE_URL")
)

from playwright.async_api import async_playwright

@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=5))
async def scrape_website(url: str) -> dict:
    logger.info(f"Scraping competitor: {url}")

    # Strategy 1: Fast HTTPX Scrape with Browser-like Headers
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.google.com/",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1"
    }

    html_content = None

    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as http_client:
            response = await http_client.get(url, headers=headers)
            if response.status_code == 200:
                html_content = response.text
                logger.info(f"HTTPX scrape successful for {url}")
            else:
                logger.warning(f"HTTPX returned {response.status_code} for {url}. Switching to Playwright...")
    except Exception as e:
        logger.warning(f"HTTPX scrape failed for {url}: {e}. Switching to Playwright...")

    # Strategy 2: Fallback to Playwright (Headless Browser)
    # This bypasses 403s/Cloudflare/JS-only sites
    if not html_content:
        try:
            logger.info(f"Launching Playwright for {url}...")
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                # Create a context with a real user agent
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
                )
                page = await context.new_page()

                # Navigate and wait until network is idle
                await page.goto(url, wait_until="networkidle", timeout=30000)
                html_content = await page.content()
                await browser.close()
                logger.info(f"Playwright scrape successful for {url}")
        except Exception as e:
            logger.error(f"Playwright also failed for {url}: {e}")
            return {"error": f"Failed to scrape {url} after multiple attempts: {str(e)}"}

    if not html_content:
        return {"error": f"Failed to retrieve content from {url}"}

    soup = BeautifulSoup(html_content, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    body_text = soup.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in body_text.split("\n") if line.strip()]
    clean_text = "\n".join(lines)[:3000]

    return {"url": url, "body_text": clean_text}

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((ValueError, ValidationError)),
    reraise=True
)
def analyze_competitor(scraped_data: dict, your_service: str) -> CompetitorOutput:
    if "error" in scraped_data:
        raise ValueError(scraped_data["error"])

    logger.info(f"Analyzing competitor data for {scraped_data['url']}")
    user_prompt = get_competitor_user_prompt_v1(scraped_data['url'], your_service, scraped_data['body_text'])

    try:
        response = client.chat.completions.create(
            model=os.getenv("MERCURY_MODEL"),
            messages=[
                {"role": "system", "content": COMPETITOR_SYSTEM_PROMPT_V1},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            max_tokens=1500,
            timeout=30.0
        )
        
        raw_response = response.choices[0].message.content
        logger.debug(f"Raw LLM response: {raw_response}")
        
        report_dict = json.loads(raw_response)
        validated_report = CompetitorOutput(**report_dict)
        logger.info(f"Analysis complete! Tokens: {response.usage.total_tokens}")
        return validated_report

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        raise ValueError(f"Mercury-2 returned invalid JSON: {e}")
    except ValidationError as e:
        logger.error(f"Schema validation error: {e}")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in competitor analysis: {e}")
        raise

async def run_competitor_spy(competitor_url: str, your_service: str) -> dict:
    scraped = await scrape_website(competitor_url)
    if "error" in scraped:
        raise ValueError(scraped["error"])
    analysis = analyze_competitor(scraped, your_service)
    return {
        "url_analyzed": competitor_url,
        "intelligence_report": analysis.model_dump()
    }
