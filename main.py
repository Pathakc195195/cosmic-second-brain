import json
import math
import os
import re
import sqlite3
import time
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "brain_universe.db"
STATIC_INDEX = BASE_DIR / "static" / "index.html"
START_TIME = time.time()

LIFECYCLE_STAGES = ["capture", "distill", "connect", "develop", "deployed", "archived"]
TIERS = ["universe", "galaxy", "system", "world", "moon"]
PARA_CATEGORIES = ["project", "area", "resource", "archive"]
SCHEMA_TYPES = ["concept", "architecture", "code_module", "experiment", "dataset", "runbook"]
HEALTH_STATES = ["operational", "building", "degraded", "dormant"]

USERS = [
    {"id": "root_owner", "name": "Root Sovereign", "group": "core", "role": "superuser"},
    {"id": "architect", "name": "System Architect", "group": "engineering", "role": "builder"},
    {"id": "ai_curator", "name": "AI Curator Agent", "group": "core", "role": "agent"},
    {"id": "team_dev", "name": "Team Developer", "group": "engineering", "role": "member"},
]
USER_MAP = {u["id"]: u for u in USERS}

app = FastAPI(title="Cosmic Second Brain OS", version="1.0.0")


# ---------------------------------------------------------------------------
# Database Layer (SQLite WAL)
# ---------------------------------------------------------------------------
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_audit(conn: sqlite3.Connection, actor_id: str, action: str, target_id: str, details: Dict[str, Any]):
    conn.execute(
        """
        INSERT INTO audit_logs (id, actor_id, action, target_id, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (str(uuid.uuid4()), actor_id, action, target_id, json.dumps(details), now_iso()),
    )


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                tier TEXT NOT NULL DEFAULT 'world',
                parent_id TEXT,
                para_category TEXT NOT NULL DEFAULT 'resource',
                schema_type TEXT NOT NULL DEFAULT 'concept',
                lifecycle TEXT NOT NULL DEFAULT 'capture',
                health_status TEXT NOT NULL DEFAULT 'operational',
                owner_id TEXT NOT NULL DEFAULT 'root_owner',
                group_name TEXT NOT NULL DEFAULT 'core',
                chmod TEXT NOT NULL DEFAULT '755',
                tags TEXT NOT NULL DEFAULT '[]',
                x REAL NOT NULL DEFAULT 0.0,
                y REAL NOT NULL DEFAULT 0.0,
                z REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (parent_id) REFERENCES nodes(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS edges (
                id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                relation TEXT NOT NULL DEFAULT 'supports',
                weight REAL NOT NULL DEFAULT 1.0,
                created_by TEXT NOT NULL DEFAULT 'root_owner',
                created_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES nodes(id) ON DELETE CASCADE,
                FOREIGN KEY (target_id) REFERENCES nodes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            """
        )

        count = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        if count == 0:
            seed_universe(conn)


