from typing import Optional

from pydantic import BaseModel, Field


class IndexRepositoryRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class CreateChatRequest(BaseModel):
    repository_id: str = Field(min_length=1, max_length=64)
    title: Optional[str] = Field(default=None, max_length=120)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=8000)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=8, ge=1, le=20)
    include_content: bool = False
