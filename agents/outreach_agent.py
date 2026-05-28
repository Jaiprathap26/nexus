import os
import json
from openai import OpenAI
from pydantic import ValidationError
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from utils.logger import get_logger
from utils.schemas import OutreachOutput
from utils.prompts import OUTREACH_SYSTEM_PROMPT_V1, get_outreach_user_prompt_v1

load_dotenv()
logger = get_logger(__name__)

client = OpenAI(
    api_key=os.getenv("MERCURY_API_KEY"),
    base_url=os.getenv("MERCURY_BASE_URL")
)

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((ValueError, ValidationError)),
    reraise=True
)
def generate_outreach_email(name: str, company: str, industry: str, pain_point: str) -> OutreachOutput:
    """
    Generate a personalized cold outreach email using Mercury-2.
    """
    logger.info(f"Writing outreach email for {name} at {company}")

    user_prompt = get_outreach_user_prompt_v1(name, company, industry, pain_point)

    try:
        response = client.chat.completions.create(
            model=os.getenv("MERCURY_MODEL"),
            messages=[
                {"role": "system", "content": OUTREACH_SYSTEM_PROMPT_V1},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            max_tokens=1000,
            timeout=20.0
        )
        
        raw_response = response.choices[0].message.content
        logger.debug(f"Raw LLM response: {raw_response}")
        
        # Validate output schema explicitly
        email_dict = json.loads(raw_response)
        validated_email = OutreachOutput(**email_dict)
        logger.info(f"Email generated successfully! Tokens: {response.usage.total_tokens}")
        return validated_email

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}. Retrying...")
        raise ValueError(f"Mercury-2 returned invalid JSON. Error: {e}")
    except ValidationError as e:
        logger.error(f"Schema validation error: {e}. Retrying...")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in outreach generation: {e}")
        raise

def format_email_for_display(email: OutreachOutput, name: str) -> str:
    """
    Takes the structured email output and formats it as a readable email string.
    """
    formatted = f"""Subject: {email.subject}\n\nHi {name},\n\n{email.opening_line}\n\n{email.body}\n\n{email.call_to_action}\n\nBest,\n[Your Name]"""
    if email.ps_line:
        formatted += f"\n\nP.S. {email.ps_line}"
    return formatted

if __name__ == "__main__":
    email = generate_outreach_email("Sarah", "Bloom Boutique", "E-commerce", "High cart abandonment")
    print(format_email_for_display(email, "Sarah"))