def seed_universe(conn: sqlite3.Connection):
    ts = now_iso()
    seed_nodes = [
        # Universe Core
        ("univ-core", "Sovereign Second Brain Universe", "Root cosmic workspace governing all knowledge galaxies, SDLC systems, and AI agents.", "universe", None, "area", "architecture", "deployed", "operational", "root_owner", "core", "755", ["root", "cosmos"], 0.0, 0.0, 0.0),
        # Galaxies
        ("gal-eng", "Systems & Full-Stack Galaxy", "Backend architectures, distributed databases, API gateways, and DevOps pipelines.", "galaxy", "univ-core", "area", "architecture", "deployed", "operational", "architect", "engineering", "755", ["backend", "infra"], -28.0, 6.0, -10.0),
        ("gal-ai", "AI & Cognitive Graph Galaxy", "GraphRAG pipelines, semantic embeddings, autonomous curator agents, and memory models.", "galaxy", "univ-core", "area", "concept", "develop", "operational", "ai_curator", "core", "755", ["ai", "graphrag"], 28.0, 8.0, -8.0),
        ("gal-sec", "Sovereignty & Chown Governance", "Zero-trust RBAC, Unix-inspired chown/chmod boundaries, encryption, and audit trails.", "galaxy", "univ-core", "area", "runbook", "deployed", "operational", "root_owner", "core", "750", ["security", "chown"], 0.0, -12.0, 26.0),
        # Solar Systems
        ("sys-api", "FastAPI + Graph Sync Core", "Real-time API gateway, WAL SQLite / Postgres persistence, and event queues.", "system", "gal-eng", "project", "code_module", "deployed", "operational", "architect", "engineering", "755", ["fastapi", "sqlite"], -38.0, 12.0, -18.0),
        ("sys-ui", "3D WebGL Spatial Interface", "Three.js interactive cosmos, semantic zoom, and live lifecycle board.", "system", "gal-eng", "project", "code_module", "develop", "building", "team_dev", "engineering", "755", ["threejs", "webgl"], -20.0, -2.0, -22.0),
        ("sys-rag", "Semantic Auto-Linker Engine", "TF-IDF & vector similarity engine connecting atomic notes into knowledge clusters.", "system", "gal-ai", "project", "experiment", "develop", "operational", "ai_curator", "core", "755", ["vectors", "nlp"], 36.0, 14.0, -16.0),
        # Worlds
        ("wld-chown", "Chown Ownership Specification", "Every node tracks owner_id, group_name, and chmod (700 private, 750 team, 755 public).", "world", "gal-sec", "resource", "architecture", "deployed", "operational", "root_owner", "core", "755", ["rbac", "acl"], -8.0, -18.0, 34.0),
        ("wld-cycle", "Complete Knowledge & SDLC Loop", "Capture -> Distill -> Connect -> Develop -> Deployed -> Archived lifecycle state machine.", "world", "sys-api", "resource", "concept", "deployed", "operational", "architect", "engineering", "755", ["lifecycle", "sdlc"], -44.0, 18.0, -8.0),
        ("wld-para", "Hybrid PARA + Zettelkasten Taxonomy", "Combines Projects/Areas/Resources/Archives with atomic typed links.", "world", "gal-ai", "resource", "concept", "distill", "operational", "ai_curator", "core", "755", ["taxonomy", "pkm"], 22.0, 2.0, 4.0),
        ("wld-vault", "Private Root Vault (700)", "Restricted root-only secrets, recovery keys, and private strategic notes.", "world", "gal-sec", "archive", "runbook", "deployed", "operational", "root_owner", "core", "700", ["private", "vault"], 10.0, -16.0, 36.0),
        ("wld-telemetry", "Mission Control Telemetry", "Monitors live uptime, node entropy, audit logs, and one-click JSON export.", "world", "sys-api", "project", "runbook", "deployed", "operational", "architect", "engineering", "750", ["observability", "ops"], -32.0, 20.0, -24.0),
        # Moon
        ("moon-backup", "JSON Sovereign Export Spec", "Portability guarantee: export full universe without vendor lock-in.", "moon", "wld-telemetry", "resource", "dataset", "deployed", "operational", "root_owner", "core", "755", ["backup", "json"], -35.0, 24.0, -28.0),
    ]

    for n in seed_nodes:
        conn.execute(
            """
            INSERT INTO nodes (
                id, title, content, tier, parent_id, para_category, schema_type,
                lifecycle, health_status, owner_id, group_name, chmod, tags,
                x, y, z, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (n[0], n[1], n[2], n[3], n[4], n[5], n[6], n[7], n[8], n[9], n[10], n[11], json.dumps(n[12]), n[13], n[14], n[15], ts, ts),
        )

    seed_edges = [
        ("gal-eng", "univ-core", "orbits", 1.0),
        ("gal-ai", "univ-core", "orbits", 1.0),
        ("gal-sec", "univ-core", "orbits", 1.0),
        ("sys-api", "gal-eng", "orbits", 1.0),
        ("sys-ui", "gal-eng", "orbits", 1.0),
        ("sys-rag", "gal-ai", "orbits", 1.0),
        ("wld-chown", "gal-sec", "orbits", 1.0),
        ("wld-vault", "gal-sec", "orbits", 1.0),
        ("wld-cycle", "sys-api", "orbits", 1.0),
        ("wld-telemetry", "sys-api", "orbits", 1.0),
        ("wld-para", "gal-ai", "orbits", 1.0),
        ("moon-backup", "wld-telemetry", "orbits", 1.0),
        ("sys-ui", "sys-api", "depends_on", 0.9),
        ("sys-rag", "wld-para", "supports", 0.85),
        ("wld-chown", "sys-api", "supports", 0.95),
        ("wld-cycle", "sys-ui", "derived_from", 0.8),
        ("wld-telemetry", "wld-chown", "depends_on", 0.75),
    ]
    for src, tgt, rel, wt in seed_edges:
        conn.execute(
            "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), src, tgt, rel, wt, "root_owner", ts),
        )

    log_audit(conn, "root_owner", "UNIVERSE_BOOTSTRAPPED", "univ-core", {"nodes": len(seed_nodes), "edges": len(seed_edges)})


# ---------------------------------------------------------------------------
# Chown / Chmod Permission Helpers
# ---------------------------------------------------------------------------
def get_active_user(x_user_id: Optional[str]) -> Dict[str, Any]:
    if x_user_id and x_user_id in USER_MAP:
        return USER_MAP[x_user_id]
    return USER_MAP["root_owner"]


def can_read(node: sqlite3.Row, user: Dict[str, Any]) -> bool:
    if user["id"] == "root_owner" or node["owner_id"] == user["id"]:
        return True
    chmod = node["chmod"]
    if chmod == "700":
        return False
    if chmod == "750":
        return node["group_name"] == user["group"]
    return True  # 755 public/shared


def can_write(node: sqlite3.Row, user: Dict[str, Any]) -> bool:
    if user["id"] == "root_owner" or node["owner_id"] == user["id"]:
        return True
    if node["chmod"] == "777":
        return True
    return False


def row_to_node(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["tags"] = json.loads(d["tags"]) if d["tags"] else []
    return d


# ---------------------------------------------------------------------------
# Built-in Semantic AI Engine (TF-IDF + Cosine Similarity + Optional OpenAI)
# ---------------------------------------------------------------------------
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "are",
    "was", "were", "have", "has", "will", "can", "all", "not", "but", "use",
    "using", "about", "how", "what", "when", "where", "which", "who", "why",
}


def tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    return [t for t in tokens if len(t) > 2 and t not in STOPWORDS]


def compute_tfidf_vectors(docs: Dict[str, str]) -> Dict[str, Dict[str, float]]:
    tokenized = {doc_id: tokenize(txt) for doc_id, txt in docs.items()}
    n_docs = max(len(tokenized), 1)
    df: Dict[str, int] = {}
    for words in tokenized.values():
        for w in set(words):
            df[w] = df.get(w, 0) + 1

    vectors: Dict[str, Dict[str, float]] = {}
    for doc_id, words in tokenized.items():
        if not words:
            vectors[doc_id] = {}
            continue
        tf: Dict[str, int] = {}
        for w in words:
            tf[w] = tf.get(w, 0) + 1
        vec: Dict[str, float] = {}
        norm = 0.0
        for w, count in tf.items():
            idf = math.log((1 + n_docs) / (1 + df.get(w, 0))) + 1.0
            val = (count / len(words)) * idf
            vec[w] = val
            norm += val * val
        norm = math.sqrt(norm) or 1.0
        vectors[doc_id] = {w: v / norm for w, v in vec.items()}
    return vectors


def cosine_sim(v1: Dict[str, float], v2: Dict[str, float]) -> float:
    if not v1 or not v2:
        return 0.0
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    return sum(val * v2.get(k, 0.0) for k, val in v1.items())


def optional_openai_answer(prompt: str, context: str) -> Optional[str]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "You are the Cosmic Second Brain AI Copilot. Answer concisely using the provided Knowledge Graph context."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{prompt}"},
        ],
        "temperature": 0.3,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class NodeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    content: str = ""
    tier: str = "world"
    parent_id: Optional[str] = None
    para_category: str = "resource"
    schema_type: str = "concept"
    lifecycle: str = "capture"
    health_status: str = "operational"
    chmod: str = "755"
    tags: List[str] = []


class NodeUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tier: Optional[str] = None
    parent_id: Optional[str] = None
    para_category: Optional[str] = None
    schema_type: Optional[str] = None
    lifecycle: Optional[str] = None
    health_status: Optional[str] = None
    tags: Optional[List[str]] = None


class ChownRequest(BaseModel):
    owner_id: str
    group_name: str
    chmod: str = "755"


class LifecycleRequest(BaseModel):
    lifecycle: str


class EdgeCreate(BaseModel):
    source_id: str
    target_id: str
    relation: str = "supports"
    weight: float = 0.8


class AutoClassifyRequest(BaseModel):
    raw_text: str = Field(..., min_length=3)
    title: Optional[str] = None


class CopilotRequest(BaseModel):
    query: str = Field(..., min_length=1)


# ---------------------------------------------------------------------------
# Spatial Placement Helper
# ---------------------------------------------------------------------------
def compute_orbital_position(conn: sqlite3.Connection, parent_id: Optional[str], tier: str) -> tuple[float, float, float]:
    if not parent_id:
        idx = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        angle = idx * 1.1
        radius = 18.0 if tier == "galaxy" else 10.0
        return round(math.cos(angle) * radius, 2), round((idx % 5 - 2) * 3.0, 2), round(math.sin(angle) * radius, 2)

    parent = conn.execute("SELECT x, y, z FROM nodes WHERE id = ?", (parent_id,)).fetchone()
    if not parent:
        return 0.0, 0.0, 0.0
    siblings = conn.execute("SELECT COUNT(*) FROM nodes WHERE parent_id = ?", (parent_id,)).fetchone()[0]
    angle = (siblings + 1) * 1.35
    spread = {"galaxy": 26.0, "system": 13.0, "world": 8.0, "moon": 4.5}.get(tier, 9.0)
    return (
        round(parent["x"] + math.cos(angle) * spread, 2),
        round(parent["y"] + math.sin(angle * 0.7) * (spread * 0.45), 2),
        round(parent["z"] + math.sin(angle) * spread, 2),
    )


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def serve_frontend():
    if not STATIC_INDEX.exists():
        raise HTTPException(status_code=404, detail="static/index.html missing")
    return FileResponse(STATIC_INDEX)


@app.get("/api/users")
def list_users():
    return {"users": USERS}


@app.get("/api/universe")
def get_universe(x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        all_nodes = conn.execute("SELECT * FROM nodes ORDER BY created_at ASC").fetchall()
        visible_nodes = [row_to_node(r) for r in all_nodes if can_read(r, user)]
        visible_ids = {n["id"] for n in visible_nodes}
        all_edges = conn.execute("SELECT * FROM edges").fetchall()
        visible_edges = [dict(e) for e in all_edges if e["source_id"] in visible_ids and e["target_id"] in visible_ids]
    return {
        "active_user": user,
        "nodes": visible_nodes,
        "edges": visible_edges,
        "hidden_count": len(all_nodes) - len(visible_nodes),
    }


@app.post("/api/nodes")
def create_node(payload: NodeCreate, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    tier = payload.tier if payload.tier in TIERS else "world"
    para = payload.para_category if payload.para_category in PARA_CATEGORIES else "resource"
    schema = payload.schema_type if payload.schema_type in SCHEMA_TYPES else "concept"
    lifecycle = payload.lifecycle if payload.lifecycle in LIFECYCLE_STAGES else "capture"
    health = payload.health_status if payload.health_status in HEALTH_STATES else "operational"
    chmod = payload.chmod if payload.chmod in {"700", "750", "755", "777"} else "755"

    node_id = f"{tier[:3]}-{uuid.uuid4().hex[:8]}"
    ts = now_iso()

    with get_db() as conn:
        if payload.parent_id:
            parent = conn.execute("SELECT id FROM nodes WHERE id = ?", (payload.parent_id,)).fetchone()
            if not parent:
                raise HTTPException(status_code=404, detail="Parent node not found")
        x, y, z = compute_orbital_position(conn, payload.parent_id, tier)
        conn.execute(
            """
            INSERT INTO nodes (
                id, title, content, tier, parent_id, para_category, schema_type,
                lifecycle, health_status, owner_id, group_name, chmod, tags,
                x, y, z, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                node_id, payload.title, payload.content, tier, payload.parent_id,
                para, schema, lifecycle, health, user["id"], user["group"],
                chmod, json.dumps(payload.tags), x, y, z, ts, ts,
            ),
        )
        if payload.parent_id:
            conn.execute(
                "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), node_id, payload.parent_id, "orbits", 1.0, user["id"], ts),
            )
        log_audit(conn, user["id"], "NODE_CREATED", node_id, {"title": payload.title, "tier": tier, "chmod": chmod})
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return row_to_node(row)


