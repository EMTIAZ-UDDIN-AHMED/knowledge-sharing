import uuid
import asyncio
from typing import List, TypedDict, Annotated

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from .models import MoveRequest

# 1. Define the state for our graph
class AgentState(TypedDict):
    user_id: str
    tasks: List[str]
    completed_tasks: List[str]
    messages: Annotated[list, add_messages]
    current_task_result: str

# 2. Define the mock agent nodes
async def utility_agent(state: AgentState):
    print("---EXECUTING UTILITY AGENT---")
    await asyncio.sleep(1) # Simulate async work
    return {"current_task_result": "Utilities set up successfully."}

async def broadband_agent(state: AgentState):
    print("---EXECUTING BROADBAND AGENT---")
    await asyncio.sleep(1)
    return {"current_task_result": "Broadband arranged successfully."}

# Using async def for all agents now
async def council_tax_agent(state: AgentState):
    print("---EXECUTING COUNCIL TAX AGENT---")
    await asyncio.sleep(1)
    return {"current_task_result": "Council tax updated."}

async def insurance_agent(state: AgentState):
    print("---EXECUTING INSURANCE AGENT---")
    await asyncio.sleep(1)
    return {"current_task_result": "Insurance options found."}

async def removals_agent(state: AgentState):
    print("---EXECUTING REMOVALS AGENT---")
    await asyncio.sleep(1)
    return {"current_task_result": "Removals company booked."}


agent_map = {
    "setup_utilities": utility_agent,
    "arrange_broadband": broadband_agent,
    "update_council_tax": council_tax_agent,
    "find_insurance": insurance_agent,
    "book_removals": removals_agent,
}

# 3. Define helper nodes for the graph logic
def update_completed_tasks(state: AgentState):
    tasks = state.get("tasks", [])
    completed_tasks = state.get("completed_tasks", [])

    last_task_to_run = ""
    for task in tasks:
        if task not in completed_tasks:
            last_task_to_run = task
            break

    if last_task_to_run:
        completed_tasks.append(last_task_to_run)
        result = state.get("current_task_result", "Task completed.")
        message = ("ai", f"Task '{last_task_to_run}' completed: {result}")
        return {"completed_tasks": completed_tasks, "messages": [message]}
    return {}

def router(state: AgentState):
    tasks = state.get("tasks", [])
    completed_tasks = state.get("completed_tasks", [])
    for task in tasks:
        if task not in completed_tasks:
            if task in agent_map:
                print(f"---ROUTING TO {task}---")
                return task

    print("---ROUTING TO END---")
    return "end"

# 4. Construct the graph with a checkpointer
memory = MemorySaver()
workflow = StateGraph(AgentState)

workflow.add_node("router", router)
workflow.add_node("update_state", update_completed_tasks)

for task_name, agent_function in agent_map.items():
    workflow.add_node(task_name, agent_function)
    workflow.add_edge(task_name, "update_state")

workflow.add_edge("update_state", "router")
workflow.set_entry_point("router")
workflow.add_conditional_edges("router", lambda x: x, {**{k: k for k in agent_map.keys()}, "end": END})

app_graph = workflow.compile(checkpointer=memory)

# 5. Define functions to be called by the API
async def start_move_journey_async(workflow_id: str, move_request: MoveRequest):
    """Runs the graph in the background."""
    config = {"configurable": {"thread_id": workflow_id}}
    initial_state = AgentState(
        user_id=move_request.user_id,
        tasks=move_request.tasks,
        completed_tasks=[],
        messages=[("human", f"Start the move for user {move_request.user_id} with tasks: {', '.join(move_request.tasks)}")],
        current_task_result=""
    )

    print(f"---STARTING ASYNC WORKFLOW: {workflow_id}---")
    await app_graph.ainvoke(initial_state, config=config)
    print(f"---COMPLETED ASYNC WORKFLOW: {workflow_id}---")


def get_workflow_state(workflow_id: str):
    """Retrieves the current state of a workflow."""
    config = {"configurable": {"thread_id": workflow_id}}
    state = app_graph.get_state(config)
    return state
