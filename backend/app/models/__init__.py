"""
Import all models here so that Base.metadata is fully populated
wherever `from app.core.database import Base` is used (e.g. for
Alembic-style create_all in dev, or test setup).
"""
from app.models.user import User  # noqa: F401
from app.models.profile import LearnerProfile  # noqa: F401
from app.models.skill import Skill, SkillPrerequisite, UserSkill  # noqa: F401
from app.models.resource import (  # noqa: F401
    Resource,
    ResourceSkill,
    ResourcePrerequisite,
    CompletedResource,
)
from app.models.goal import Goal  # noqa: F401
from app.models.learning_path import LearningPath, LearningPathItem, Milestone  # noqa: F401
from app.models.progress import Progress, Assessment, AssessmentResult  # noqa: F401
from app.models.recommendation import Recommendation, RecommendationFeedback  # noqa: F401
from app.models.chat import ChatSession, ChatMessage  # noqa: F401
