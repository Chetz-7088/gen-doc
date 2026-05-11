from pydantic import BaseModel
from typing import List

class RepoRequest(BaseModel):
    url: str

class FileRequest(BaseModel):
    url: str
    paths: List[str]