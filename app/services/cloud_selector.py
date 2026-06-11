"""Rule-based cloud platform selection engine."""
from app.schemas.requirement import CloudScore, ComparisonResult

# Cloud names
GCP = "GCP"
AWS = "AWS"
AZURE = "Azure"
CLOUDFLARE = "Cloudflare"


def select_cloud(req) -> ComparisonResult:
    """
    Given an AppRequirement object, return a ComparisonResult with scores for all 4 clouds.
    The cloud with the highest score is recommended.
    """
    scores = {
        GCP: _score_gcp(req),
        AWS: _score_aws(req),
        AZURE: _score_azure(req),
        CLOUDFLARE: _score_cloudflare(req),
    }

    # Sort by score descending
    sorted_clouds = sorted(scores.items(), key=lambda x: x[1]["score"], reverse=True)
    recommended = sorted_clouds[0][0]

    cloud_scores = [
        CloudScore(
            cloud=cloud,
            score=data["score"],
            monthly_cost_usd=data["monthly_cost_usd"],
            free_tier_usage=data["free_tier_usage"],
            operation_difficulty=data["operation_difficulty"],
            recommended_services=data["recommended_services"],
            reasons=data["reasons"],
            rejection_reasons=data["rejection_reasons"],
            migration_candidate=data.get("migration_candidate"),
        )
        for cloud, data in sorted_clouds
    ]

    recommended_data = scores[recommended]
    architecture = _build_architecture(recommended, req)

    return ComparisonResult(
        requirement_id=req.id,
        requirement_name=req.name,
        recommended_cloud=recommended,
        recommended_reason=" / ".join(recommended_data["reasons"]),
        recommended_architecture=architecture,
        scores=cloud_scores,
    )


def _score_gcp(req) -> dict:
    score = 50
    reasons = []
    rejection_reasons = []
    services = []
    monthly_cost = 0.0

    # GCP strengths
    if req.app_type in ("job", "api", "web"):
        score += 20
        reasons.append("Cloud Run / Cloud Scheduler で定期ジョブ・API に最適")
        services.extend(["Cloud Run", "Cloud Scheduler"])

    if req.has_notification:
        score += 10
        reasons.append("Pub/Sub + Cloud Functions で通知処理が簡単")
        services.extend(["Cloud Pub/Sub", "Cloud Functions"])

    if not req.has_image_video and not req.has_ocr and not req.has_rag:
        score += 10
        reasons.append("画像処理・OCR・RAGが不要で軽量構成が可能")

    if req.storage_gb is not None and req.storage_gb < 10:
        score += 10
        reasons.append("Firestore / SQLite でシンプルなDB管理")
        services.append("Firestore")

    if req.monthly_access is None or req.monthly_access < 10000:
        score += 10
        reasons.append("小規模利用で無料枠に収まりやすい")

    # GCP weaknesses
    if req.has_ocr:
        score -= 10
        rejection_reasons.append("OCR処理はAWS Textractが優位")

    if req.has_rag or req.has_personal_data:
        score -= 15
        rejection_reasons.append("RAG・個人情報処理はAzure OpenAIサービスが充実")

    if req.is_static:
        score -= 20
        rejection_reasons.append("静的サイトはCloudflare Pagesの方がシンプル・無料")

    if req.has_image_video:
        score -= 10
        rejection_reasons.append("大規模画像処理はAWS S3/Rekognitionが優位")

    # Cost estimation
    if score >= 70:
        monthly_cost = 0.0  # Likely fits free tier
    elif score >= 50:
        monthly_cost = 5.0
    else:
        monthly_cost = 15.0

    free_tier = "High" if monthly_cost == 0 else ("Medium" if monthly_cost < 10 else "Low")

    if not services:
        services = ["Cloud Run", "Cloud SQL"]

    return {
        "score": max(0, score),
        "monthly_cost_usd": monthly_cost,
        "free_tier_usage": free_tier,
        "operation_difficulty": "Medium",
        "recommended_services": list(dict.fromkeys(services)),
        "reasons": reasons if reasons else ["汎用Webアプリ・API向け"],
        "rejection_reasons": rejection_reasons,
        "migration_candidate": "AWS",
    }


