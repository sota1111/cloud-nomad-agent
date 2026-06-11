"""Insert sample app requirement data on startup."""
from sqlalchemy.orm import Session

from app.models.requirement import AppRequirement

SAMPLES = [
    {
        "name": "kindle-sale-monitor",
        "description": "Kindleセール情報を監視してDiscordに通知する個人用定期ジョブ",
        "app_type": "job",
        "execution_frequency": "hourly",
        "monthly_access": 0,
        "storage_gb": 1,
        "has_image_video": False,
        "has_ai": False,
        "has_ocr": False,
        "has_rag": False,
        "has_notification": True,
        "has_personal_data": False,
        "is_static": False,
        "is_sample": True,
    },
    {
        "name": "shrine-stair-trainer",
        "description": "神社の階段トレーニング記録アプリ。localStorage中心、API不要の静的Webアプリ",
        "app_type": "static",
        "execution_frequency": None,
        "monthly_access": 100,
        "storage_gb": 0,
        "has_image_video": False,
        "has_ai": False,
        "has_ocr": False,
        "has_rag": False,
        "has_notification": False,
        "has_personal_data": False,
        "is_static": True,
        "is_sample": True,
    },
    {
        "name": "toddler-nas-photo-indexer",
        "description": "自宅NASの写真を管理・画像解析・OCRでメタデータ抽出するアプリ",
        "app_type": "image",
        "execution_frequency": "daily",
        "monthly_access": 500,
        "storage_gb": 50,
        "has_image_video": True,
        "has_ai": False,
        "has_ocr": True,
        "has_rag": False,
        "has_notification": False,
        "has_personal_data": False,
        "is_static": False,
        "is_sample": True,
    },
    {
        "name": "toddler-private-rag",
        "description": (
            "保育園資料・育児メモをOCR+RAGで検索・AI要約する個人情報を含む文書検索アプリ"
        ),
        "app_type": "rag",
        "execution_frequency": None,
        "monthly_access": 200,
        "storage_gb": 5,
        "has_image_video": False,
        "has_ai": True,
        "has_ocr": True,
        "has_rag": True,
        "has_notification": False,
        "has_personal_data": True,
        "is_static": False,
        "is_sample": True,
    },
]


def seed_samples(db: Session) -> None:
    """Insert sample data if not already present."""
    existing = db.query(AppRequirement).filter(AppRequirement.is_sample.is_(True)).count()
    if existing >= len(SAMPLES):
        return

    for sample in SAMPLES:
        exists = db.query(AppRequirement).filter(AppRequirement.name == sample["name"]).first()
        if not exists:
            req = AppRequirement(**sample)
            db.add(req)

    db.commit()
