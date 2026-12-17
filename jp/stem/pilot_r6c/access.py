"""Verify Cloudflare Access user assertions with a bounded trusted JWKS cache."""
import base64
from dataclasses import dataclass
import json
from http.client import HTTPSConnection, HTTPException
import re
import ssl
import time

import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from pilot_r5.store import Rejected, need

TEAM = re.compile(r'https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.cloudflareaccess\.com')
AUD = re.compile(r'[a-f0-9]{64}')
IDENT = re.compile(r'[A-Za-z0-9_-]{1,128}')
ASSERTION_ALPHABET = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-')
CERT_PATH = '/cdn-cgi/access/certs'
HOST = 'learn.jigyasapath.org'
ORIGIN = 'https://'+HOST
MAX_JWKS = 65536


@dataclass(frozen=True)
class AccessConfig:
    issuer: str
    audience: str

    def __post_init__(self):
        need(isinstance(self.issuer, str) and TEAM.fullmatch(self.issuer)
             and isinstance(self.audience, str) and AUD.fullmatch(self.audience),
             'access_config_invalid')

    @property
    def jwks_url(self):
        return self.issuer+CERT_PATH


@dataclass(frozen=True)
class Admission:
    subject: str
    expires: int


def unique(items):
    result = {}
    for name, value in items:
        need(name not in result, 'access_denied')
        result[name] = value
    return result


def strict_json(data):
    def invalid(_):
        raise Rejected('access_denied')
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def segment(part):
    return strict_json(base64.urlsafe_b64decode(part+'='*(-len(part)%4)))


def fetch_keys(config):
    # Direct TLS transport: no environment proxies or automatic redirects.
    # Explicit properties retain certificate-chain and DNS-hostname checks.
    context = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = True
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    connection = HTTPSConnection(config.issuer.removeprefix('https://'),
                                 timeout=5, context=context)
    try:
        connection.request('GET', CERT_PATH, headers={'Accept':'application/json'})
        response = connection.getresponse()
        need(response.status == 200 and
             response.headers.get_content_type() == 'application/json', 'jwks_unavailable')
        data = response.read(MAX_JWKS+1)
    except (OSError, HTTPException):
        raise Rejected('jwks_unavailable') from None
    finally:
        connection.close()
    need(len(data) <= MAX_JWKS, 'jwks_unavailable')
    return strict_json(data)


def parse_keys(doc):
    need(isinstance(doc, dict), 'jwks_invalid')
    keys = doc.get('keys')
    need(isinstance(keys, list) and 1 <= len(keys) <= 8, 'jwks_invalid')
    result = {}
    for entry in keys:
        need(isinstance(entry, dict), 'jwks_invalid')
        kid = entry.get('kid')
        need(isinstance(kid, str) and IDENT.fullmatch(kid) and kid not in result
             and entry.get('kty') == 'RSA' and entry.get('alg') == 'RS256'
             and entry.get('use') == 'sig'
             and not set(entry)&{'d','p','q','dp','dq','qi','oth'}, 'jwks_invalid')
        key = jwt.PyJWK.from_dict(entry, algorithm='RS256').key
        need(isinstance(key, RSAPublicKey) and 2048 <= key.key_size <= 4096, 'jwks_invalid')
        result[kid] = key
    return result


class KeyCache:
    """Single-threaded origin; one trusted fetch per 15s at most."""
    def __init__(self, config, fetch=fetch_keys, clock=time.monotonic):
        self.config, self.fetch, self.clock = config, fetch, clock
        self.keys, self.until, self.next_fetch = {}, 0, float('-inf')

    def get(self, kid):
        now = self.clock()
        if now < self.until and kid in self.keys:
            return self.keys[kid]
        need(now >= self.next_fetch, 'jwks_unavailable')
        self.next_fetch = now+15
        try:
            keys = parse_keys(self.fetch(self.config))
        except (OSError, ValueError, TypeError, KeyError, jwt.PyJWTError, OverflowError, RecursionError):
            # A failed refresh invalidates the cache, never serving stale keys.
            self.keys, self.until = {}, 0
            raise Rejected('jwks_unavailable') from None
        self.keys, self.until = keys, self.clock()+300
        need(kid in keys, 'access_denied')
        return keys[kid]


def verify(headers, config, cache):
    values = headers.get_all('Cf-Access-Jwt-Assertion', [])
    need(len(values)==1 and isinstance(values[0],str) and len(values[0])<=16384,
         'access_denied')
    token = values[0]
    # Exactly three nonempty base64url segments, with bounded linear work.
    parts = token.split('.', 3)
    need(len(parts)==3 and all(part and ASSERTION_ALPHABET.issuperset(part)
                              for part in parts), 'access_denied')
    try:
        header, untrusted = segment(parts[0]), segment(parts[1])
        need(isinstance(header, dict) and isinstance(untrusted, dict)
             and set(header)<= {'alg','kid','typ'} and header.get('alg')=='RS256'
             and isinstance(header.get('kid'), str) and IDENT.fullmatch(header['kid'])
             and header.get('typ','JWT')=='JWT', 'access_denied')
        key = cache.get(header['kid'])
        claims = jwt.decode(token, key, algorithms=['RS256'], audience=config.audience,
                            issuer=config.issuer,
                            options={'require':['exp','iat','iss','aud','sub','type']})
        need(claims['type']=='app' and claims['aud']==[config.audience]
             and isinstance(claims['sub'], str) and IDENT.fullmatch(claims['sub'])
             and type(claims['exp']) is int and type(claims['iat']) is int
             and claims['exp']>claims['iat'] and ('nbf' not in claims or type(claims['nbf']) is int)
             and not set(claims)&{'common_name','service_token_id','service_token_status'},
             'access_denied')
    except (jwt.PyJWTError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        raise Rejected('access_denied') from None
    return Admission(claims['sub'], claims['exp'])
