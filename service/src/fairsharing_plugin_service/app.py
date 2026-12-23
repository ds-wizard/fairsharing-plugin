import contextlib
import logging
from collections.abc import AsyncIterator

import fastapi
import fastapi.middleware.cors
import httpx
import pydantic
from pydantic.alias_generators import to_camel

from . import logic
from .config import Config
from .fairsharing import FAIRsharingClient, FAIRsharingError
from .wizard import WizardClient, fairsharing_picks

LOG = logging.getLogger(__name__)


class ProjectContext(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(alias_generator=to_camel)

    wizard_api_url: str
    project_uuid: str
    user_token: str


class SearchRequest(ProjectContext):
    registry: str = ''
    q: str = ''
    policy_mode: logic.PolicyMode = 'none'


def create_app(
    cfg: Config | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> fastapi.FastAPI:
    cfg = cfg or Config.from_env()

    @contextlib.asynccontextmanager
    async def lifespan(app: fastapi.FastAPI) -> AsyncIterator[None]:
        async with httpx.AsyncClient(transport=transport) as client:
            app.state.fs = FAIRsharingClient(cfg, client)
            app.state.wizard = WizardClient(client)
            yield

    app = fastapi.FastAPI(
        title='FAIRsharing Plugin Service',
        version='0.1.0',
        lifespan=lifespan,
    )

    app.add_middleware(
        middleware_class=fastapi.middleware.cors.CORSMiddleware,  # type: ignore
        allow_origins=['*'],
        allow_methods=['*'],
        allow_headers=['*'],
    )

    async def picks(ctx: ProjectContext) -> list[dict]:
        if not cfg.is_allowed_wizard_api_url(ctx.wizard_api_url):
            raise fastapi.HTTPException(403, 'Wizard API URL not allowed')
        try:
            replies = await app.state.wizard.get_replies(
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

    @app.exception_handler(FAIRsharingError)
    @app.exception_handler(httpx.HTTPError)
    def upstream_error(
        _: fastapi.Request,
        exc: Exception,
    ) -> fastapi.responses.JSONResponse:
        LOG.warning('Upstream error: %s', exc)
        return fastapi.responses.JSONResponse(
            {'detail': 'FAIRsharing is not available'},
            status_code=502,
        )

    @app.get('/health')
    async def health_check() -> dict:
        return {'status': 'healthy'}

    @app.post('/search')
    async def post_search(req: SearchRequest) -> list[dict]:
        return await logic.search(
            app.state.fs,
            req.registry,
            req.q,
            req.policy_mode,
            await picks(req),
        )

    @app.post('/compliance')
    async def post_compliance(req: ProjectContext) -> list[dict]:
        return await logic.compliance(app.state.fs, await picks(req))

    return app
