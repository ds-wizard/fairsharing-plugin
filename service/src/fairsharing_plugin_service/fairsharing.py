import copy
import http
import time
from typing import Self

import httpx

from .config import Config

RECORD_FIELDS = 'id name abbreviation homepage doi type registry status'

QUERY_SEARCH = f"""
query search($registry: [String!], $q: String) {{
  searchFairsharingRecords(fairsharingRegistry: $registry, q: $q,
                           perPage: 50) {{
    records {{ {RECORD_FIELDS} description }}
  }}
}}
"""

# no homepage on linkedRecord: FAIRsharing answers 500 when it is asked for
QUERY_RECORD_ASSOCIATIONS = f"""
query record($id: ID!) {{
  fairsharingRecord(id: $id) {{
    {RECORD_FIELDS}
    recordAssociations {{
      recordAssocLabel
      linkedRecord {{ id name abbreviation doi type registry status }}
    }}
  }}
}}
"""

# FAIRsharing answers 501 "Not found" without a valid key
KEY_REJECTED = {
    http.HTTPStatus.UNAUTHORIZED,
    http.HTTPStatus.FORBIDDEN,
    http.HTTPStatus.NOT_IMPLEMENTED,
}

SEARCH_TTL = 300
RECORD_TTL = 3600


class FAIRsharingError(Exception):
    pass


class KeyRejectedError(FAIRsharingError):
    pass


class TTLCache[K, V]:
    def __init__(self, ttl: float) -> None:
        self.ttl = ttl
        self.items: dict[K, tuple[float, V]] = {}

    def get(self, key: K) -> V | None:
        item = self.items.get(key)
        if item is None or item[0] < time.monotonic():
            self.items.pop(key, None)
            return None
        return item[1]

    def put(self, key: K, value: V) -> None:
        self.items[key] = (time.monotonic() + self.ttl, value)


class FAIRsharingClient:
    def __init__(self, cfg: Config, client: httpx.AsyncClient) -> None:
        self.cfg = cfg
        self.client = client
        self.graphql_key = cfg.fairsharing_graphql_key
        self.search_cache: TTLCache[tuple[str, str], list[dict]] = TTLCache(
            SEARCH_TTL,
        )
        self.record_cache: TTLCache[int, dict] = TTLCache(RECORD_TTL)

    def with_key(self, graphql_key: str) -> Self:
        # the caches are shared: FAIRsharing answers every key the same
        other = copy.copy(self)
        other.graphql_key = graphql_key
        return other

    async def check(self) -> None:
        # both queries the plugin needs, past the caches
        data = await self.graphql(
            QUERY_SEARCH,
            {'registry': ['policy'], 'q': 'data'},
        )
        for record in data['searchFairsharingRecords']['records'][:1]:
            await self.graphql(QUERY_RECORD_ASSOCIATIONS, {'id': record['id']})

    async def graphql(self, query: str, variables: dict | None = None) -> dict:
        response = await self.client.post(
            f'{self.cfg.fairsharing_api}/graphql',
            json={'query': query, 'variables': variables or {}},
            headers={
                'Accept': 'application/json',
                'X-GraphQL-Key': self.graphql_key,
            },
            timeout=self.cfg.timeout,
        )
        if response.status_code in KEY_REJECTED:
            msg = 'FAIRsharing rejected the GraphQL key'
            raise KeyRejectedError(msg)
        response.raise_for_status()
        result = response.json()
        if result.get('errors') or 'data' not in result:
            msg = f'FAIRsharing GraphQL error: {result.get("errors")}'
            raise FAIRsharingError(msg)
        return result['data']

    async def search(self, registry: str, q: str) -> list[dict]:
        key = (registry.lower(), q.strip().lower())
        cached = self.search_cache.get(key)
        if cached is not None:
            return cached
        data = await self.graphql(
            QUERY_SEARCH,
            {
                'registry': [registry] if registry else None,
                'q': q,
            },
        )
        records = data['searchFairsharingRecords']['records'] or []
        self.search_cache.put(key, records)
        return records

    async def record_with_associations(self, record_id: int) -> dict | None:
        cached = self.record_cache.get(record_id)
        if cached is not None:
            return cached
        data = await self.graphql(
            QUERY_RECORD_ASSOCIATIONS,
            {'id': record_id},
        )
        record = data.get('fairsharingRecord')
        if record is not None:
            self.record_cache.put(record_id, record)
        return record
