"""
Integration tests that exercise the recommendation engine against a real
database. These require Postgres+pgvector to be running (e.g. via
`docker compose up postgres` and having run `python -m app.seed` first).
They are skipped automatically (see conftest.py) if the DB isn't reachable.
"""
import uuid
import pytest

from app.models.user import User
from app.models.skill import Skill, UserSkill
from app.models.resource import Resource, CompletedResource
from app.core.security import hash_password
from app.recommender.engine import generate_recommendations
from app.services.skill_gap_service import analyze_skill_gap


@pytest.fixture
def test_user(db_session):
    user = User(
        id=uuid.uuid4(),
        name="Test Learner",
        email=f"test-{uuid.uuid4()}@example.com",
        password_hash=hash_password("TestPassword123"),
    )
    db_session.add(user)
    db_session.commit()
    yield user
    db_session.delete(user)
    db_session.commit()


def test_skill_gap_analysis_returns_expected_shape(db_session, test_user):
    result = analyze_skill_gap(test_user.id, "Machine Learning Engineer", db_session)
    assert result["goal"] == "Machine Learning Engineer"
    assert "missing_skills" in result
    assert "have_skills" in result
    # A brand-new user should be missing most/all required skills.
    assert len(result["missing_skills"]) > 0


def test_completed_resources_are_never_recommended(db_session, test_user):
    resources = db_session.query(Resource).limit(1).all()
    if not resources:
        pytest.skip("No seed resources present - run `python -m app.seed` first")
    resource = resources[0]
    db_session.add(
        CompletedResource(id=uuid.uuid4(), user_id=test_user.id, resource_id=resource.id)
    )
    db_session.commit()

    recommendations = generate_recommendations(test_user.id, "Full Stack Developer", db_session, top_n=50)
    recommended_ids = {r.resource.id for r in recommendations}
    assert resource.id not in recommended_ids


def test_higher_proficiency_reduces_skill_gap(db_session, test_user):
    python_skill = db_session.query(Skill).filter(Skill.name == "Python").first()
    if not python_skill:
        pytest.skip("Seed data not present - run `python -m app.seed` first")

    before = analyze_skill_gap(test_user.id, "Backend Developer", db_session)
    assert "Python" in before["missing_skills"]

    db_session.add(
        UserSkill(id=uuid.uuid4(), user_id=test_user.id, skill_id=python_skill.id, proficiency=80)
    )
    db_session.commit()

    after = analyze_skill_gap(test_user.id, "Backend Developer", db_session)
    assert "Python" in after["have_skills"]
    assert "Python" not in after["missing_skills"]
