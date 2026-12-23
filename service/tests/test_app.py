import json

import cryptography.fernet
import fastapi.testclient
import httpx
import pytest

from fairsharing_plugin_service import create_app
from fairsharing_plugin_service.config import Config
from fairsharing_plugin_service.keys import KeyUnreadableError

WIZARD = 'http://wizard.test/wizard-api'
FS = 'http://fs.test'

POLICY = {'id': 1, 'name': 'Funder Policy', 'registry': 'Policy'}
STD_A = {'id': 10, 'name': 'Alpha Format', 'abbreviation': 'AF',
         'registry': 'Standard'}
STD_B = {'id': 11, 'name': 'Beta Format', 'registry': 'Standard'}
DB_C = {'id': 20, 'name': 'Gamma Repository', 'registry': 'Database'}
STD_D = {'id': 12, 'name': 'Delta Format', 'registry': 'Standard'}


def reply(raw: dict) -> dict:
    return {'value': {'type': 'IntegrationReply', 'value': {
        'type': 'IntegrationType', 'value': raw['name'],
        'raw': {**raw, 'source': 'fairsharing'},
    }}}


class Upstream:
    """Fake FAIRsharing and Wizard APIs, recording GraphQL calls."""

    def __init__(self) -> None:
        self.graphql_calls: list[dict] = []
        self.keys = {'secret'}
        self.fairsharing_down = False

    def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == f'{WIZARD}/projects/p1/questionnaire':
            if request.headers['Authorization'] != 'Bearer user-token':
                return httpx.Response(401)
            return httpx.Response(200, json={'replies': {
                'ch.q1.it1.q2': reply(POLICY),
                'ch.q3': reply(STD_A),
                'ch.q4': {'value': {'type': 'StringReply', 'value': 'x'}},
            }})
        if url == f'{WIZARD}/plugin-settings?tenant=true':
            token = request.headers['Authorization']
            return httpx.Response(200 if token == 'Bearer admin' else 403,
                                  json=[])
        if url == f'{FS}/graphql':
            if self.fairsharing_down:
                raise httpx.ConnectError('down')
            if request.headers.get('X-GraphQL-Key') not in self.keys:
                return httpx.Response(501, json={'error': 'Not found.'})
            body = json.loads(request.content)
            self.graphql_calls.append(body)
            if 'searchFairsharingRecords' in body['query']:
                return httpx.Response(200, json={'data': {
                    'searchFairsharingRecords': {'records': [STD_D, STD_B]},
                }})
            return httpx.Response(200, json={'data': {'fairsharingRecord': {
                **POLICY,
                'recordAssociations': [
                    {'recordAssocLabel': 'recommends', 'linkedRecord': STD_A},
                    {'recordAssocLabel': 'recommends', 'linkedRecord': STD_B},
                    {'recordAssocLabel': 'recommends', 'linkedRecord': DB_C},
                    {'recordAssocLabel': 'related_to', 'linkedRecord': STD_D},
                ],
            }}})
        return httpx.Response(404)


@pytest.fixture
def upstream() -> Upstream:
    return Upstream()


@pytest.fixture
def client(upstream: Upstream):
    cfg = Config(FS, 'secret', (WIZARD,))
    app = create_app(cfg, httpx.MockTransport(upstream.handle))
    with fastapi.testclient.TestClient(app) as c:
        yield c


CTX = {'wizardApiUrl': WIZARD, 'projectUuid': 'p1', 'userToken': 'user-token'}


def ids(response: httpx.Response) -> list[int]:
    assert response.status_code == 200, response.text
    return [r['id'] for r in response.json()]


def test_plain_search(client, upstream):
    res = client.post('/search', json={**CTX, 'registry': 'standard',
                                       'q': 'format'})
    assert ids(res) == [12, 11]
    assert upstream.graphql_calls[0]['variables'] == {
        'registry': ['standard'], 'q': 'format',
    }
    assert all(r['recommendedBy'] == [] for r in res.json())


def test_boost_puts_recommended_first_and_adds_missing(client):
    res = client.post('/search', json={**CTX, 'registry': 'standard',
                                       'q': 'format', 'policyMode': 'boost'})
    # B is recommended and found, A is recommended but not found by search
    assert ids(res) == [11, 10, 12]
    assert res.json()[0]['recommendedBy'] == [
        {'id': 1, 'name': 'Funder Policy'},
    ]


def test_only_filters_recommended_by_registry_and_query(client, upstream):
    res = client.post('/search', json={**CTX, 'registry': 'standard',
                                       'q': 'af', 'policyMode': 'only'})
    assert ids(res) == [10]
    res = client.post('/search', json={**CTX, 'registry': 'database',
                                       'policyMode': 'only'})
    assert ids(res) == [20]
    # no FAIRsharing search, the policy record is cached
    assert len(upstream.graphql_calls) == 1