def _score_aws(req) -> dict:
    score = 50
    reasons = []
    rejection_reasons = []
    services = []
    monthly_cost = 0.0

    # AWS strengths
    if req.has_image_video:
        score += 25
        reasons.append("S3 + Rekognition で画像処理に最適")
        services.extend(["S3", "Rekognition", "Lambda"])

    if req.has_ocr:
        score += 25
        reasons.append("Textract でOCR処理が優秀")
        services.append("Textract")

    if req.app_type == "image":
        score += 20
        reasons.append("画像解析ワークロードに特化したサービス群")
        services.extend(["S3", "Lambda", "Rekognition"])

    if req.storage_gb is not None and req.storage_gb > 10:
        score += 10
        reasons.append("S3 で大容量ストレージを低コストで管理")
        services.append("S3")

    # AWS weaknesses
    if req.is_static:
        score -= 15
        rejection_reasons.append("静的サイトはCloudflare Pagesがよりシンプル")

    if req.has_rag or req.has_personal_data:
        score -= 10
        rejection_reasons.append("RAG・個人情報はAzureの方がコンプライアンス対応充実")

    if req.app_type == "job" and not req.has_image_video and not req.has_ocr:
        score -= 10
        rejection_reasons.append("シンプルな定期ジョブはGCP Cloud Schedulerの方が安価")

    # Cost estimation
    if req.has_image_video or req.has_ocr:
        monthly_cost = 10.0
    elif score >= 60:
        monthly_cost = 5.0
    else:
        monthly_cost = 20.0

    free_tier = "Medium" if monthly_cost < 10 else "Low"

    if not services:
        services = ["EC2", "S3", "Lambda"]

    return {
        "score": max(0, score),
        "monthly_cost_usd": monthly_cost,
        "free_tier_usage": free_tier,
        "operation_difficulty": "Hard",
        "recommended_services": list(dict.fromkeys(services)),
        "reasons": reasons if reasons else ["汎用クラウドインフラ"],
        "rejection_reasons": rejection_reasons,
        "migration_candidate": "GCP",
    }


def _score_azure(req) -> dict:
    score = 50
    reasons = []
    rejection_reasons = []
    services = []
    monthly_cost = 0.0

    # Azure strengths
    if req.has_rag:
        score += 30
        reasons.append("Azure OpenAI + AI Search でRAGパイプライン構築が最適")
        services.extend(["Azure OpenAI", "Azure AI Search", "Cosmos DB"])

    if req.has_personal_data:
        score += 25
        reasons.append("GDPR・個人情報保護のコンプライアンス対応が充実")
        services.append("Azure Key Vault")

    if req.has_ai:
        score += 20
        reasons.append("Azure OpenAI Service でAI機能を安全に利用可能")
        services.extend(["Azure OpenAI", "Azure Functions"])

    if req.has_ocr and req.has_rag:
        score += 10
        reasons.append("Document Intelligence (旧Form Recognizer) でOCR+RAG統合が容易")
        services.append("Document Intelligence")

    # Azure weaknesses
    if req.is_static:
        score -= 20
        rejection_reasons.append("静的サイトはCloudflare Pagesが最適")

    if req.app_type == "job" and not req.has_ai and not req.has_rag:
        score -= 15
        rejection_reasons.append("シンプルな定期ジョブはGCP Cloud Schedulerが安価")

    if req.has_image_video and not req.has_ai:
        score -= 5
        rejection_reasons.append("画像処理のみならAWS Rekognitionが優位")

    # Cost estimation
    if req.has_rag or req.has_ai:
        monthly_cost = 20.0
    elif score >= 60:
        monthly_cost = 15.0
    else:
        monthly_cost = 30.0

    free_tier = "Low"

    if not services:
        services = ["Azure App Service", "Azure SQL", "Azure Functions"]

    return {
        "score": max(0, score),
        "monthly_cost_usd": monthly_cost,
        "free_tier_usage": free_tier,
        "operation_difficulty": "Hard",
        "recommended_services": list(dict.fromkeys(services)),
        "reasons": reasons if reasons else ["エンタープライズ向けクラウド"],
        "rejection_reasons": rejection_reasons,
        "migration_candidate": "GCP",
    }


