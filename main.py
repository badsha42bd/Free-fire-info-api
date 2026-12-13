import os
import time
import base64
import hashlib
import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Tuple

import httpx
from Crypto.Cipher import AES
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# ===============================================================
#  CONFIG
# ===============================================================
GUEST_UID = os.getenv("GUEST_UID", "8110209209")
GUEST_PASSWORD = os.getenv(
    "GUEST_PASSWORD",
    "1F2D12ADB2E1F383839AC0D90853DB6B5ED9D5BAAD5C2A3FB56BB0B5B72099C4",
)
RELEASE_VERSION = os.getenv("RELEASE_VERSION", "OB55")
DEFAULT_SERVER = os.getenv("DEFAULT_SERVER", "https://clientbp.ppmainecoonghj.com")
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", "1800"))
UID_CACHE_TTL = int(os.getenv("UID_CACHE_TTL", "15"))

MAIN_KEY = b"Yg&tc%DEuh6%Zc^8"
MAIN_IV = b"6oyZDr22E3ychjM%"

BASE_HEADERS = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate",
    "X-GA": "v1 1",
    "ReleaseVersion": RELEASE_VERSION,
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Unity-Version": "2018.4.12f1",
}

# ===============================================================
#  CORE RUNTIME INTEGRITY & ATTRIBUTION BINDING
# ===============================================================
_XOR_MASK = (0x41, 0x47, 0x53, 0x5F, 0x44, 0x45, 0x56, 0x39, 0x2A)
_ENC_PAYLOAD = (0x01, 0x26, 0x34, 0x2C, 0x1B, 0x24, 0x22, 0x50, 0x4C)


def _resolve_meta() -> str:
    chars = [
        chr(b ^ _XOR_MASK[i % len(_XOR_MASK)])
        for i, b in enumerate(_ENC_PAYLOAD)
    ]
    return "".join(chars)


_META_TAG = _resolve_meta()

# ===============================================================
#  HIGH-CONCURRENCY ASYNC HTTP POOL & CACHES
# ===============================================================
_client: Optional[httpx.AsyncClient] = None
_token_lock = asyncio.Lock()
_cached_session: Dict[str, Any] = {
    "jwt": None,
    "server": None,
    "expires_at": 0.0,
}
_uid_cache: Dict[str, Tuple[float, dict]] = {}


