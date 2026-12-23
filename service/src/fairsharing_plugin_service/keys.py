import json
import logging

import cryptography.fernet

LOG = logging.getLogger(__name__)


class KeyUnreadableError(Exception):
    pass


class KeyCipher:
    """
    Encrypts the FAIRsharing keys kept in the plugin settings.

    The wizard sends plugin settings to every signed-in user, so a key is
    stored encrypted there, together with the wizard it may be used from.
    """

    def __init__(self, encryption_key: str) -> None:
        self.fernet = None
        if encryption_key:
            try:
                self.fernet = cryptography.fernet.Fernet(encryption_key)
            except ValueError:
                # not raised: it would stop every plugin in the gateway
                LOG.exception('FAIRSHARING_ENCRYPTION_KEY is not a Fernet key')

    @property
    def available(self) -> bool:
        return self.fernet is not None

    def encrypt(self, key: str, wizard_api_url: str) -> str:
        if self.fernet is None:
            raise KeyUnreadableError
        data = json.dumps({'key': key, 'wizard': wizard_api_url.rstrip('/')})
        return self.fernet.encrypt(data.encode()).decode()

    def decrypt(self, encrypted_key: str, wizard_api_url: str) -> str:
        if self.fernet is None:
            raise KeyUnreadableError
        try:
            data = json.loads(self.fernet.decrypt(encrypted_key))
        except cryptography.fernet.InvalidToken as e:
            raise KeyUnreadableError from e
        if data['wizard'] != wizard_api_url.rstrip('/'):
            raise KeyUnreadableError
        return data['key']
