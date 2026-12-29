from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field

class UserSettings(BaseModel):
    user_id: str
    target_language: str = "en"
    native_language: str = "ru"
    level: Literal["A1", "A2", "B1", "B2", "C1", "C2"] = "A1"
    interests: List[str] = []

class ChatRequest(BaseModel):
    user_id: str
    message: str
    content_id: str | None = None   # 4.6: the text the learner is discussing (content mode)

class LessonStartRequest(BaseModel):
    user_id: str
    scenario_id: str

class LessonMessageRequest(BaseModel):
    user_id: str
    message: str

class PlacementAnswer(BaseModel):
    item_id: str
    choice: Optional[str] = None

class PlacementProduction(BaseModel):
    prompt_id: str
    text: str = ""

class PlacementRequest(BaseModel):
    user_id: str
    answers: List[PlacementAnswer] = []
    production: List[PlacementProduction] = []
    apply_level: bool = False   # finish only: write the placed level into the profile

class PracticeCheckRequest(BaseModel):
    exercise_id: str
    user_id: Optional[str] = None                  # when given, the first slip goes into the error log
    response: Union[str, List[str], None] = None   # text, or the ordered tokens for `order`
    attempt: int = 1

class PracticeResult(BaseModel):
    exercise_id: str
    result: str
    attempts: int = 1

class PracticeFinishRequest(BaseModel):
    user_id: str
    results: List[PracticeResult] = []

class InputCheckRequest(BaseModel):
    question_id: str
    choice: Optional[str] = None

class InputResult(BaseModel):
    question_id: str
    correct: bool = False

class InputFinishRequest(BaseModel):
    user_id: str
    results: List[InputResult] = []


class SrsReviewRequest(BaseModel):
    language: str = "es"
    card_id: str
    response: Optional[str] = None    # typed or recognised answer; empty = «не помню»
    mode: str = "typed"               # typed | spoken (browser speech recognition)
    tz_offset: int = 0                # JS getTimezoneOffset()


class OwnWordRequest(BaseModel):
    """3.5 slice 2: a «¿Cómo se dice…?» answer from the chat → the learner's own review card."""
    language: str = "es"
    tz_offset: int = 0
    say: Dict[str, Any]


class SrsOfflineReview(BaseModel):
    id: str = Field(..., max_length=64)             # client id: a repeated upload is ignored
    card_id: str
    response: Optional[str] = None
    mode: str = "typed"
    day: str                                        # the learner's local day of the answer (YYYY-MM-DD)


class SrsSyncRequest(BaseModel):
    """Answers given in the warm-up without internet (roadmap C.8 slice e), graded on reconnect."""
    language: str = "es"
    tz_offset: int = 0
    reviews: List[SrsOfflineReview] = Field(default_factory=list, max_length=200)


class RoleplayRequest(BaseModel):
    user_id: str


class AuthRequest(BaseModel):          # roadmap C.8 (a): login / sign-up
    email: str
    password: str
    signup_code: Optional[str] = None  # needed after the first account when LINGMATE_SIGNUP_CODE is set
    user_id: Optional[str] = None      # first account only: keep an existing local user's data


class DeleteMyDataRequest(BaseModel):   # roadmap 5.5: delete my data
    confirm: str = ""
    password: Optional[str] = None