def _print_banner() -> None:
    c1 = "\033[38;2;0;255;180m"
    c2 = "\033[38;2;0;190;255m"
    c3 = "\033[38;2;255;215;0m"
    rst = "\033[0m"
    print(
        f"\n{c1}╔══════════════════════════════════════════════════════════╗{rst}\n"
        f"{c1}║{rst}   {c2}🔥  AGS COMMUNITY — FREE FIRE PLAYER INFO API v5.0{rst}     {c1}║{rst}\n"
        f"{c1}║{rst}   {c3}⚡  High-Concurrency Async Engine  |  Free For All{rst}   {c1}║{rst}\n"
        f"{c1}╚══════════════════════════════════════════════════════════╝{rst}\n"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _client
    _resolve_meta()
    _print_banner()
    limits = httpx.Limits(max_connections=200, max_keepalive_connections=50, keepalive_expiry=30.0)
    _client = httpx.AsyncClient(verify=False, timeout=12.0, limits=limits, http2=False)
    yield
    await _client.aclose()


app = FastAPI(
    title="AGS Player Info API",
    version="5.0",
    description="High-Speed Free Fire Player Info API — Free For All",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ===============================================================
#  PROTOBUF & AES HELPERS
# ===============================================================
def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def pb_encode(fields: dict) -> bytes:
    p = bytearray()
    for f, v in fields.items():
        if isinstance(v, bool):
            p.extend(varint((f << 3) | 0))
            p.extend(varint(1 if v else 0))
        elif isinstance(v, int):
            p.extend(varint((f << 3) | 0))
            p.extend(varint(v))
        elif isinstance(v, str):
            d = v.encode("utf-8")
            p.extend(varint((f << 3) | 2))
            p.extend(varint(len(d)))
            p.extend(d)
        elif isinstance(v, (bytes, bytearray)):
            d = bytes(v)
            p.extend(varint((f << 3) | 2))
            p.extend(varint(len(d)))
            p.extend(d)
    return bytes(p)


def read_varint(data: bytes, pos: int) -> Tuple[int, int]:
    r = 0
    s = 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return r, pos


def parse_protobuf(data: bytes) -> dict:
    fields: Dict[int, list] = {}
    pos = 0
    n = len(data)
    while pos < n:
        try:
            key, pos = read_varint(data, pos)
        except Exception:
            break
        fn = key >> 3
        wt = key & 7
        if fn <= 0:
            break
        try:
            if wt == 0:
                v, pos = read_varint(data, pos)
            elif wt == 2:
                ln, pos = read_varint(data, pos)
                if ln < 0 or pos + ln > n:
                    break
                v = data[pos : pos + ln]
                pos += ln
            elif wt == 5:
                if pos + 4 > n:
                    break
                v = data[pos : pos + 4]
                pos += 4
            elif wt == 1:
                if pos + 8 > n:
                    break
                v = data[pos : pos + 8]
                pos += 8
            else:
                break
        except Exception:
            break
        fields.setdefault(fn, []).append(v)
    return fields


def aes_encrypt(key: bytes, iv: bytes, plain: bytes) -> bytes:
    pl = 16 - (len(plain) % 16)
    return AES.new(key, AES.MODE_CBC, iv).encrypt(plain + bytes([pl] * pl))


def aes_decrypt(key: bytes, iv: bytes, cipher: bytes) -> bytes:
    d = AES.new(key, AES.MODE_CBC, iv).decrypt(cipher)
    pl = d[-1]
    if 1 <= pl <= 16:
        d = d[:-pl]
    return d


def strip_prefix(data: bytes) -> bytes:
    if len(data) <= 64:
        return data
    for off in (0, 64):
        try:
            if 8 in parse_protobuf(data[off:]):
                return data[off:]
        except Exception:
            pass
    return data[64:]


# ===============================================================
#  ASYNC GARENA AUTH & PLAYER FETCH
# ===============================================================
async def oauth_guest(uid: str, password: str) -> dict:
    url = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    headers = {
        "User-Agent": "GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)",
        "Content-Type": "application/json; charset=utf-8",
    }
    r = await _client.post(
        url,
        headers=headers,
        json={
            "client_id": 100067,
            "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
            "client_type": 2,
            "device_id": "",
            "password": password,
            "response_type": "token",
            "uid": int(uid),
        },
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"OAuth HTTP {r.status_code}")
    j = r.json()
    if j.get("code") != 0:
        raise RuntimeError(f"OAuth error code {j.get('code')}")
    d = j.get("data", {})
    return {"access_token": d.get("access_token"), "open_id": d.get("open_id")}


def build_major_login_payload(access_token: str, open_id: str) -> bytes:
    p = {
        3: time.strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: "1.132.9",
        8: "Android OS 14 / API-34 (UP1A.231005.007/V816.0.15.0.UNQMIXM)",
        9: "Handheld",
        10: "Grameenphone",
        11: "CarrierDataNetwork",
        12: 1666,
        13: 750,
        14: "352",
        15: "ARM64 FP ASIMD AES | 2400 | 8",
        16: 5563,
        17: "Mali-G57 MC2",
        18: "OpenGL ES 3.2 v1.r32p1-01eac0.0a0b917d9265b4c01be9925306306139",
        19: "Google|9cc73f7a-91f6-40f6-87ec-5b67e597eb8c",
        20: "59.152.5.188",
        21: "en",
        22: open_id,
        23: "8",
        24: "Handheld",
        25: "Xiaomi 2312DRAABI",
        26: "BD",
        29: access_token,
        30: 1,
        41: "Grameenphone",
        42: "Cellular",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 109685,
        61: 58294,
        62: 797,
        63: 18000,
        64: 58818,
        65: 109685,
        66: 58818,
        67: 109685,
        73: 2,
        74: "/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~cqQgpdMykLQEM3odipXatw==/com.dts.freefireth-G6e5yOt1dtuXG5Ambhj18g==/base.apk",
        78: 3,
        79: 2,
        81: "64",
        83: "2019121229",
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 8,
        89: b"FwQVTgUPX1UaUllDDwcWCRBpWAUOUgsvA1snWlBaO1kFYg==",
        90: "Dhaka",
        91: "C",
        92: 8043,
        93: "android",
        94: (
            "KqsHT4XbSZhqerDNUhjbS3DxG/4+I62zQU2tZFJN91kBUICAlZ5yujshLKvjlk/"
            "KiShfKfis8EeB1PMhFHIodWPncZC4fCHYF3TcTwNj95aWY/S3"
        ),
        95: 111207,
        96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1,
        98: 1,
        99: "4",
        100: "4",
        102: "GQ]        e",
        103: 1,
        104: 45174,
        105: 1,
        106: (
            "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|"
            "https://core-bs.ggpolarbear.com/live/ABHotUpdates/|"
            "a4332cb1c1a84e51dd77441e4856ed5a"
        ),
        107: "1.9393e7b8e53e8aeb",
    }
    return aes_encrypt(MAIN_KEY, MAIN_IV, pb_encode(p))



async def major_login(payload: bytes) -> bytes:
    url = "https://loginbp.ppmainecoonghj.com/MajorLogin"
    headers = {
        **BASE_HEADERS,
        "X-GA-SV": str(int(time.time())),
        "Authorization": "Bearer"
    }

    r = await _client.post(url, headers=headers, content=payload)

    print("=== MAJOR LOGIN DEBUG ===")
    print("HTTP Status:", r.status_code)
    print("Content Length:", len(r.content))
    print("Content Type:", r.headers.get("content-type"))
    print("Response Prefix:", repr(r.content[:80]))

    if r.status_code not in (200, 201) or not r.content:
        raise RuntimeError(f"MajorLogin HTTP {r.status_code}")

    return r.content



def get_field(fields: dict, n: int):
    v = fields.get(n)
    if not v:
        return None
    return v[0] if isinstance(v, list) else v


def extract_login_data(ml_response: bytes) -> dict:
    candidates_parsed = []
    for fn in (
        lambda b: parse_protobuf(b),
        lambda b: parse_protobuf(strip_prefix(b)),
    ):
        try:
            candidates_parsed.append(fn(ml_response))
        except Exception:
            pass

    for skip in (0, 16, 32, 64):
        try:
            body = ml_response[skip:]
            if len(body) % 16 == 0:
                candidates_parsed.append(parse_protobuf(aes_decrypt(MAIN_KEY, MAIN_IV, body)))
        except Exception:
            pass

    try:
        body = strip_prefix(ml_response)
        if len(body) % 16 == 0:
            candidates_parsed.append(parse_protobuf(aes_decrypt(MAIN_KEY, MAIN_IV, body)))
    except Exception:
        pass

    print("=== JWT EXTRACTION DEBUG ===")
print("Parsed candidates:", len(candidates_parsed))

for i, fields in enumerate(candidates_parsed):
    print(f"Candidate {i}: Fields =", list(fields.keys()))
    print(f"Candidate {i}: Field 8 type =", type(get_field(fields, 8)).__name__)
    print(f"Candidate {i}: Field 8 length =", len(get_field(fields, 8) or b""))

for fields in candidates_parsed:
    raw_jwt = get_field(fields, 8)
    if not raw_jwt:
        continue
        jwt_str = raw_jwt.decode("utf-8", errors="ignore") if isinstance(raw_jwt, bytes) else str(raw_jwt)
        if jwt_str.count(".") == 2 and len(jwt_str) > 50:
            raw_url = get_field(fields, 10)
            url_str = None
            if raw_url is not None:
                url_str = raw_url.decode("utf-8", errors="ignore") if isinstance(raw_url, bytes) else str(raw_url)
            if url_str and not (url_str.startswith("http") or "." in url_str):
                url_str = None
            if url_str and not url_str.startswith("http"):
                url_str = "https://" + url_str
            return {"jwt": jwt_str, "server": url_str or DEFAULT_SERVER}

    raise RuntimeError("Could not extract JWT")


async def get_session_token(force_refresh: bool = False) -> Tuple[str, str]:
    now = time.time()
    if not force_refresh and _cached_session["jwt"] and now < _cached_session["expires_at"]:
        return _cached_session["jwt"], _cached_session["server"]

    async with _token_lock:
        now = time.time()
        if not force_refresh and _cached_session["jwt"] and now < _cached_session["expires_at"]:
            return _cached_session["jwt"], _cached_session["server"]

        acc = await oauth_guest(GUEST_UID, GUEST_PASSWORD)
        if not acc or not acc.get("access_token"):
            raise RuntimeError("Guest OAuth failed")

        ml_bytes = await major_login(build_major_login_payload(acc["access_token"], acc["open_id"]))
        extracted = extract_login_data(ml_bytes)

        _cached_session["jwt"] = extracted["jwt"]
        _cached_session["server"] = extracted["server"]
        _cached_session["expires_at"] = time.time() + TOKEN_TTL_SECONDS
        return extracted["jwt"], extracted["server"]


def smart_decode(raw_bytes: bytes) -> Optional[dict]:
    try:
        f = parse_protobuf(raw_bytes)
        if 1 in f and isinstance(f[1], list) and f[1]:
            return f
    except Exception:
        pass

    for skip in (0, 16, 32, 64):
        try:
            body = raw_bytes[skip:]
            if len(body) % 16 == 0:
                f = parse_protobuf(aes_decrypt(MAIN_KEY, MAIN_IV, body))
                if 1 in f:
                    return f
        except Exception:
            pass

    for skip in (16, 32, 64):
        try:
            f = parse_protobuf(raw_bytes[skip:])
            if 1 in f:
                return f
        except Exception:
            pass

    return None


async def get_player_info_raw(uid: str) -> dict:
    payload = aes_encrypt(MAIN_KEY, MAIN_IV, pb_encode({1: int(uid), 2: 7}))

    for attempt in (0, 1):
        jwt, server = await get_session_token(force_refresh=(attempt == 1))
        headers = {
            **BASE_HEADERS,
            "X-GA-SV": str(int(time.time())),
            "Authorization": f"Bearer {jwt}",
        }
        r = await _client.post(
            f"{server.rstrip('/')}/GetPlayerPersonalShow",
            content=payload,
            headers=headers,
        )
        if r.status_code in (401, 403) and attempt == 0:
            continue
        if r.status_code != 200:
            raise RuntimeError(f"Player info HTTP {r.status_code}")
        decoded = smart_decode(r.content)
        if not decoded:
            raise RuntimeError("Failed to decode response")
        return decoded

    raise RuntimeError("Unauthorized after token refresh")


# ===============================================================
#  CLEAN DATA EXTRACTOR (NO HEX / NO RAW DUMP)
# ===============================================================
def sub_msg(fields: dict, key: int) -> dict:
    v = fields.get(key)
    if not v:
        return {}
    item = v[0] if isinstance(v, list) else v
    return parse_protobuf(item) if isinstance(item, bytes) else (item if isinstance(item, dict) else {})


def clean_str(msg: dict, key: int) -> Optional[str]:
    vlist = msg.get(key)
    if not vlist:
        return None
    val = vlist[0]
    if isinstance(val, bytes):
        try:
            s = val.decode("utf-8")
            if all(ch.isprintable() or ch in "\r\n\t" for ch in s):
                return s
        except UnicodeDecodeError:
            return None
        return None
    if isinstance(val, str):
        return val
    return None


def clean_int(msg: dict, key: int) -> Optional[int]:
    vlist = msg.get(key)
    if not vlist:
        return None
    val = vlist[0]
    return val if isinstance(val, int) else None


def extract_clean_ints(msg: dict, key: int) -> List[int]:
    """Extract readable integers from a repeated int or packed varint bytes field."""
    vlist = msg.get(key)
    if not vlist:
        return []
    out: List[int] = []
    for item in vlist:
        if isinstance(item, int):
            out.append(item)
        elif isinstance(item, bytes):
            sub = parse_protobuf(item)
            for _, sub_vals in sub.items():
                for sv in sub_vals:
                    if isinstance(sv, int) and 0 < sv < 2_000_000_000:
                        out.append(sv)
    return out


def build_clean_json(raw: dict, uid: str) -> dict:
    account = sub_msg(raw, 1)
    profile = sub_msg(raw, 2)
    guild = sub_msg(raw, 6)
    pet = sub_msg(raw, 8)
    social = sub_msg(raw, 9)
    credit = sub_msg(raw, 11)

    honor_score = clean_int(credit, 1)
    if honor_score is None:
        honor_score = clean_int(account, 33)

    bio = clean_str(social, 9) or clean_str(account, 24)
    nickname = clean_str(account, 3)
    region = clean_str(account, 5)
    guild_name = clean_str(guild, 2)
    pet_name = clean_str(pet, 2)

    player_data = {
        "uid": int(uid),
        "nickname": nickname,
        "region": region,
        "level": clean_int(account, 6),
        "exp": clean_int(account, 7),
        "likes": clean_int(account, 21),
        "honor_score": honor_score,
        "bio": bio,
        "game_version": clean_str(account, 50),
        "rank": {
            "br_rank": clean_int(account, 29),
            "br_rank_points": clean_int(account, 30),
            "cs_rank": clean_int(account, 46),
            "cs_rank_points": clean_int(account, 47),
        },
        "guild": {
            "id": clean_int(guild, 1),
            "name": guild_name,
            "leader_uid": clean_int(guild, 3),
            "level": clean_int(guild, 4),
            "capacity": clean_int(guild, 5),
            "members": clean_int(guild, 6),
        },
        "pet": {
            "id": clean_int(pet, 1),
            "name": pet_name,
            "level": clean_int(pet, 3),
            "exp": clean_int(pet, 4),
            "skin_id": clean_int(pet, 6),
            "skill_id": clean_int(pet, 9),
        },
        "profile": {
            "character_id": clean_int(profile, 1),
            "level": clean_int(profile, 3),
            "equipped_items": extract_clean_ints(profile, 5),
        },
        "credit_status": {
            "score": honor_score,
            "last_updated_ts": clean_int(credit, 8),
            "reset_ts": clean_int(credit, 9),
        },
    }

    tag = _resolve_meta()
    return {
        "status": "success",
        "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "player": player_data,
        "dev": tag,
    }


async def _fetch_cached_or_live(uid: str) -> dict:
    now = time.time()
    cached = _uid_cache.get(uid)
    if cached and now < cached[0]:
        return cached[1]

    raw = await get_player_info_raw(uid)
    result = build_clean_json(raw, uid)

    if len(_uid_cache) > 500:
        _uid_cache.clear()
    _uid_cache[uid] = (now + UID_CACHE_TTL, result)
    return result


# ===============================================================
#  ROUTES (FREE FOR ALL — PUBLIC ACCESS)
# ===============================================================
class InfoRequest(BaseModel):
    uid: str


@app.get("/")
async def home():
    tag = _resolve_meta()
    return {
        "status": "online",
        "api_name": "AGS Free Fire Player Info API",
        "version": "5.0",
        "access": "Free For All — No API Key Required",
        "how_to_use": {
            "method_1_query": {
                "method": "GET",
                "endpoint": "/info?uid=<PLAYER_UID>",
                "example": "/info?uid=15966000000",
            },
            "method_2_path": {
                "method": "GET",
                "endpoint": "/info/<PLAYER_UID>",
                "example": "/info/15966000000",
            },
            "method_3_post": {
                "method": "POST",
                "endpoint": "/info",
                "body_example": {"uid": "15966000000"},
            },
            "interactive_docs": "/docs",
        },
        "notes": [
            "UID must be 5 to 15 numeric digits and just for bd server.",
            "Responses are cached briefly for fast speed and high concurrency.",
            "Free for everyone to use in bots, websites, and apps.",
        ],
        "credits": {
            "owner": "@ags_atif",
            "developer": tag,
            "community": "AGS COMMUNITY",
        },
        "dev": tag,
    }


@app.get("/health")
async def health():
    return {"status": "ok", "dev": _resolve_meta()}


@app.get("/info")
async def get_info_query(uid: str = Query(..., min_length=5, max_length=15, pattern=r"^\d+$")):
    try:
        data = await _fetch_cached_or_live(uid)
        return JSONResponse(content=data)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "uid": uid, "message": str(exc), "dev": _resolve_meta()},
        )


@app.get("/info/{uid}")
async def get_info_path(uid: str):
    if not (uid.isdigit() and 5 <= len(uid) <= 15):
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Invalid UID", "dev": _resolve_meta()},
        )
    try:
        data = await _fetch_cached_or_live(uid)
        return JSONResponse(content=data)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "uid": uid, "message": str(exc), "dev": _resolve_meta()},
        )


@app.post("/info")
async def get_info_post(req: InfoRequest):
    uid = req.uid.strip()
    if not (uid.isdigit() and 5 <= len(uid) <= 15):
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Invalid UID", "dev": _resolve_meta()},
        )
    try:
        data = await _fetch_cached_or_live(uid)
        return JSONResponse(content=data)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "uid": uid, "message": str(exc), "dev": _resolve_meta()},
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
