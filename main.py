"""EcoCache AI backend: L1 exact cache -> L2 semantic cache -> Gemini."""
import hashlib, json, os, re, sqlite3, time, uuid
from datetime import datetime, timedelta
from pathlib import Path

import httpx, numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TTL = int(os.getenv("CACHE_TTL_SECONDS", "86400"))
DB = os.getenv("DB_PATH", str(ROOT / "ecocache.db"))
# Modeled estimates, same constants as the frontend
WH = {"REDIS_EXACT": 0.001, "PGVECTOR_SEMANTIC": 0.004, "NONE": 0.33}
WATER_ML = 1.15

embedder = SentenceTransformer("all-MiniLM-L6-v2")
rds = None
if os.getenv("REDIS_URL"):
    import redis
    rds = redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

def db():
    c = sqlite3.connect(DB, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    return c

with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, prompt TEXT, answer TEXT, vec BLOB, created REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS requests(id TEXT, ts REAL, prompt TEXT, tier TEXT, sim REAL, latency INT, answer TEXT)")

app = FastAPI(title="EcoCache AI")

class Query(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    similarity_threshold: float = Field(0.90, ge=0.75, le=0.99)

def ask_gemini(prompt):
    if not API_KEY:
        raise HTTPException(500, "GEMINI_API_KEY is missing from .env")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    try:
        r = httpx.post(url, headers={"x-goog-api-key": API_KEY}, timeout=60,
                       json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]})
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Could not reach Gemini: {type(e).__name__}")
    if r.status_code != 200:
        try:
            msg = r.json()["error"]["message"]
        except Exception:
            msg = r.text[:200]
        raise HTTPException(502, f"Gemini error {r.status_code}: {msg}")
    try:
        parts = r.json()["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    except (KeyError, IndexError, ValueError):
        text = ""
    if not text:
        raise HTTPException(502, "Gemini returned no text (possibly blocked by safety filters)")
    return text

def numbers(s):
    return " ".join(s.lower().split()) if re.search(r"\d", s) else ""

@app.post("/api/v1/query")
def query(q: Query):
    start = time.perf_counter()
    prompt = q.prompt.strip()
    if not prompt:
        raise HTTPException(422, "Prompt is empty")
    norm = " ".join(prompt.lower().split())
    key = "eco:" + hashlib.sha256(f"{MODEL}|{norm}".encode()).hexdigest()
    cutoff = time.time() - TTL
    tier, sim, answer, best = "NONE", None, None, 0.0

    # L1: exact match (Redis if configured, otherwise SQLite)
    if rds:
        try:
            answer = rds.get(key)
        except Exception:
            pass
    if answer is None:
        with db() as c:
            row = c.execute("SELECT answer FROM cache WHERE key=? AND created>?", (key, cutoff)).fetchone()
        answer = row["answer"] if row else None
    if answer is not None:
        tier, sim = "REDIS_EXACT", 1.0
    else:
        # L2: cosine similarity over normalized embeddings
        vec = embedder.encode(norm, normalize_embeddings=True).astype(np.float32)
        with db() as c:
            rows = c.execute("SELECT prompt, answer, vec FROM cache WHERE created>?", (cutoff,)).fetchall()
        # Prompts whose numbers differ ("5 kg" vs "50 kg") must never share an answer
        rows = [r for r in rows if numbers(r["prompt"]) == numbers(prompt)]
        if rows:
            scores = np.stack([np.frombuffer(r["vec"], np.float32) for r in rows]) @ vec
            i = int(scores.argmax())
            best = float(scores[i])
            if best >= q.similarity_threshold:
                tier, sim, answer = "PGVECTOR_SEMANTIC", best, rows[i]["answer"]
        if answer is None:
            answer, sim = ask_gemini(prompt), best
            with db() as c:
                c.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?)",
                          (key, prompt, answer, vec.tobytes(), time.time()))
            if rds:
                try:
                    rds.setex(key, TTL, answer)
                except Exception:
                    pass

    ms = max(1, round((time.perf_counter() - start) * 1000))
    with db() as c:
        c.execute("INSERT INTO requests VALUES(?,?,?,?,?,?,?)",
                  ("req_" + uuid.uuid4().hex[:8], time.time(), prompt, tier, sim, ms, answer))
    hit = tier != "NONE"
    return {"response": answer, "cache_hit": hit, "cache_status": "HIT" if hit else "MISS",
            "cache_tier": tier, "similarity_score": round(sim, 4), "response_time_ms": ms,
            "model": None if hit else MODEL, "l1_backend": "redis" if rds else "sqlite"}

