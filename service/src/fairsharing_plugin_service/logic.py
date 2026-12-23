import asyncio
from typing import Literal

from .fairsharing import FAIRsharingClient
from .wizard import is_policy

PolicyMode = Literal['none', 'boost', 'only']


def _same_registry(record: dict, registry: str) -> bool:
    return (
        not registry
        or str(record.get('registry', '')).lower() == registry.lower()
    )


def _recommended(policy: dict) -> list[dict]:
    # other labels (related_to, extends, deprecates) link policies together
    return [
        assoc['linkedRecord']
        for assoc in policy.get('recordAssociations') or []
        if assoc.get('recordAssocLabel') == 'recommends'
        and assoc.get('linkedRecord')
    ]


async def chosen_policies(
    fs: FAIRsharingClient,
    picks: list[dict],
) -> list[dict]:
    # Policy records with their associations for policies in the replies.
    ids = list(dict.fromkeys(p['id'] for p in picks if is_policy(p)))
    records = await asyncio.gather(
        *(fs.record_with_associations(i) for i in ids),
    )
    return [r for r in records if r is not None]


def recommendations(policies: list[dict]) -> dict[int, dict]:
    # Records linked from the policies: id -> record + recommendedBy.
    result: dict[int, dict] = {}
    for policy in policies:
        for linked in _recommended(policy):
            entry = result.setdefault(
                linked['id'],
                {**linked, 'recommendedBy': []},
            )
            entry['recommendedBy'].append(
                {'id': policy['id'], 'name': policy.get('name')},
            )
    return result


def _matches(record: dict, q: str) -> bool:
    q = q.strip().lower()
    return not q or any(
        q in str(record.get(field) or '').lower()
        for field in ('name', 'abbreviation', 'doi')
    )


async def search(
    fs: FAIRsharingClient,
    registry: str,
    q: str,
    mode: PolicyMode,
    picks: list[dict],
) -> list[dict]:
    recommended = {}
    if mode != 'none':
        recommended = recommendations(await chosen_policies(fs, picks))
    if mode == 'only':
        # filter the policies' records locally: FAIRsharing search is
        # capped at 50 results and could miss some of them
        return [
            r
            for r in recommended.values()
            if _same_registry(r, registry) and _matches(r, q)
        ]
    records = await fs.search(registry, q) if q.strip() else []
    records = [
        {
            **r,
            'recommendedBy': recommended.get(r['id'], {}).get(
                'recommendedBy',
                [],
            ),
        }
        for r in records
    ]
    if mode == 'boost':
        found = {r['id'] for r in records}
        # recommended records matching the query that search did not return
        records += [
            r
            for r in recommended.values()
            if r['id'] not in found
            and _same_registry(r, registry)
            and _matches(r, q)
        ]
        records.sort(key=lambda r: not r['recommendedBy'])  # stable
    return records


async def compliance(fs: FAIRsharingClient, picks: list[dict]) -> list[dict]:
    # for each chosen policy, what it recommends, the chosen records first
    chosen = {p['id'] for p in picks}
    return [
        {
            'policy': {
                k: v for k, v in policy.items() if k != 'recordAssociations'
            },
            'records': sorted(
                (
                    {**record, 'chosen': record['id'] in chosen}
                    for record in _recommended(policy)
                ),
                key=lambda r: (not r['chosen'], r['registry'], r['name']),
            ),
        }
        for policy in await chosen_policies(fs, picks)
    ]