@app.patch("/api/nodes/{node_id}")
def update_node(node_id: str, payload: NodeUpdate, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Node not found")
        if not can_write(row, user):
            raise HTTPException(status_code=403, detail=f"Permission denied: owned by {row['owner_id']} (chmod {row['chmod']})")

        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return row_to_node(row)

        fields, values = [], []
        for k, v in updates.items():
            if k == "tags":
                v = json.dumps(v)
            fields.append(f"{k} = ?")
            values.append(v)
        fields.append("updated_at = ?")
        values.append(now_iso())
        values.append(node_id)

        conn.execute(f"UPDATE nodes SET {', '.join(fields)} WHERE id = ?", values)
        log_audit(conn, user["id"], "NODE_UPDATED", node_id, {"fields": list(updates.keys())})
        updated = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return row_to_node(updated)


@app.delete("/api/nodes/{node_id}")
def delete_node(node_id: str, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    if node_id == "univ-core":
        raise HTTPException(status_code=400, detail="Cannot delete root universe core")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Node not found")
        if not can_write(row, user):
            raise HTTPException(status_code=403, detail=f"Permission denied: owned by {row['owner_id']}")
        conn.execute("DELETE FROM edges WHERE source_id = ? OR target_id = ?", (node_id, node_id))
        conn.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
        log_audit(conn, user["id"], "NODE_DELETED", node_id, {"title": row["title"]})
    return {"deleted": node_id}


@app.post("/api/nodes/{node_id}/chown")
def chown_node(node_id: str, payload: ChownRequest, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    if payload.owner_id not in USER_MAP:
        raise HTTPException(status_code=400, detail="Invalid target owner_id")
    if payload.chmod not in {"700", "750", "755", "777"}:
        raise HTTPException(status_code=400, detail="chmod must be 700, 750, 755, or 777")

    with get_db() as conn:
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Node not found")
        if user["id"] != "root_owner" and row["owner_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Only current owner or root_owner can execute chown")

        old_perm = f"{row['owner_id']}:{row['group_name']} ({row['chmod']})"
        conn.execute(
            "UPDATE nodes SET owner_id = ?, group_name = ?, chmod = ?, updated_at = ? WHERE id = ?",
            (payload.owner_id, payload.group_name, payload.chmod, now_iso(), node_id),
        )
        new_perm = f"{payload.owner_id}:{payload.group_name} ({payload.chmod})"
        log_audit(conn, user["id"], "CHOWN_EXECUTED", node_id, {"from": old_perm, "to": new_perm})
        updated = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return row_to_node(updated)


@app.post("/api/nodes/{node_id}/lifecycle")
def update_lifecycle(node_id: str, payload: LifecycleRequest, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    if payload.lifecycle not in LIFECYCLE_STAGES:
        raise HTTPException(status_code=400, detail=f"Lifecycle must be one of {LIFECYCLE_STAGES}")
    with get_db() as conn:
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Node not found")
        if not can_write(row, user):
            raise HTTPException(status_code=403, detail="Write permission denied")
        old_stage = row["lifecycle"]
        conn.execute("UPDATE nodes SET lifecycle = ?, updated_at = ? WHERE id = ?", (payload.lifecycle, now_iso(), node_id))
        log_audit(conn, user["id"], "LIFECYCLE_TRANSITION", node_id, {"from": old_stage, "to": payload.lifecycle})
        updated = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return row_to_node(updated)


@app.post("/api/edges")
def create_edge(payload: EdgeCreate, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    if payload.source_id == payload.target_id:
        raise HTTPException(status_code=400, detail="Cannot self-link a node")
    edge_id = str(uuid.uuid4())
    with get_db() as conn:
        src = conn.execute("SELECT * FROM nodes WHERE id = ?", (payload.source_id,)).fetchone()
        tgt = conn.execute("SELECT * FROM nodes WHERE id = ?", (payload.target_id,)).fetchone()
        if not src or not tgt:
            raise HTTPException(status_code=404, detail="Source or target node not found")
        if not can_read(src, user) or not can_read(tgt, user):
            raise HTTPException(status_code=403, detail="Permission denied on linked nodes")
        conn.execute(
            "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (edge_id, payload.source_id, payload.target_id, payload.relation, payload.weight, user["id"], now_iso()),
        )
        log_audit(conn, user["id"], "EDGE_CREATED", edge_id, {"source": payload.source_id, "target": payload.target_id, "relation": payload.relation})
        edge = conn.execute("SELECT * FROM edges WHERE id = ?", (edge_id,)).fetchone()
        return dict(edge)


@app.delete("/api/edges/{edge_id}")
def delete_edge(edge_id: str, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        conn.execute("DELETE FROM edges WHERE id = ?", (edge_id,))
        log_audit(conn, user["id"], "EDGE_DELETED", edge_id, {})
    return {"deleted": edge_id}


# ---------------------------------------------------------------------------
# AI Interactive Endpoints (Auto-Classify, Auto-Link, GraphRAG Copilot)
# ---------------------------------------------------------------------------
@app.post("/api/ai/auto-classify")
def ai_auto_classify(payload: AutoClassifyRequest, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    text = payload.raw_text.strip()
    lower = text.lower()

    # Heuristic + Semantic Galaxy Matching
    para = "resource"
    if any(k in lower for k in ["build", "launch", "sprint", "fix", "deploy", "todo", "mvp", "deadline"]):
        para = "project"
    elif any(k in lower for k in ["maintain", "standard", "policy", "health", "finance", "governance"]):
        para = "area"
    elif any(k in lower for k in ["old", "deprecated", "archive", "backup"]):
        para = "archive"

    schema = "concept"
    if any(k in lower for k in ["api", "code", "fastapi", "react", "function", "python", "threejs", "sql"]):
        schema = "code_module"
    elif any(k in lower for k in ["architecture", "system", "microservice", "cluster", "database", "graph"]):
        schema = "architecture"
    elif any(k in lower for k in ["deploy", "docker", "chmod", "chown", "monitor", "incident", "runbook"]):
        schema = "runbook"
    elif any(k in lower for k in ["test", "experiment", "benchmark", "vector", "llm", "ai"]):
        schema = "experiment"

    title = payload.title.strip() if payload.title else " ".join(text.split()[:6]).rstrip(".,;:")
    if len(title) < 3:
        title = "Captured Thought"

    with get_db() as conn:
        all_nodes = [r for r in conn.execute("SELECT * FROM nodes").fetchall() if can_read(r, user)]
        galaxies = [r for r in all_nodes if r["tier"] in ("galaxy", "system")]

        docs = {r["id"]: f"{r['title']} {r['content']} {r['tags']}" for r in all_nodes}
        docs["__query__"] = f"{title} {text}"
        vecs = compute_tfidf_vectors(docs)
        qvec = vecs["__query__"]

        best_parent = "univ-core"
        best_score = -1.0
        for g in galaxies:
            score = cosine_sim(qvec, vecs.get(g["id"], {}))
            if score > best_score:
                best_score = score
                best_parent = g["id"]

        node_id = f"wld-{uuid.uuid4().hex[:8]}"
        ts = now_iso()
        tags = list(dict.fromkeys(tokenize(text)[:4]))
        x, y, z = compute_orbital_position(conn, best_parent, "world")

        conn.execute(
            """
            INSERT INTO nodes (
                id, title, content, tier, parent_id, para_category, schema_type,
                lifecycle, health_status, owner_id, group_name, chmod, tags,
                x, y, z, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (node_id, title, text, "world", best_parent, para, schema, "distill", "operational", user["id"], user["group"], "755", json.dumps(tags), x, y, z, ts, ts),
        )
        conn.execute(
            "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), node_id, best_parent, "orbits", 1.0, "ai_curator", ts),
        )

        # Auto-link top semantic neighbors
        linked = []
        sims = []
        for r in all_nodes:
            if r["id"] in (node_id, best_parent, "univ-core"):
                continue
            s = cosine_sim(qvec, vecs.get(r["id"], {}))
            if s >= 0.14:
                sims.append((s, r))
        sims.sort(key=lambda item: item[0], reverse=True)
        for s, neighbor in sims[:2]:
            conn.execute(
                "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), node_id, neighbor["id"], "supports", round(s, 2), "ai_curator", ts),
            )
            linked.append({"id": neighbor["id"], "title": neighbor["title"], "similarity": round(s, 2)})

        log_audit(conn, "ai_curator", "AI_AUTO_CLASSIFY", node_id, {"parent": best_parent, "para": para, "schema": schema, "auto_linked": len(linked)})
        created = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return {"node": row_to_node(created), "placed_under": best_parent, "auto_linked": linked}


@app.post("/api/ai/auto-link")
def ai_auto_link(threshold: float = Query(default=0.18, ge=0.05, le=0.95), x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        nodes = [r for r in conn.execute("SELECT * FROM nodes WHERE tier != 'universe'").fetchall() if can_read(r, user)]
        existing_pairs = set()
        for e in conn.execute("SELECT source_id, target_id FROM edges").fetchall():
            existing_pairs.add((e["source_id"], e["target_id"]))
            existing_pairs.add((e["target_id"], e["source_id"]))

        docs = {n["id"]: f"{n['title']} {n['content']} {n['tags']}" for n in nodes}
        vecs = compute_tfidf_vectors(docs)

        created_links = []
        ts = now_iso()
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                a, b = nodes[i], nodes[j]
                if (a["id"], b["id"]) in existing_pairs:
                    continue
                sim = cosine_sim(vecs[a["id"]], vecs[b["id"]])
                if sim >= threshold:
                    edge_id = str(uuid.uuid4())
                    conn.execute(
                        "INSERT INTO edges (id, source_id, target_id, relation, weight, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (edge_id, a["id"], b["id"], "supports", round(sim, 2), "ai_curator", ts),
                    )
                    existing_pairs.add((a["id"], b["id"]))
                    created_links.append({"source": a["title"], "target": b["title"], "score": round(sim, 2)})

        log_audit(conn, "ai_curator", "AI_AUTO_LINK_SCAN", "univ-core", {"links_created": len(created_links), "threshold": threshold})
        return {"links_created": len(created_links), "links": created_links}


@app.post("/api/ai/copilot")
def ai_copilot(payload: CopilotRequest, x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        nodes = [r for r in conn.execute("SELECT * FROM nodes").fetchall() if can_read(r, user)]
        edges = conn.execute("SELECT * FROM edges").fetchall()

        node_map = {n["id"]: row_to_node(n) for n in nodes}
        docs = {n["id"]: f"{n['title']} {n['content']} {n['para_category']} {n['schema_type']} {n['tags']}" for n in nodes}
        docs["__q__"] = payload.query
        vecs = compute_tfidf_vectors(docs)
        qvec = vecs["__q__"]

        ranked = []
        for n in nodes:
            sim = cosine_sim(qvec, vecs.get(n["id"], {}))
            if any(w in n["title"].lower() for w in tokenize(payload.query)):
                sim += 0.15
            ranked.append((sim, n))
        ranked.sort(key=lambda x: x[0], reverse=True)
        top_nodes = [node_map[r["id"]] for _, r in ranked[:4]]
        top_ids = {n["id"] for n in top_nodes}

        # 1-hop graph neighbors
        neighbors = []
        for e in edges:
            if e["source_id"] in top_ids and e["target_id"] in node_map:
                neighbors.append(f"{node_map[e['source_id']]['title']} --[{e['relation']}]--> {node_map[e['target_id']]['title']}")
            elif e["target_id"] in top_ids and e["source_id"] in node_map:
                neighbors.append(f"{node_map[e['source_id']]['title']} --[{e['relation']}]--> {node_map[e['target_id']]['title']}")

        context_lines = [
            f"- [{n['tier'].upper()}] {n['title']} (owner={n['owner_id']}, chmod={n['chmod']}, lifecycle={n['lifecycle']}, PARA={n['para_category']}): {n['content']}"
            for n in top_nodes
        ]
        if neighbors:
            context_lines.append("Graph Connections:\n" + "\n".join(neighbors[:6]))
        context = "\n".join(context_lines)

        llm_reply = optional_openai_answer(payload.query, context)
        if llm_reply:
            mode = "openai-graphrag"
            answer = llm_reply
        else:
            mode = "local-tfidf-graphrag"
            summary_items = [
                f"• **{n['title']}** (`{n['tier']}` | `{n['lifecycle']}` | owner: `{n['owner_id']}`): {n['content']}"
                for n in top_nodes
            ]
            graph_note = f"\n\n**Graph Paths ({len(neighbors[:4])}):**\n" + "\n".join(f"- {g}" for g in neighbors[:4]) if neighbors else ""
            answer = (
                f"GraphRAG analysis for *\"{payload.query}\"* (accessible to `{user['id']}`):\n\n"
                + "\n".join(summary_items)
                + graph_note
            )

        log_audit(conn, user["id"], "AI_COPILOT_QUERY", "univ-core", {"mode": mode, "hits": len(top_nodes)})
        return {"mode": mode, "answer": answer, "matched_nodes": top_nodes}


# ---------------------------------------------------------------------------
# Backend Management Universe ("Mission Control")
# ---------------------------------------------------------------------------
@app.get("/api/system/status")
def system_status():
    with get_db() as conn:
        nodes = conn.execute("SELECT * FROM nodes").fetchall()
        edges_count = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        audits_count = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]

    by_tier, by_lifecycle, by_para, by_owner, by_health = {}, {}, {}, {}, {}
    for n in nodes:
        by_tier[n["tier"]] = by_tier.get(n["tier"], 0) + 1
        by_lifecycle[n["lifecycle"]] = by_lifecycle.get(n["lifecycle"], 0) + 1
        by_para[n["para_category"]] = by_para.get(n["para_category"], 0) + 1
        by_owner[n["owner_id"]] = by_owner.get(n["owner_id"], 0) + 1
        by_health[n["health_status"]] = by_health.get(n["health_status"], 0) + 1

    db_size_kb = round(DB_PATH.stat().st_size / 1024, 2) if DB_PATH.exists() else 0.0
    return {
        "status": "OPERATIONAL",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "storage_engine": "SQLite WAL + Graph/TF-IDF Engine",
        "db_size_kb": db_size_kb,
        "ai_engine": "OpenAI + Local GraphRAG" if os.getenv("OPENAI_API_KEY") else "Local TF-IDF GraphRAG (Offline Ready)",
        "totals": {"nodes": len(nodes), "edges": edges_count, "users": len(USERS), "audit_events": audits_count},
        "breakdown": {
            "tier": by_tier,
            "lifecycle": by_lifecycle,
            "para": by_para,
            "owner": by_owner,
            "health": by_health,
        },
        "timestamp": now_iso(),
    }


@app.get("/api/system/audit")
def system_audit(limit: int = Query(default=40, ge=1, le=200)):
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return {
        "logs": [
            {
                "id": r["id"],
                "actor_id": r["actor_id"],
                "action": r["action"],
                "target_id": r["target_id"],
                "details": json.loads(r["details"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


@app.get("/api/system/export")
def export_universe(x_user_id: Optional[str] = Header(default="root_owner")):
    user = get_active_user(x_user_id)
    with get_db() as conn:
        nodes = [row_to_node(r) for r in conn.execute("SELECT * FROM nodes").fetchall() if can_read(r, user)]
        visible_ids = {n["id"] for n in nodes}
        edges = [dict(e) for e in conn.execute("SELECT * FROM edges").fetchall() if e["source_id"] in visible_ids and e["target_id"] in visible_ids]
        log_audit(conn, user["id"], "UNIVERSE_EXPORTED", "univ-core", {"nodes": len(nodes), "edges": len(edges)})
    return JSONResponse(
        content={"exported_by": user["id"], "exported_at": now_iso(), "nodes": nodes, "edges": edges},
        headers={"Content-Disposition": "attachment; filename=cosmic-second-brain-export.json"},
    )
