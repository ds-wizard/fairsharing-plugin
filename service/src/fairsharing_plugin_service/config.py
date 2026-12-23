import dataclasses
import os

DEFAULT_FAIRSHARING_API = 'https://api.fairsharing.org'


@dataclasses.dataclass(frozen=True)
class Config:
    fairsharing_api: str
    # used when the plugin settings have no key
    fairsharing_graphql_key: str
    # Wizard API URLs the service may send the user's token to; '*' allows any
    wizard_api_urls: tuple[str, ...]
    timeout: float = 30.0
    # Fernet key for the FAIRsharing keys in the plugin settings
    encryption_key: str = ''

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
            encryption_key=os.environ.get('FAIRSHARING_ENCRYPTION_KEY', ''),
        )

    def is_allowed_wizard_api_url(self, url: str) -> bool:
        return (
            '*' in self.wizard_api_urls
            or url.rstrip('/') in self.wizard_api_urls
        )
