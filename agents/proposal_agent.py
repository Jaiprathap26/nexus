import os
import json
from openai import OpenAI
from pydantic import ValidationError
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from utils.logger import get_logger
from utils.schemas import ProposalOutput
from utils.prompts import PROPOSAL_SYSTEM_PROMPT_V1, get_proposal_user_prompt_v1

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
def generate_proposal(
    client_name: str,
    project_type: str,
    budget: str,
    timeline: str,
    special_requirements: str = ""
) -> ProposalOutput:
    """
    Generate a professional client proposal using Mercury-2.
    """
    logger.info(f"Generating proposal for {client_name} - {project_type}")

    special_req_line = (
        f"Special Requirements: {special_requirements}"
        if special_requirements.strip()
        else "Special Requirements: None"
    )

    user_prompt = get_proposal_user_prompt_v1(
        client_name, project_type, budget, timeline, special_req_line
    )

    try:
        response = client.chat.completions.create(
            model=os.getenv("MERCURY_MODEL"),
            messages=[
                {"role": "system", "content": PROPOSAL_SYSTEM_PROMPT_V1},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            max_tokens=2000,
            timeout=30.0
        )
        
        raw_response = response.choices[0].message.content
        logger.debug(f"Raw LLM response: {raw_response}")
        
        # Validate output schema explicitly
        proposal_dict = json.loads(raw_response)
        validated_proposal = ProposalOutput(**proposal_dict)
        logger.info(f"Proposal generated successfully! Tokens: {response.usage.total_tokens}")
        return validated_proposal

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}. Retrying...")
        raise ValueError(f"Mercury-2 returned invalid JSON. Error: {e}")
    except ValidationError as e:
        logger.error(f"Schema validation error: {e}. Retrying...")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in proposal generation: {e}")
        raise

if __name__ == "__main__":
    proposal = generate_proposal("Acme Corp", "E-commerce Website", "$5,000", "4 weeks")
    print(proposal.model_dump_json(indent=2))
