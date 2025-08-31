from pydantic import BaseModel
from typing import List

class MoveRequest(BaseModel):
    user_id: str
    tasks: List[str]

class MoveResponse(BaseModel):
    workflow_id: str
    message: str


class StatusResponse(BaseModel):
    workflow_id: str
    user_id: str
    tasks: List[str]
    completed_tasks: List[str]
    messages: List[tuple] # A list of tuples, e.g., ('human', 'message content')
