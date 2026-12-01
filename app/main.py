from contextlib import asynccontextmanager
from pathlib import Path
import os

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from . import db

BASE = Path(__file__).resolve().parent


def create_app(database: Path | None = None) -> FastAPI:
    path = Path(database or os.environ.get('PROPERTYDESK_DB', BASE.parent / 'data' / 'propertydesk.sqlite3'))

    @asynccontextmanager
    async def lifespan(app):
        db.initialize(path)
        yield

    app = FastAPI(title='PropertyDesk', docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.mount('/static', StaticFiles(directory=BASE / 'static'), name='static')
    templates = Jinja2Templates(directory=BASE / 'templates')

    def render(request, template, section, status_code=200, **context):
        return templates.TemplateResponse(request=request, name=template,
            context={'section': section, **context}, status_code=status_code)

    @app.get('/')
    def dashboard(request: Request):
        return render(request, 'dashboard.html', 'dashboard', stats=db.stats(path))

    @app.get('/clients')
    def client_list(request: Request, q: str = ''):
        q = q.strip()
        return render(request, 'clients.html', 'clients', clients=db.clients(path, q), q=q)

    @app.get('/clients/{client_id}')
    def client_detail(request: Request, client_id: str):
        try:
            value = int(client_id) if client_id.isascii() and client_id.isdecimal() and len(client_id) <= 19 else 0
        except ValueError:
            value = 0
        if 0 < value <= 2**63 - 1:
            client, properties = db.client_detail(path, value)
            if client is not None:
                return render(request, 'client.html', 'clients', client=client, properties=properties)
        return render(request, '404.html', 'clients', status_code=404)

    @app.get('/properties')
    def property_list(request: Request):
        return render(request, 'properties.html', 'properties', properties=db.properties(path))

    return app

app = create_app()
