<div align="center">

<!-- Header Banner -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,50:0284c7,100:10b981&height=210&section=header&text=AGS%20Player%20Info%20API&fontSize=46&fontColor=ffffff&fontAlignY=38&desc=High-Concurrency%20Free%20Fire%20BD%20Server%20REST%20API%20%7C%20Free%20For%20All&descSize=16&descAlignY=60&animation=fadeIn" width="100%" alt="AGS Player Info API Banner" />

<br />

<!-- Clean URL-Encoded Badges -->
[![Version](https://img.shields.io/badge/Version-5.0-00e5ff?style=for-the-badge)](https://github.com)
[![Access](https://img.shields.io/badge/Access-Free%20For%20All-00ff9d?style=for-the-badge)](https://github.com)
[![Server](https://img.shields.io/badge/Server-BD%20Region-ffbe0b?style=for-the-badge)](https://github.com)
[![Framework](https://img.shields.io/badge/Framework-FastAPI-10b981?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

<br /><br />

**A blazing-fast, asynchronous REST API built to fetch clean Free Fire Bangladesh (BD) Server player statistics in real time — 100% Free For All with zero API key required.**

</div>

---

## 🌟 Overview

**AGS Free Fire Player Info API (`v5.0`)** is a high-concurrency, asynchronous REST API powered by **FastAPI** and **HTTPX** connection pooling. It fetches real-time Free Fire **Bangladesh (BD) Server** player statistics directly in clean, structured JSON format—ready to integrate into **Telegram bots, Discord bots, websites, and mobile apps** completely free of cost.

---

## ⚡ Key Highlights

- 🚀 **High-Concurrency Async Engine:** Powered by `httpx.AsyncClient` connection pooling (`max_connections=200`) to handle heavy concurrent traffic without blocking.
- ⚡ **Smart Multi-Layer Caching:** Caches active Garena JWT sessions (`30m` TTL) and per-UID responses (`15s` TTL) for sub-millisecond repeat lookups.
- 🧹 **Clean & Structured JSON:** Extracts nickname, level, EXP, likes, honor score, bio, BR/CS rank points, guild details, pet stats, and equipped profile items.
- 🌐 **Free For All (CORS Enabled):** Public access with wildcard CORS headers (`*`) so anyone can call the API from frontend web apps or backend bots.
- 🐳 **Cloud & Docker Ready:** Includes production-ready `Dockerfile` and `render.yaml` for instant deployment on Render.

---

## 🛠️ API Endpoints

| Method | Endpoint | Description | Example |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | API status, usage guide & credits | `GET /` |
| `GET` | `/info?uid=<PLAYER_UID>` | Fetch player info via query parameter | `GET /info?uid=15966000000` |
| `GET` | `/info/<PLAYER_UID>` | Fetch player info via URL path parameter | `GET /info/15966000000` |
| `POST` | `/info` | Fetch player info via JSON request body | `POST /info` |
| `GET` | `/health` | Lightweight server health check | `GET /health` |
| `GET` | `/docs` | Interactive Swagger API documentation | `GET /docs` |

> **📌 Important Notes:**
> - UID must be **5 to 15 numeric digits** and belongs to the **BD Server**.
> - Responses are briefly cached to ensure ultra-fast performance and high concurrency.

---

## 📦 JSON Response Examples

### 1️⃣ Root Endpoint (`GET /`)

```json
{
  "status": "online",
  "api_name": "AGS Free Fire Player Info API",
  "version": "5.0",
  "access": "Free For All — No API Key Required",
  "how_to_use": {
    "method_1_query": {
      "method": "GET",
      "endpoint": "/info?uid=<PLAYER_UID>",
      "example": "/info?uid=15966000000"
    },
    "method_2_path": {
      "method": "GET",
      "endpoint": "/info/<PLAYER_UID>",
      "example": "/info/15966000000"
    },
    "method_3_post": {
      "method": "POST",
      "endpoint": "/info",
      "body_example": {
        "uid": "15966000000"
      }
    },
    "interactive_docs": "/docs"
  },
  "notes": [
    "UID must be 5 to 15 numeric digits and just for bd server.",
    "Responses are cached briefly for fast speed and high concurrency.",
    "Free for everyone to use in bots, websites, and apps."
  ],
  "credits": {
    "owner": "@ags_atif",
    "developer": "@ags_atif",
    "community": "AGS COMMUNITY"
  },
  "dev": "@ags_atif"
}
```

### 2️⃣ Player Info Endpoint (`GET /info?uid=15966000000`)

```json
{
  "status": "success",
  "fetched_at": "2026-12-07 21:40:33 UTC",
  "player": {
    "uid": 15966000000,
    "nickname": "—͞MrㅤFʟᴀꜱʜㅤ❶",
    "region": "BD",
    "level": 5,
    "exp": 1073,
    "likes": 13883,
    "honor_score": 100,
    "bio": "[b][c]Tg: AGS COMMUNITY - Insta: restricted__atif",
    "game_version": "OB55",
    "rank": {
      "br_rank": null,
      "br_rank_points": 301,
      "cs_rank": null,
      "cs_rank_points": null
    },
    "guild": {
      "id": 3098971834,
      "name": "LᴇᴠɪxㅤSqᴜᴀᴅ",
      "leader_uid": 14518188720,
      "level": 1,
      "capacity": 25,
      "members": 2
    },
    "pet": {
      "id": 1300000113,
      "name": null,
      "level": 1,
      "exp": null,
      "skin_id": 1310000131,
      "skill_id": 1315000012
    },
    "profile": {
      "character_id": 102000007,
      "level": 50,
      "equipped_items": [706, 1, 5506, 2, 4806, 3, 4106]
    },
    "credit_status": {
      "score": 100,
      "last_updated_ts": 1796597339,
      "reset_ts": 1796856539
    }
  },
  "dev": "@ags_atif"
}
```

---

## 💻 Quick Code Integration

#### 🐍 Python (`requests`)
```python
import requests

url = "https://your-api-domain.onrender.com/info"
res = requests.get(url, params={"uid": "15966000000"}).json()
print(res["player"]["nickname"], res["player"]["likes"])
```

#### 🌐 JavaScript (`fetch`)
```javascript
fetch("https://your-api-domain.onrender.com/info/15966000000")
  .then((res) => res.json())
  .then((data) => console.log(data.player));
```

#### 🖥️ cURL
```bash
curl -X GET "https://your-api-domain.onrender.com/info?uid=15966000000"
```

---

## 📁 Project Structure

```text
├── main.py             # FastAPI async server & Garena protocol handler
├── requirements.txt    # Python dependencies
├── Dockerfile          # Production Docker image setup
├── render.yaml         # Render cloud deployment configuration
└── README.md           # Documentation
```

---

## 🚀 Local Setup & Cloud Deployment

### 🖥️ Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### ☁️ Deploy on Render

1. Push all project files to your **GitHub** repository.
2. Open [**Render Dashboard**](https://dashboard.render.com/) → **New +** → **Web Service** (or **Blueprint**).
3. Connect your repository and use:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`

---

## ⚙️ Environment Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `GUEST_UID` | Garena guest account UID | Configured in `main.py` |
| `GUEST_PASSWORD` | Garena guest account password | Configured in `main.py` |
| `RELEASE_VERSION` | Free Fire OB client version | `OB55` |
| `TOKEN_TTL_SECONDS` | JWT session cache duration (seconds) | `1800` |
| `UID_CACHE_TTL` | Per-UID response cache duration (seconds) | `15` |

---

<div align="center">

### 👑 Credits & Attribution

[![Developer](https://img.shields.io/badge/Developer-%40ags__atif-00e5ff?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/ags_atif)
[![Community](https://img.shields.io/badge/Community-AGS%20COMMUNITY-10b981?style=for-the-badge)](https://github.com)

<br />

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:10b981,50:0284c7,100:0f172a&height=110&section=footer" width="100%" alt="Footer Wave" />

</div>
