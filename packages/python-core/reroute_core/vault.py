"""Credentials, read from Cloudflare KV at run time and never written to disk.

WHY NOT A DOTFILE. The scraper keys used to live in `deploy/cloudflare/scrapers.env`, and the pass
that reads them still defaults to that path — which does not exist on this box, so
`badge_scraper_pass.py` has been exiting 1 with "no usable vendor keys" rather than doing anything.
A file that has to be copied to every machine is a file that is missing on one of them, and the
failure is silent because a missing key is indistinguishable from a key with no balance.

There are two namespaces, in account 497d1738…:

    Proxy           a5ecd6da…   20 keys across 11 scraping/proxy vendors
    Seller Central  3d72c7eb…   APP_ID / CLIENT_IDENTIFIER / CLIENT_SECRET for the SP-API LWA app

WHAT THIS DELIBERATELY DOES NOT DO
----------------------------------
It never writes a value anywhere — not to a temp file, not to the api log, not into an exception
message. `redact()` is applied on every path that can reach a human, the same way
`integrations/keepa/client.py` handles KEEPA_API_KEY, because the one place a key reliably leaks is
the traceback nobody expected to see.

It also never *writes* to KV. This is a read-only view of a vault a human curates in the dashboard.

AUTH, AND THE TRAP
------------------
`~/.env` contains a 32-character `CF_API_TOKEN`. That is a Global API Key, not a bearer token, and
Cloudflare answers it with `Invalid format for Authorization header [code: 6111]`. Worse, wrangler
auto-loads `.env` from the working directory, so *any* wrangler command run from `~` picks it up and
fails even when a perfectly good OAuth session exists. Both symptoms look like "the vault is down".

So this module validates the token's shape before spending a round trip on it and says which of the
two problems you have.

    from core.vault import Vault
    v = Vault.proxy()
    key = v.get("SCRAPING_BEE_API")        # str, or None if the key is not in the namespace
    for name in v.keys(): ...              # key names only — cheap, and safe to log
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ACCOUNT = os.environ.get("CF_ACCOUNT_ID", "497d1738b55a4a5f60fb912546dc6973")

# Namespace ids are configuration, not secrets — they are useless without the token, and having
# them here means a fresh box needs one environment variable instead of four.
NS_PROXY = "a5ecd6da954d4c4c835864d38c1b3858"
NS_SELLER_CENTRAL = "3d72c7ebaef744a0b5da149bbc0f1d0e"

API = "https://api.cloudflare.com/client/v4"

# What we are guarding against is the GLOBAL API KEY, which is 32-37 hex characters and which this
# endpoint rejects with a confusing 6111. Everything else that reaches here is a bearer token: a
# scoped API token is 40 chars, a wrangler OAuth token is ~93. Matching only the 40-char form
# rejected the OAuth token outright, which meant the one credential actually available on this
# machine could not be passed in explicitly.
_GLOBAL_KEY_RE = re.compile(r"^[0-9a-f]{32,37}$")
_BEARER_RE = re.compile(r"^[A-Za-z0-9_.-]{40,200}$")


class VaultError(RuntimeError):
    pass


def redact(text: str, *secrets: str) -> str:
    """Blank every known secret out of a string. Called on anything that can reach a log."""
    out = str(text)
    for s in secrets:
        if s and len(s) > 6:
            out = out.replace(s, f"{s[:3]}…{s[-2:]}")
    return out


def mask(secret: str | None) -> str:
    """How a key is allowed to appear on a dashboard: length and last four, never the value.

    Last-four is enough to tell two keys from the same vendor apart when one of them stops
    working, which is the only question the UI ever needs to answer about a key's identity.
    """
    if not secret:
        return "—"
    return f"…{secret[-4:]} ({len(secret)}ch)" if len(secret) > 8 else "…" + "•" * len(secret)


def _wrangler_oauth() -> str | None:
    """The `wrangler login` session, used as a fallback so a laptop works before a scoped token
    exists. It is deliberately NOT the primary: it expires in hours, only wrangler renews it, and
    it carries the full account scope rather than KV-read. The box must have CF_KV_TOKEN.
    """
    path = pathlib.Path.home() / ".wrangler" / "config" / "default.toml"
    try:
        text = path.read_text()
    except OSError:
        return None
    tok = exp = None
    for line in text.splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"')
        if k == "oauth_token":
            tok = v
        elif k == "expiration_time":
            exp = v
    if not tok:
        return None
    # An expired OAuth token answers 401, which reads as "the vault is down". Refuse it here so
    # the message names `wrangler login` instead — but try a renewal first.
    #
    # THIS TOKEN LASTS ONE HOUR and only wrangler renews it, which makes it a poor thing for an
    # unattended timer to depend on. Measured: the vendor relay ran fine all morning while wrangler
    # commands were being issued alongside it, then its 10:42 firing died with "no usable
    # Cloudflare credential" because the hour had simply run out. The sweep stopped and nothing
    # said so until the next person looked.
    #
    # Wrangler holds a refresh_token and will use it on any command, so `whoami` is the cheapest
    # possible renewal. One attempt, short timeout, and only when the token is actually stale — if
    # it fails we fall through to the same honest error as before.
    if exp and _expired(exp):
        _renew_wrangler_oauth()
        try:
            text = path.read_text()
        except OSError:
            return None
        tok = exp = None
        for line in text.splitlines():
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"')
            if k == "oauth_token":
                tok = v
            elif k == "expiration_time":
                exp = v
        if not tok or (exp and _expired(exp)):
            return None
    return tok


def _expired(exp: str) -> bool:
    try:
        return datetime.fromisoformat(exp.replace("Z", "+00:00")) <= datetime.now(timezone.utc)
    except ValueError:
        return False        # unparseable: let the API decide rather than refusing a good token


def _renew_wrangler_oauth() -> None:
    """Ask wrangler to refresh its own session. Best effort, never raises.

    `whoami` is a read that happens to renew, so this borrows wrangler's refresh_token flow rather
    than reimplementing Cloudflare's OAuth exchange — one fewer thing to get subtly wrong about a
    credential. Silent on failure because the caller's error message is already the right one.
    """
    exe = pathlib.Path.home() / "node_modules" / ".bin" / "wrangler"
    if not exe.exists():
        return
    try:
        env = {k: v for k, v in os.environ.items()
               # Wrangler prefers these over its OAuth session, and in this environment
               # CF_API_TOKEN holds a Global API Key — leaving them set makes the refresh a no-op.
               if k not in ("CF_API_TOKEN", "CLOUDFLARE_API_TOKEN", "CF_API_EMAIL")}
        # FROM AN EMPTY DIRECTORY, which is the trap this module's header describes: wrangler
        # auto-loads `.env` from its working directory, and `~/.env` holds a Global API Key. Run
        # from home, the refresh picks that up and fails in exactly the way it is meant to repair.
        with tempfile.TemporaryDirectory() as clean:
            subprocess.run([str(exe), "whoami"], capture_output=True, timeout=90,
                           cwd=clean, env=env, check=False)
    except Exception:
        pass


def _token() -> str:
    tok = os.environ.get("CF_KV_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or ""
    tok = tok.strip().strip("'\"")
    # CF_API_TOKEN is never consulted: in this environment it holds a Global API Key, and
    # preferring it would make every other credential unreachable behind a 6111.
    if tok and _GLOBAL_KEY_RE.match(tok):
        raise VaultError(
            f"CF_KV_TOKEN is {len(tok)} hex chars — that is the Global API Key, not an API token. "
            "This endpoint rejects it as 6111. Mint a scoped token instead.")
    if tok and not _BEARER_RE.match(tok):
        raise VaultError(f"CF_KV_TOKEN is {len(tok)} chars of an unrecognised shape — a scoped "
                         "API token is 40 chars, a wrangler OAuth token ~93.")
    if not tok:
        tok = _wrangler_oauth() or ""
    if not tok:
        raise VaultError(
            "no usable Cloudflare credential. Either set CF_KV_TOKEN to an API token with "
            f"KV:read on account {ACCOUNT[:8]}… (dash.cloudflare.com → My Profile → API Tokens), "
            "or run `wrangler login` from a directory that has no .env — wrangler auto-loads "
            "`.env` from the working directory and ~/.env's CF_API_TOKEN breaks the session.")
    return tok


VAULT_FILE_ENV = "VAULT_FILE"


def _vault_file() -> dict | None:
    """A materialised subset of the vault, for a machine that has no Cloudflare credential.

    THE BOX IS THE WHOLE REASON. `wrangler login` sessions expire hourly and only wrangler renews
    them, so an unattended sweep on EC2 cannot depend on one, and minting a scoped CF_KV_TOKEN is a
    dashboard action — the OAuth session is refused by /user/tokens with 9109. Materialising the
    handful of keys one job actually needs takes neither.

    IT IS DELIBERATELY NARROWER THAN A TOKEN, not a convenience shortcut. A KV:read token carries
    the whole account, which includes the Seller Central namespace holding the SP-API LWA
    credentials. A file holding ten trial scraper keys — the ones a drain is about to spend to zero
    — cannot reach anything else. Smaller blast radius for this job, not larger.

    Opt-in only: without VAULT_FILE set, nothing here runs and KV is the only source. The
    constructor says out loud which path it took, because a silent fallback to a stale file is how
    a sweep ends up quietly running on keys that were rotated last week.
    """
    path = os.environ.get(VAULT_FILE_ENV, "").strip()
    if not path:
        return None
    p = pathlib.Path(path).expanduser()
    try:
        raw = p.read_text()
    except OSError as e:
        raise VaultError(f"{VAULT_FILE_ENV}={path} is set but unreadable: {e.__class__.__name__}")
    mode = p.stat().st_mode & 0o077
    if mode:
        raise VaultError(f"{path} is group/world readable (mode {oct(p.stat().st_mode & 0o777)}) "
                         "— it holds live vendor keys. chmod 600 it.")
    try:
        doc = json.loads(raw)
    except ValueError:
        raise VaultError(f"{path} is not JSON — expected an object of {{name: value}}") from None
    if not isinstance(doc, dict):
        raise VaultError(f"{path} must be a JSON object of {{name: value}}")
    return {k: v for k, v in doc.items() if isinstance(v, str)}


class Vault:
    """Read-only view of one KV namespace."""

    def __init__(self, namespace: str, label: str = ""):
        self.namespace = namespace
        self.label = label or namespace[:8]
        self._file = _vault_file()
        # A materialised vault needs no Cloudflare credential, and asking for one would defeat the
        # point: this path exists precisely because the box has none.
        self._token = "" if self._file is not None else _token()
        self._cache: dict[str, str | None] = {}
        self._names: list[str] | None = None
        if self._file is not None:
            print(f"[vault] {self.label}: reading {len(self._file)} materialised key(s) from "
                  f"{os.environ.get(VAULT_FILE_ENV)} — NOT Cloudflare KV", file=sys.stderr)

    @classmethod
    def proxy(cls) -> "Vault":
        return cls(NS_PROXY, "Proxy")

    @classmethod
    def seller_central(cls) -> "Vault":
        return cls(NS_SELLER_CENTRAL, "Seller Central")

    # -- http ---------------------------------------------------------------------------------

    def _req(self, path: str, raw: bool, _retry: bool = True) -> str | None:
        url = f"{API}/accounts/{ACCOUNT}/storage/kv/namespaces/{self.namespace}{path}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self._token}"})
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None      # a key that was never written is not an error
            if e.code == 401 and _retry:
                # The wrangler OAuth session expires hourly and rotates in place, so a long run
                # can be holding a token that was valid when the process started and is not now.
                # Re-reading the file costs nothing and recovers the common case; it will not
                # save a run longer than the session, which is why CF_KV_TOKEN is required on the
                # box rather than optional.
                fresh = _wrangler_oauth()
                if fresh and fresh != self._token:
                    self._token = fresh
                    return self._req(path, raw, _retry=False)
            detail = redact(e.read().decode()[:200], self._token)
            raise VaultError(f"KV {self.label} HTTP {e.code}: {detail}") from None
        except Exception as e:
            raise VaultError(f"KV {self.label} unreachable: {redact(str(e)[:150], self._token)}") \
                from None
        return body

    # -- api ----------------------------------------------------------------------------------

    def keys(self) -> list[str]:
        """Every key name in the namespace. Names are not secrets and are safe to print."""
        if self._file is not None:
            return sorted(self._file)
        if self._names is None:
            body = self._req("/keys?limit=1000", raw=False) or '{"result":[]}'
            self._names = [k["name"] for k in (json.loads(body).get("result") or [])]
        return list(self._names)

    def get(self, name: str) -> str | None:
        """One value. Cached for the life of the process — a sweep asks for the same key per
        request, and 36,000 round trips to Cloudflare to re-read a string that cannot change
        mid-run would be its own rate limit."""
        if self._file is not None:
            val = self._file.get(name)
            return val.strip() or None if isinstance(val, str) else None
        if name not in self._cache:
            self._cache[name] = (self._req(f"/values/{urllib.parse.quote(name, safe='')}",
                                           raw=True) or None)
            if self._cache[name] is not None:
                self._cache[name] = self._cache[name].strip()
        return self._cache[name] or None

    def get_all(self, *names: str) -> dict[str, str | None]:
        return {n: self.get(n) for n in names}

    def secrets(self) -> tuple[str, ...]:
        """Everything read so far, for handing to `redact()`.

        A materialised vault returns its whole contents rather than only what was read: the file is
        already in memory, and a key that leaks into a traceback before anything called `get()` on
        it is exactly the case `redact` exists for.
        """
        if self._file is not None:
            return tuple(v for v in self._file.values() if v)
        return tuple(v for v in self._cache.values() if v)


def main() -> int:
    """`python3 -m core.vault` — prove the token works without printing a single value."""
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "proxy"
    v = Vault.seller_central() if which.startswith("seller") else Vault.proxy()
    names = v.keys()
    print(f"vault {v.label} · {len(names)} keys · account {ACCOUNT[:8]}…")
    for n in sorted(names):
        print(f"  {n:36} {mask(v.get(n))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
