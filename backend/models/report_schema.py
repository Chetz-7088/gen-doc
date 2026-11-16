from pydantic import BaseModel
from typing import List

class CreateReportRequest(BaseModel):
    url: str
    paths: List[str]
    index_for_chat: bool = False
