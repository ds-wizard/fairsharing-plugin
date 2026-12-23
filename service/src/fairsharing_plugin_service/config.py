import dataclasses
import os

DEFAULT_FAIRSHARING_API = 'https://api.fairsharing.org'


@dataclasses.dataclass(frozen=True)
class Config:
    fairsharing_api: str
    fairsharing_graphql_key: str
    # Wizard API URLs the service may send the user's token to; '*' allows any
    wizard_api_urls: tuple[str, ...]
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> 'Config':
        urls = os.environ.get('WIZARD_API_URLS', '')
        return cls(
            fairsharing_api=os.environ.get(
                'FAIRSHARING_API',
                DEFAULT_FAIRSHARING_API,
            ).rstrip('/'),
            fairsharing_graphql_key=os.environ.get(
                'FAIRSHARING_GRAPHQL_KEY',
                '',
            ),
            wizard_api_urls=tuple(
                url.strip().rstrip('/')
                for url in urls.split(',')
                if url.strip()
            ),
        )

    def is_allowed_wizard_api_url(self, url: str) -> bool:
        return (
            '*' in self.wizard_api_urls
            or url.rstrip('/') in self.wizard_api_urls
        )
