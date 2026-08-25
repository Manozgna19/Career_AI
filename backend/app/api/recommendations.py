import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.profile import LearnerProfile
from app.models.recommendation import Recommendation, RecommendationFeedback
from app.models.resource import Resource
from app.schemas.resource import RecommendationOut, ResourceOut, RecommendationFeedbackIn
from app.recommender.engine import generate_recommendations
from app.ai.explanation import explain_recommendation
from app.services import adaptive_service

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post("/generate", response_model=list[RecommendationOut])
def generate(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == current_user.id).first()
    if not profile or not profile.career_goal:
        raise HTTPException(status_code=400, detail="Set a career goal first (via /goal or /profile)")

    scored = generate_recommendations(current_user.id, profile.career_goal, db)

    out = []
    for sr in scored:
        explanation = explain_recommendation(profile.career_goal, sr.resource.title, sr.reasons)
        rec = Recommendation(
            id=uuid.uuid4(),
            user_id=current_user.id,
            resource_id=sr.resource.id,
            score=sr.score,
            reasons=sr.reasons,
            explanation=explanation,
        )
        db.add(rec)
        out.append((rec, sr))
    db.commit()

    return [
        RecommendationOut(
            id=rec.id,
            resource=ResourceOut.model_validate(sr.resource),
            score=float(rec.score),
            reasons=sr.reasons,
            explanation=rec.explanation,
        )
        for rec, sr in out
    ]


@router.get("", response_model=list[RecommendationOut])
def list_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Recommendation, Resource)
        .join(Resource, Resource.id == Recommendation.resource_id)
        .filter(Recommendation.user_id == current_user.id)
        .order_by(Recommendation.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        RecommendationOut(
            id=rec.id,
            resource=ResourceOut.model_validate(resource),
            score=float(rec.score),
            reasons=rec.reasons or [],
            explanation=rec.explanation or "",
        )
        for rec, resource in rows
    ]


@router.post("/{recommendation_id}/feedback")
def give_feedback(
    recommendation_id: uuid.UUID,
    payload: RecommendationFeedbackIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.feedback not in ("too_difficult", "too_easy", "not_useful", "helpful"):
        raise HTTPException(status_code=400, detail="Invalid feedback value")

    rec = (
        db.query(Recommendation)
        .filter(Recommendation.id == recommendation_id, Recommendation.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    resource = db.query(Resource).filter(Resource.id == rec.resource_id).first()
    db.add(
        RecommendationFeedback(
            id=uuid.uuid4(),
            recommendation_id=rec.id,
            user_id=current_user.id,
            feedback=payload.feedback,
        )
    )
    db.commit()

    hint = adaptive_service.apply_recommendation_feedback(payload.feedback, resource.difficulty if resource else "")
    return {"status": "recorded", "adaptive_hint": hint}
