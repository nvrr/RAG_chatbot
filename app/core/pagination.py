from typing import Any
from fastapi import Request
from sqlalchemy import Select
from sqlalchemy.orm import Session





def offset_pagination(
    session: Session,
    query: Select,
    request: Request,
    offset: int = 0,
    limit: int = 20,
) -> dict[str, Any]:


# GET /products?offset=20&limit=10&search=iphone

    items = session.scalars(
        query
        .offset(offset)
        .limit(limit + 1)
    ).all()

    has_next = len(items) > limit

    data = items[:limit]

    params = dict(request.query_params)

    next_url = None
    prev_url = None

    if has_next:
        next_params = {**params, "offset": offset + limit, "limit": limit}
        next_url = f"{request.url.path}?{'&'.join(f'{k}={v}' for k, v in next_params.items())}"

    if offset > 0:
        prev_params = {**params, "offset": max(0, offset - limit), "limit": limit}
        prev_url = f"{request.url.path}?{'&'.join(f'{k}={v}' for k, v in prev_params.items())}"

    return {
        "data": data,
        "next": next_url,
        "prev": prev_url,
    }








