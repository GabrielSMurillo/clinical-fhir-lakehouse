from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field, StringConstraints

from search.embedder import embed
from search.retrieval import Mode, Retriever


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.retriever = Retriever()
    embed(["warm up"])  # Load the model before the first request.
    yield
    app.state.retriever.close()


app = FastAPI(
    title="Clinical FHIR search",
    description="Search over synthetic Synthea encounters. Not for clinical use.",
    lifespan=lifespan,
)


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]
    limit: int = Field(default=5, ge=1, le=20)
    mode: Mode = Mode.HYBRID


class SearchResult(BaseModel):
    encounter_id: str
    patient_id: str
    encounter_date: date
    summary_text: str
    score: float
    ranks: dict[str, int] = Field(description="Position in each ranker's own list.")


class SearchResponse(BaseModel):
    mode: Mode
    results: list[SearchResult]


# POST keeps clinical queries out of URLs, and so out of access logs.
@app.post("/search")
def search(body: SearchRequest, request: Request) -> SearchResponse:
    hits = request.app.state.retriever.search(body.query, body.limit, body.mode)
    return SearchResponse(mode=body.mode, results=[SearchResult(**vars(hit)) for hit in hits])
