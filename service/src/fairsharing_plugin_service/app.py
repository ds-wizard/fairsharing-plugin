import logging
from typing import Literal

import fastapi
import fastapi.middleware.cors
import httpx
import pydantic
from pydantic.alias_generators import to_camel
from starlette.datastructures import State

from . import logic
from .config import Config
from .fairsharing import (
    FAIRsharingClient,
    FAIRsharingError,
    KeyRejectedError,
)
from .keys import KeyCipher, KeyUnreadableError
from .wizard import WizardClient, fairsharing_picks

LOG = logging.getLogger(__name__)


class WizardContext(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(alias_generator=to_camel)

    wizard_api_url: str
    user_token: str
    # from the plugin settings; the service's own key is used without it
    encrypted_key: str = pydantic.Field('', max_length=2000)


class ProjectContext(WizardContext):
    project_uuid: str


class SearchRequest(ProjectContext):
    registry: str = ''
    q: str = ''
    policy_mode: logic.PolicyMode = 'none'


class ConnectionTestRequest(WizardContext):
    # a new key to test, and to encrypt when it works
    new_key: str = pydantic.Field('', max_length=500)


class ConnectionTestResult(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    status: Literal[
        'ok',
        'rejected',
        'unavailable',
        'unreadable',
        'noKey',
        'noEncryption',
    ]
    encrypted_key: str | None = None


def _check_wizard(state: State, ctx: WizardContext) -> None:
    if not state.cfg.is_allowed_wizard_api_url(ctx.wizard_api_url):
        raise fastapi.HTTPException(403, 'Wizard API URL not allowed')


def _fairsharing(state: State, ctx: WizardContext) -> FAIRsharingClient:
    if not ctx.encrypted_key:
        return state.fs
    return state.fs.with_key(
        state.cipher.decrypt(ctx.encrypted_key, ctx.wizard_api_url),
    )


async def _picks(state: State, ctx: ProjectContext) -> list[dict]:
    _check_wizard(state, ctx)
    try:
        replies = await state.wizard.get_replies(
            ctx.wizard_api_url,
            ctx.project_uuid,
            ctx.user_token,
        )
    except httpx.HTTPStatusError as e:
        # the user's token is the check that they may use the service
        raise fastapi.HTTPException(
            e.response.status_code,
            'Cannot read the project',
        ) from e
    return fairsharing_picks(replies)


async def _check_administrator(state: State, ctx: WizardContext) -> None:
    _check_wizard(state, ctx)
    try:
        await state.wizard.check_can_change_settings(
            ctx.wizard_api_url,
            ctx.user_token,
        )
    except httpx.HTTPStatusError as e:
        raise fastapi.HTTPException(
            e.response.status_code,
            'Cannot change the plugin settings',
        ) from e


async def _test_connection(
    state: State,
    req: ConnectionTestRequest,
) -> ConnectionTestResult:
    new_key = req.new_key.strip()
    if new_key and not state.cipher.available:
        return ConnectionTestResult(status='noEncryption')
    try:
        fs = state.fs.with_key(new_key) if new_key else _fairsharing(state, req)
        if not fs.graphql_key:
            return ConnectionTestResult(status='noKey')
        await fs.check()
    except KeyUnreadableError:
        return ConnectionTestResult(status='unreadable')
    except KeyRejectedError:
        return ConnectionTestResult(status='rejected')
    except (FAIRsharingError, httpx.HTTPError) as e:
        LOG.warning('FAIRsharing connection test failed: %r', e)
        return ConnectionTestResult(status='unavailable')
    encrypted_key = None
    if new_key:
        encrypted_key = state.cipher.encrypt(new_key, req.wizard_api_url)
    return ConnectionTestResult(status='ok', encrypted_key=encrypted_key)


def create_app(
    cfg: Config | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> fastapi.FastAPI:
    cfg = cfg or Config.from_env()

    app = fastapi.FastAPI(
        title='FAIRsharing Plugin Service',
        version='0.2.0',
    )
    # not in a lifespan: the wizard's gateway mounts this app, and mounted
    # apps do not run theirs
    client = httpx.AsyncClient(transport=transport)
    app.state.fs = FAIRsharingClient(cfg, client)
    app.state.wizard = WizardClient(client)
    app.state.cfg = cfg
    app.state.cipher = KeyCipher(cfg.encryption_key)

    app.add_middleware(
        middleware_class=fastapi.middleware.cors.CORSMiddleware,  # type: ignore
        allow_origins=['*'],
        allow_methods=['*'],
        allow_headers=['*'],
    )

    @app.exception_handler(KeyUnreadableError)
    @app.exception_handler(FAIRsharingError)
    @app.exception_handler(httpx.HTTPError)
    def upstream_error(
        _: fastapi.Request,
        exc: Exception,
    ) -> fastapi.responses.JSONResponse:
        LOG.warning('Upstream error: %r', exc)
        return fastapi.responses.JSONResponse(
            {'detail': 'FAIRsharing is not available'},
            status_code=502,
        )

    @app.get('/health')
    async def health_check() -> dict:
        return {'status': 'healthy'}

    @app.post('/search')
    async def post_search(req: SearchRequest) -> list[dict]:
        chosen = await _picks(app.state, req)
        return await logic.search(
            _fairsharing(app.state, req),
            req.registry,
            req.q,
            req.policy_mode,
            chosen,
        )

    @app.post('/compliance')
    async def post_compliance(req: ProjectContext) -> list[dict]:
        chosen = await _picks(app.state, req)
        return await logic.compliance(_fairsharing(app.state, req), chosen)

    @app.post('/connection-test')
    async def post_connection_test(
        req: ConnectionTestRequest,
    ) -> ConnectionTestResult:
        await _check_administrator(app.state, req)
        return await _test_connection(app.state, req)

    return app
