from sqlalchemy.orm import Session

from app.models.conversation import Conversation


class ConversationService:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_state(self, session_id: str, user_id: str | None) -> dict:
        conversation = self.db.query(Conversation).filter(Conversation.session_id == session_id).first()
        if conversation:
            return dict(conversation.state or {})
        state = {
            "session_id": session_id,
            "user_id": user_id,
            "messages": [],
            "missing_fields": [],
            "self_service_steps": [],
            "attempted_actions": [],
            "attachments": [],
        }
        self.db.add(Conversation(session_id=session_id, user_id=user_id, state=state))
        self.db.commit()
        return state

    def save_state(self, session_id: str, user_id: str | None, state: dict) -> None:
        conversation = self.db.query(Conversation).filter(Conversation.session_id == session_id).first()
        if conversation:
            conversation.user_id = user_id
            conversation.state = state
        else:
            conversation = Conversation(session_id=session_id, user_id=user_id, state=state)
            self.db.add(conversation)
        self.db.commit()
