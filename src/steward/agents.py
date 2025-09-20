from __future__ import annotations
from typing import Dict, Any

CREW_AVAILABLE = False
try:
    from crewai import Agent, Task, Crew
    CREW_AVAILABLE = True
except Exception:
    CREW_AVAILABLE = False

DEFAULT_WRITEUP_PROMPT = (
    "Analyze the repository and produce a clear technical writeup with sections: Architecture, Key Modules, Risks, TODOs."
)
DEFAULT_DIAGRAM_PROMPT = (
    "Generate a Mermaid diagram (sequence or component) capturing the system architecture and major data flows."
)
DEFAULT_EXAMPLES_PROMPT = (
    "Propose 2-3 focused code examples that demonstrate key usage patterns or best practices for this codebase."
)

def run_crewai_team(context: str, direction: str = "") -> Dict[str, Any]:
    if not CREW_AVAILABLE:
        return {"error": "CrewAI not installed. pip install -e .[crewai]"}
    strategist = Agent(name="Strategist", role="Backlog Strategist", goal="Plan high-impact improvements", backstory="Staff engineer.")
    writer = Agent(name="Writer", role="Technical Writer", goal="Produce clear docs", backstory="Writes excellent docs.")
    architect = Agent(name="Architect", role="System Architect", goal="Create accurate diagrams", backstory="Designs reliable systems.")
    tutor = Agent(name="Tutor", role="Developer Advocate", goal="Provide code examples", backstory="Teaches via code.")

    t1 = Task(description=f"{DEFAULT_WRITEUP_PROMPT}
Direction: {direction}
Context:
{context}", agent=writer)
    t2 = Task(description=f"{DEFAULT_DIAGRAM_PROMPT}
Context:
{context}", agent=architect)
    t3 = Task(description=f"{DEFAULT_EXAMPLES_PROMPT}
Context:
{context}", agent=tutor)

    crew = Crew(agents=[strategist, writer, architect, tutor], tasks=[t1, t2, t3])
    res = crew.kickoff()
    return {"result": str(res)}
