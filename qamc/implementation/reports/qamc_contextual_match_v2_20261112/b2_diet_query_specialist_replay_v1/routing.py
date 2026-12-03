"""Select the full specialist on its existing dietary-improvement task predicate."""
from pathlib import Path
from runpy import run_path

diet_query = run_path(str(Path(__file__).resolve().parent.parent /
                          'diet_habit_action_expert_v1/diet_habit_policy.py'))['diet_query']

def respond(task, sources, *, specialist, compact):
    endpoint = specialist if diet_query(task['query']) else compact
    return endpoint(task, sources)
