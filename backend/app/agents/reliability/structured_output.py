import re

from pydantic import BaseModel


def parse_structured_output[T: BaseModel](
    content: str,
    schema: type[T],
) -> T:
    content = content.strip()

    match = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )

    if match:
        content = match.group(1).strip()

    return schema.model_validate_json(content)