def test_compliance(client):
    res = client.post('/compliance', json=CTX)
    assert res.status_code == 200
    [policy] = res.json()
    assert policy['policy']['name'] == 'Funder Policy'
    assert {r['id']: r['chosen'] for r in policy['records']} == {
        10: True, 11: False, 20: False,
    }


def test_rejected_graphql_key_is_bad_gateway(upstream):
    app = create_app(
        Config(FS, 'wrong', (WIZARD,)), httpx.MockTransport(upstream.handle),
    )
    with fastapi.testclient.TestClient(app) as c:
        assert c.post('/search', json={**CTX, 'q': 'a'}).status_code == 502


def test_works_mounted_in_the_gateway(upstream):
    gateway = fastapi.FastAPI()
    app = create_app(
        Config(FS, 'secret', (WIZARD,)),
        httpx.MockTransport(upstream.handle),
    )
    gateway.mount('/plugin', app)
    with fastapi.testclient.TestClient(gateway) as c:
        response = c.post('/plugin/search', json={**CTX, 'q': 'a'})
    assert response.status_code == 200


def test_rejects_unknown_wizard_and_bad_token(client):
    res = client.post('/search', json={**CTX, 'wizardApiUrl': 'http://evil'})
    assert res.status_code == 403
    res = client.post('/search', json={**CTX, 'userToken': 'nope'})
    assert res.status_code == 401


ENCRYPTION_KEY = cryptography.fernet.Fernet.generate_key().decode()
ADMIN = {'wizardApiUrl': WIZARD, 'userToken': 'admin'}


def make_client(upstream, *, key='secret', encryption_key=ENCRYPTION_KEY,
                wizards=(WIZARD,)):
    cfg = Config(FS, key, wizards, encryption_key=encryption_key)
    return fastapi.testclient.TestClient(
        create_app(cfg, httpx.MockTransport(upstream.handle)),
    )


def connection(client, **body):
    res = client.post('/connection-test', json={**ADMIN, **body})
    assert res.status_code == 200, res.text
    return res.json()


def test_new_key_is_tested_encrypted_and_used(upstream):
    upstream.keys = {'tenant-key'}
    client = make_client(upstream, key='')
    assert connection(client) == {'status': 'noKey', 'encryptedKey': None}
    result = connection(client, newKey=' tenant-key ')
    assert result['status'] == 'ok'
    # the search and the policy lookup
    assert len(upstream.graphql_calls) == 2
    encrypted = result['encryptedKey']
    assert 'tenant-key' not in encrypted
    assert connection(client, encryptedKey=encrypted)['status'] == 'ok'
    search = {**CTX, 'q': 'a'}
    assert client.post('/search', json=search).status_code == 502
    search['encryptedKey'] = encrypted
    assert client.post('/search', json=search).status_code == 200


def test_connection_test_says_what_is_wrong(upstream):
    client = make_client(upstream)
    result = connection(client, newKey='wrong')
    assert result == {'status': 'rejected', 'encryptedKey': None}
    assert connection(client, encryptedKey='junk')['status'] == 'unreadable'
    upstream.fairsharing_down = True
    assert connection(client, newKey='secret')['status'] == 'unavailable'
    for encryption_key in ('', 'not a Fernet key'):
        no_cipher = make_client(upstream, encryption_key=encryption_key)
        result = connection(no_cipher, newKey='secret')
        assert result['status'] == 'noEncryption'


def test_connection_test_is_for_administrators(upstream):
    client = make_client(upstream)
    body = {**ADMIN, 'userToken': 'user-token', 'newKey': 'secret'}
    assert client.post('/connection-test', json=body).status_code == 403
    body = {**ADMIN, 'wizardApiUrl': 'http://evil', 'newKey': 'secret'}
    assert client.post('/connection-test', json=body).status_code == 403
    assert upstream.graphql_calls == []


def test_encrypted_key_works_only_for_its_wizard(upstream):
    client = make_client(upstream)
    encrypted = connection(client, newKey='secret')['encryptedKey']
    cipher = client.app.state.cipher
    assert cipher.decrypt(encrypted, WIZARD + '/') == 'secret'
    with pytest.raises(KeyUnreadableError):
        cipher.decrypt(encrypted, 'http://other.test/wizard-api')


def test_unreadable_key_does_not_fall_back(upstream):
    # the service's own key must not hide that the saved one is broken
    client = make_client(upstream)
    body = {**CTX, 'q': 'a', 'encryptedKey': 'junk'}
    assert client.post('/search', json=body).status_code == 502
