from fastapi.testclient import TestClient
from main import app


def test_system_operational_and_seed():
    with TestClient(app) as client:
        res = client.get("/api/system/status")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "OPERATIONAL"
        assert data["totals"]["nodes"] >= 13

        ui = client.get("/")
        assert ui.status_code == 200


def test_chown_chmod_isolation():
    with TestClient(app) as client:
        # Root sees everything including Private Root Vault (700)
        root_view = client.get("/api/universe", headers={"X-User-Id": "root_owner"}).json()
        root_ids = {n["id"] for n in root_view["nodes"]}
        assert "wld-vault" in root_ids

        # team_dev cannot see chmod 700 root vault
        dev_view = client.get("/api/universe", headers={"X-User-Id": "team_dev"}).json()
        dev_ids = {n["id"] for n in dev_view["nodes"]}
        assert "wld-vault" not in dev_ids
        assert dev_view["hidden_count"] >= 1

        # Create node as root, then chown to architect:engineering (750)
        created = client.post(
            "/api/nodes",
            headers={"X-User-Id": "root_owner"},
            json={"title": "CI Chown Test World", "content": "Testing RBAC", "tier": "world", "parent_id": "gal-eng", "chmod": "700"},
        )
        assert created.status_code == 200
        node_id = created.json()["id"]

        chown_res = client.post(
            f"/api/nodes/{node_id}/chown",
            headers={"X-User-Id": "root_owner"},
            json={"owner_id": "architect", "group_name": "engineering", "chmod": "750"},
        )
        assert chown_res.status_code == 200
        assert chown_res.json()["owner_id"] == "architect"

        # team_dev (engineering group) can now read 750 node, but cannot overwrite it (403)
        dev_write = client.patch(
            f"/api/nodes/{node_id}",
            headers={"X-User-Id": "team_dev"},
            json={"title": "Hacked Title"},
        )
        assert dev_write.status_code == 403


def test_lifecycle_ai_classify_and_copilot():
    with TestClient(app) as client:
        ai_res = client.post(
            "/api/ai/auto-classify",
            headers={"X-User-Id": "root_owner"},
            json={"raw_text": "Deploy distributed Redis caching cluster for FastAPI backend API gateway"},
        )
        assert ai_res.status_code == 200
        node_id = ai_res.json()["node"]["id"]

        lc_res = client.post(
            f"/api/nodes/{node_id}/lifecycle",
            headers={"X-User-Id": "root_owner"},
            json={"lifecycle": "develop"},
        )
        assert lc_res.status_code == 200
        assert lc_res.json()["lifecycle"] == "develop"

        copilot = client.post(
            "/api/ai/copilot",
            headers={"X-User-Id": "root_owner"},
            json={"query": "How does FastAPI Redis caching work?"},
        )
        assert copilot.status_code == 200
        assert len(copilot.json()["matched_nodes"]) >= 1
