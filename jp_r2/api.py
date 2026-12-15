"""Loopback demo, isolated model trial, or authenticated demo origin. Never combine modes."""
import hmac
import json
import os
import re
import threading
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from jp.core import LocalProvider, tutor


def create_app(provider=None, origin_token=None):
    if origin_token is not None and (not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', origin_token) or provider is not None):
        raise ValueError('invalid origin configuration')
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    lock = threading.Lock()

    def reply(payload, status=200):
        return JSONResponse(payload, status_code=status, headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

    @app.get('/healthz')
    async def health():
        return reply({'mode':'isolated-model-trial' if provider is not None else 'original-demo'})

    @app.post('/api/tutor')
    async def ask(request: Request):
        if origin_token is not None:
            tokens = request.headers.getlist('x-jp-origin-token')
            if len(tokens) != 1 or not hmac.compare_digest(tokens[0].encode(),origin_token.encode()):
                return reply({'error':'authentication required'},401)
        if request.headers.getlist('content-type') != ['application/json'] or request.headers.get('content-encoding'):
            return reply({'error':'invalid content'},400)
        body = bytearray()
        try:
            async for chunk in request.stream():
                if len(body)+len(chunk)>8192:
                    return reply({'error':'request too large'},413)
                body.extend(chunk)
            payload = json.loads(body)
            if not lock.acquire(blocking=False):
                return reply({'error':'busy'},429)
            try:
                result = await run_in_threadpool(tutor,payload,provider)
            finally:
                lock.release()
            return reply(result)
        except (ValueError, UnicodeError, RecursionError):
            return reply({'error':'invalid request'},400)
        except (OSError,RuntimeError,TypeError):
            return reply({'error':'local provider unavailable'},503)

    return app


def from_env():
    mode=os.environ.get('JP_MODE','demo')
    if mode=='demo':
        return create_app()
    if mode=='origin-demo':
        return create_app(origin_token=os.environ['JP_ORIGIN_TOKEN'])
    if mode=='isolated-trial':
        return create_app(provider=LocalProvider(int(os.environ['JP_OLLAMA_PORT']),os.environ['JP_MODEL'],os.environ['JP_MODEL_DIGEST']))
    raise ValueError('unsupported mode')
