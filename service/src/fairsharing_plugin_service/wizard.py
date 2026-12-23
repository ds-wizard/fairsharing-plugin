import httpx

# marks replies made by this plugin in the integration reply's raw value
REPLY_SOURCE = 'fairsharing'


class WizardClient:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def get_replies(
        self,
        api_url: str,
        project_uuid: str,
        user_token: str,
    ) -> dict:
        response = await self.client.get(
            f'{api_url.rstrip("/")}/projects/{project_uuid}/questionnaire',
            headers={'Authorization': f'Bearer {user_token}'},
        )
        response.raise_for_status()
        return response.json().get('replies') or {}

    async def check_can_change_settings(
        self,
        api_url: str,
        user_token: str,
    ) -> None:
        # the wizard lists plugin settings only to those who may change them
        response = await self.client.get(
            f'{api_url.rstrip("/")}/plugin-settings',
            params={'tenant': 'true'},
            headers={'Authorization': f'Bearer {user_token}'},
        )
        response.raise_for_status()


def fairsharing_picks(replies: dict) -> list[dict]:
    # FAIRsharing records chosen in the project (raw values of replies).
    picks = []
    for reply in replies.values():
        value = reply.get('value') if isinstance(reply, dict) else None
        if (
            not isinstance(value, dict)
            or value.get('type') != 'IntegrationReply'
        ):
            continue
        inner = value.get('value')
        if (
            not isinstance(inner, dict)
            or inner.get('type') != 'IntegrationType'
        ):
            continue
        raw = inner.get('raw')
        if (
            isinstance(raw, dict)
            and raw.get('source') == REPLY_SOURCE
            and isinstance(raw.get('id'), int)
        ):
            picks.append(raw)
    return picks


def is_policy(record: dict) -> bool:
    return str(record.get('registry', '')).lower() == 'policy'