def _score_cloudflare(req) -> dict:
    score = 50
    reasons = []
    rejection_reasons = []
    services = []
    monthly_cost = 0.0

    # Cloudflare strengths
    if req.is_static:
        score += 40
        reasons.append("Cloudflare Pages で静的サイトを無料・高速にデプロイ可能")
        services.append("Cloudflare Pages")

    if req.app_type == "static":
        score += 30
        reasons.append("静的サイトのホスティングに特化・無料枠が充実")
        services.extend(["Cloudflare Pages", "Cloudflare Workers"])

    if req.monthly_access is None or req.monthly_access < 1000:
        score += 15
        reasons.append("個人利用規模で無料枠に完全に収まる")

    if not req.has_ai and not req.has_ocr and not req.has_rag and not req.has_image_video:
        score += 10
        reasons.append("シンプルな構成で運用負荷が最小")

    # Cloudflare weaknesses
    if req.app_type in ("job", "api") and req.has_notification:
        score -= 20
        rejection_reasons.append("定期ジョブ・通知処理はGCP Cloud Schedulerが適切")

    if req.has_image_video:
        score -= 25
        rejection_reasons.append("画像処理・大容量ストレージはAWSが優位")

    if req.has_ocr or req.has_rag or req.has_ai:
        score -= 30
        rejection_reasons.append("AI/ML処理はGCP・AWS・Azureの専用サービスが必要")

    if req.storage_gb is not None and req.storage_gb > 5:
        score -= 15
        rejection_reasons.append("大容量データストレージはAWS S3が適切")

    if req.has_personal_data:
        score -= 10
        rejection_reasons.append("個人情報管理のコンプライアンス対応はAzureが充実")

    # Cost estimation
    monthly_cost = 0.0  # Cloudflare free tier is very generous for static sites

    free_tier = "High" if score >= 70 else "Medium"

    if not services:
        services = ["Cloudflare Pages", "Cloudflare Workers"]

    return {
        "score": max(0, score),
        "monthly_cost_usd": monthly_cost,
        "free_tier_usage": free_tier,
        "operation_difficulty": "Easy",
        "recommended_services": list(dict.fromkeys(services)),
        "reasons": reasons if reasons else ["CDN・静的コンテンツ配信"],
        "rejection_reasons": rejection_reasons,
        "migration_candidate": "GCP",
    }


def _build_architecture(cloud: str, req) -> str:
    """Build a text description of the recommended architecture."""
    if cloud == GCP:
        if req.app_type == "job":
            return (
                "Cloud Scheduler → Cloud Run (定期実行) → "
                f"{'Firestore' if (req.storage_gb or 0) < 10 else 'Cloud SQL'} "
                f"{'→ Cloud Pub/Sub → 通知' if req.has_notification else ''}"
            )
        return "Cloud Run (API) → Cloud SQL / Firestore → Cloud Storage"

    elif cloud == AWS:
        if req.has_ocr or req.has_image_video:
            return (
                "S3 (画像保存) → Lambda (トリガー) → "
                f"{'Textract (OCR)' if req.has_ocr else 'Rekognition (画像解析)'} "
                "→ DynamoDB (メタデータ)"
            )
        return "EC2 / ECS → RDS → S3"

    elif cloud == AZURE:
        if req.has_rag:
            return (
                "Document Intelligence (OCR) → Azure Blob Storage → "
                "Azure AI Search (インデックス) → Azure OpenAI (RAG検索・要約) → Azure Functions"
            )
        return "Azure App Service → Azure SQL → Azure Blob Storage → Azure OpenAI"

    elif cloud == CLOUDFLARE:
        return (
            "Cloudflare Pages (静的ホスティング) → "
            "Cloudflare Workers (軽量API, 必要な場合) → "
            "KV Storage (設定・キャッシュ)"
        )

    return "クラウド標準構成"
