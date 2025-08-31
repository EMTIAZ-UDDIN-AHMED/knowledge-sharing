import uuid
from fastapi import APIRouter, BackgroundTasks, HTTPException
from .models import MoveRequest, MoveResponse, StatusResponse
from .orchestration import start_move_journey_async, get_workflow_state

router = APIRouter()

@router.post("/moves", response_model=MoveResponse)
def create_move(move_request: MoveRequest, background_tasks: BackgroundTasks):
    """
    Initiates a new move journey. This starts the workflow in the background.
    """
    workflow_id = str(uuid.uuid4())

    # Add the long-running graph execution as a background task
    background_tasks.add_task(start_move_journey_async, workflow_id, move_request)

    # Immediately return to the client
    return MoveResponse(
        workflow_id=workflow_id,
        message="Move journey initiated. Poll the status endpoint for updates."
    )

@router.get("/moves/{workflow_id}/status", response_model=StatusResponse)
def get_move_status(workflow_id: str):
    """
    Retrieves the current status of a move journey workflow.
    """
    state = get_workflow_state(workflow_id)
    if not state:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # The state object from langgraph has a 'data' attribute with the raw state dict
    state_data = state.data

    # Convert BaseMessage objects to serializable tuples
    serializable_messages = []
    for msg in state_data.get("messages", []):
        # msg can be a tuple or a BaseMessage object from AIMessage, HumanMessage etc.
        if hasattr(msg, 'type') and hasattr(msg, 'content'):
            serializable_messages.append((msg.type, msg.content))
        elif isinstance(msg, tuple):
            serializable_messages.append(msg)

    return StatusResponse(
        workflow_id=workflow_id,
        user_id=state_data.get("user_id", ""),
        tasks=state_data.get("tasks", []),
        completed_tasks=state_data.get("completed_tasks", []),
        messages=serializable_messages,
    )