@app.get("/api/v1/dashboard")
def dashboard():
    """Real metrics, shaped like the frontend's fixture object."""
    with db() as c:
        R = [dict(r) for r in c.execute("SELECT * FROM requests ORDER BY ts DESC")]
        entries = c.execute("SELECT COUNT(*) FROM cache WHERE created>?", (time.time() - TTL,)).fetchone()[0]
    hit = lambda r: r["tier"] != "NONE"
    avg = lambda xs, n=1: round(sum(xs) / len(xs), n) if xs else 0
    hits = sum(map(hit, R))
    eco, std = sum(WH[r["tier"]] for r in R), len(R) * WH["NONE"]
    l1 = [r for r in R if r["tier"] == "REDIS_EXACT"]
    l2 = [r for r in R if r["tier"] == "PGVECTOR_SEMANTIC"]

    now = datetime.now()
    series = []
    for i in range(7, -1, -1):
        hi = now - timedelta(hours=3 * i)
        lo = hi - timedelta(hours=3)
        b = [r for r in R if lo.timestamp() < r["ts"] <= hi.timestamp()]
        series.append({"label": lo.strftime("%H:00"), "hits": sum(map(hit, b)),
                       "misses": len(b) - sum(map(hit, b)),
                       "ecoWh": round(sum(WH[r["tier"]] for r in b), 3), "stdWh": round(len(b) * WH["NONE"], 3)})
    history = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        b = [r for r in R if datetime.fromtimestamp(r["ts"]).date() == day]
        n = sum(map(hit, b))
        history.append({"day": day.strftime("%a"), "ecoWh": round(sum(WH[r["tier"]] for r in b), 3),
                        "stdWh": round(len(b) * WH["NONE"], 3), "waterMl": round(n * WATER_ML, 2), "avoidedCalls": n})

    def bucket(label, tier, lo, hi):
        return {"range": label, "tier": tier, "count": sum(hit(r) and lo <= r["sim"] < hi for r in R)}

    return {
        "overview": {"totalRequests": len(R), "cacheHits": hits, "cacheMisses": len(R) - hits,
                     "cacheHitRate": round(100 * hits / len(R), 1) if R else 0,
                     "estimatedInferenceAvoided": hits, "estimatedEcoCacheKwhUsed": eco / 1000,
                     "estimatedStandardAiKwh": std / 1000, "estimatedEnergyKwhSaved": (std - eco) / 1000,
                     "estimatedWaterLitersSaved": hits * WATER_ML / 1000},
        "analytics": {"totalCacheEntries": entries, "redisEntries": entries, "redisHitCount": len(l1),
                      "redisAvgLatencyMs": avg([r["latency"] for r in l1]), "semanticEntries": entries,
                      "semanticHitCount": len(l2), "semanticAvgLatencyMs": avg([r["latency"] for r in l2]),
                      "avgSimilarityScore": avg([r["sim"] for r in l1 + l2], 3),
                      "avgResponseTimeMs": avg([r["latency"] for r in R]),
                      "similarityDistribution": [
                          bucket("0.98 - 1.00", "Exact / Near-Exact", 0.98, 2),
                          bucket("0.94 - 0.97", "High Semantic Match", 0.94, 0.98),
                          bucket("0.75 - 0.93", "Threshold Semantic Match", 0, 0.94),
                          {"range": "Below threshold (Miss)", "tier": "Forwarded to Gemini", "count": len(R) - hits}]},
        "activitySeries": series,
        "environmentalHistory": history,
        "requests": [{
            "id": r["id"], "prompt": r["prompt"], "status": "HIT" if hit(r) else "MISS", "tier": r["tier"],
            "similarity": r["sim"], "provider": "EcoCache" if hit(r) else "Gemini", "latencyMs": r["latency"],
            "timestamp": datetime.fromtimestamp(r["ts"]).strftime("%Y-%m-%d %H:%M:%S"),
            "ecoPowerWh": WH[r["tier"]], "stdPowerWh": WH["NONE"], "estWaterMl": WATER_ML if hit(r) else 0,
            "responsePreview": r["answer"][:600],
            "metadata": {"cache_tier": r["tier"], "similarity_score": r["sim"]}} for r in R[:200]],
    }

@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")
