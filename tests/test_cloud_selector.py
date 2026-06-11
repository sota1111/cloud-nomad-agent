"""Tests for cloud selection logic - verifies 4 sample apps get expected recommendations."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.requirement import AppRequirement
from app.services.cloud_selector import select_cloud
from app.services.sample_data import seed_samples

TEST_DB_URL = "sqlite:///./test_cloud_nomad.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)


@pytest.fixture
def db():
    db = TestSessionLocal()
    seed_samples(db)
    yield db
    db.close()


def _get_sample(db, name: str) -> AppRequirement:
    return db.query(AppRequirement).filter(AppRequirement.name == name).first()


class TestSampleRecommendations:
    def test_kindle_sale_monitor_recommends_gcp(self, db):
        req = _get_sample(db, "kindle-sale-monitor")
        assert req is not None
        result = select_cloud(req)
        assert result.recommended_cloud == "GCP", (
            f"Expected GCP, got {result.recommended_cloud}. Scores: "
            + ", ".join(f"{s.cloud}:{s.score}" for s in result.scores)
        )

    def test_shrine_stair_trainer_recommends_cloudflare(self, db):
        req = _get_sample(db, "shrine-stair-trainer")
        assert req is not None
        result = select_cloud(req)
        assert result.recommended_cloud == "Cloudflare", (
            f"Expected Cloudflare, got {result.recommended_cloud}. Scores: "
            + ", ".join(f"{s.cloud}:{s.score}" for s in result.scores)
        )

    def test_toddler_nas_recommends_aws(self, db):
        req = _get_sample(db, "toddler-nas-photo-indexer")
        assert req is not None
        result = select_cloud(req)
        assert result.recommended_cloud == "AWS", (
            f"Expected AWS, got {result.recommended_cloud}. Scores: "
            + ", ".join(f"{s.cloud}:{s.score}" for s in result.scores)
        )

    def test_toddler_rag_recommends_azure(self, db):
        req = _get_sample(db, "toddler-private-rag")
        assert req is not None
        result = select_cloud(req)
        assert result.recommended_cloud == "Azure", (
            f"Expected Azure, got {result.recommended_cloud}. Scores: "
            + ", ".join(f"{s.cloud}:{s.score}" for s in result.scores)
        )


class TestCloudSelectorLogic:
    def _make_req(self, **kwargs) -> AppRequirement:
        defaults = {
            "id": 999,
            "name": "test",
            "app_type": "web",
            "has_image_video": False,
            "has_ai": False,
            "has_ocr": False,
            "has_rag": False,
            "has_notification": False,
            "has_personal_data": False,
            "is_static": False,
            "monthly_access": 0,
            "storage_gb": 0,
        }
        defaults.update(kwargs)
        return AppRequirement(**defaults)

    def test_static_site_recommends_cloudflare(self):
        req = self._make_req(app_type="static", is_static=True)
        result = select_cloud(req)
        assert result.recommended_cloud == "Cloudflare"

    def test_rag_with_personal_data_recommends_azure(self):
        req = self._make_req(app_type="rag", has_rag=True, has_ai=True, has_personal_data=True)
        result = select_cloud(req)
        assert result.recommended_cloud == "Azure"

    def test_image_ocr_recommends_aws(self):
        req = self._make_req(app_type="image", has_image_video=True, has_ocr=True, storage_gb=20)
        result = select_cloud(req)
        assert result.recommended_cloud == "AWS"

    def test_comparison_result_has_all_clouds(self):
        req = self._make_req()
        result = select_cloud(req)
        cloud_names = [s.cloud for s in result.scores]
        assert "GCP" in cloud_names
        assert "AWS" in cloud_names
        assert "Azure" in cloud_names
        assert "Cloudflare" in cloud_names

    def test_scores_are_sorted_descending(self):
        req = self._make_req()
        result = select_cloud(req)
        scores = [s.score for s in result.scores]
        assert scores == sorted(scores, reverse=True)

    def test_recommended_cloud_has_highest_score(self):
        req = self._make_req(app_type="job", has_notification=True)
        result = select_cloud(req)
        top_score = result.scores[0]
        assert top_score.cloud == result.recommended_cloud


class TestAPIRoutes:
    def test_api_health(self):
        from fastapi.testclient import TestClient

        from app.main import app
        client = TestClient(app)
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_create_and_compare_requirement(self):
        from fastapi.testclient import TestClient

        from app.main import app
        client = TestClient(app)

        # Create a requirement
        resp = client.post("/api/requirements", json={
            "name": "test-api-app",
            "app_type": "job",
            "has_notification": True,
        })
        assert resp.status_code == 201
        req_id = resp.json()["id"]

        # Compare clouds
        resp = client.get(f"/api/requirements/{req_id}/compare")
        assert resp.status_code == 200
        data = resp.json()
        assert data["recommended_cloud"] in ["GCP", "AWS", "Azure", "Cloudflare"]
        assert len(data["scores"]) == 4
