"""Grounded, optional Ollama summaries for already-retrieved records."""
import json
import logging
from typing import Any, Literal
from urllib.error import URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ...config import Settings

logger = logging.getLogger(__name__)
router = APIRouter()


class SummaryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    kind: Literal['products', 'orders']
    items: list[dict[str, Any]] = Field(max_length=12)


def _facts(kind: str, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep small-model context focused; cards retain the complete records."""
    fields = (['Product_Title', 'Category', 'Description', 'Price', 'Rating'] if kind == 'products'
              else ['Product', 'Order_Date', 'Sales', 'Order_Priority'])
    return [{field: item.get(field) for field in fields if item.get(field) is not None} for item in items[:6]]


def _prompt(query: str, kind: str, items: list[dict[str, Any]]) -> str:
    return f"""You are a helpful, professional e-commerce assistant.
Answer the user's exact question in 2-4 natural sentences (40-80 words), using ONLY the supplied records.
Do not list raw IDs. Mention names, dates, prices, ratings, or sales only when relevant to the question; never call sales quantity or units.
Do not claim highest, lowest, comparisons, availability, or conclusions unless the shown records directly establish it. If a requested detail is absent, say it is unavailable.
For products, briefly explain why matches fit the request. For orders, give a natural summary and let the cards provide details.
User query: {query}
Record type: {kind}
Relevant records: {json.dumps(_facts(kind, items), ensure_ascii=False)}"""


@router.post('/summary')
def summary(payload: SummaryRequest) -> dict[str, str | None]:
    if not payload.items:
        return {'summary': None}
    prompt = _prompt(payload.query, payload.kind, payload.items)
    body = json.dumps({'model': Settings().OLLAMA_MODEL, 'prompt': prompt, 'stream': False,
                       'think': False, 'options': {'temperature': 0.2, 'num_predict': 120}}).encode()
    try:
        request = Request(f'{Settings().OLLAMA_URL}/api/generate', data=body,
                          headers={'Content-Type': 'application/json'}, method='POST')
        with urlopen(request, timeout=Settings().OLLAMA_TIMEOUT_SECONDS) as response:
            text = json.loads(response.read())['response'].strip()
        return {'summary': text or None}
    except (URLError, TimeoutError, OSError, KeyError, json.JSONDecodeError) as error:
        logger.warning('Ollama summary unavailable: %s', error)
        return {'summary': None}
