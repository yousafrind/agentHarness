import pytest
from app.core.planner import Planner, TaskGraph, TaskNodeDef, TaskEdge


def test_topological_order_simple():
    """Nodes with no edges should return in insertion order."""
    graph = TaskGraph(
        nodes=[
            TaskNodeDef(id="a", title="A"),
            TaskNodeDef(id="b", title="B"),
        ],
        edges=[TaskEdge(from_="a", to="b")],
    )
    order = graph.topological_order()
    assert order.index("a") < order.index("b")


def test_cycle_detection():
    from graphlib import CycleError
    graph = TaskGraph(
        nodes=[
            TaskNodeDef(id="a", title="A"),
            TaskNodeDef(id="b", title="B"),
        ],
        edges=[
            TaskEdge(from_="a", to="b"),
            TaskEdge(from_="b", to="a"),
        ],
    )
    with pytest.raises(CycleError):
        graph.topological_order()


def test_parse_graph():
    planner = Planner()
    raw = {
        "nodes": [
            {"id": "t1", "title": "Task 1", "tool_name": "python_exec"},
            {"id": "t2", "title": "Task 2"},
        ],
        "edges": [{"from": "t1", "to": "t2"}],
    }
    graph = planner._parse_graph(raw)
    assert len(graph.nodes) == 2
    assert len(graph.edges) == 1
    assert graph.nodes[0].tool_name == "python_exec"
