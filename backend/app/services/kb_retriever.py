from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.kb_article import KbArticle


@dataclass
class KbMatch:
    article_id: str
    confidence: float
    solution_steps: list[str]


class KbRetriever:
    def __init__(self, db: Session):
        self.db = db

    def search(self, device_type: str | None, issue_category: str | None, text: str | None) -> KbMatch | None:
        if not device_type or device_type == "unknown":
            return None
        query = self.db.query(KbArticle).filter(KbArticle.device_type == device_type)
        articles = query.all()
        if not articles:
            return None
        text = text or ""
        best_article: KbArticle | None = None
        best_score = 0
        for article in articles:
            score = 0
            if issue_category and article.issue_category == issue_category:
                score += 2
            score += sum(1 for keyword in article.keywords if keyword.lower() in text.lower())
            if score > best_score:
                best_score = score
                best_article = article
        if not best_article or best_score < 2:
            return None
        confidence = min(0.95, 0.55 + best_score * 0.12)
        return KbMatch(best_article.article_id, confidence, best_article.solution_steps)
