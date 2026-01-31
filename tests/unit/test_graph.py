import pytest
from skill_agent.graph import create_skill_learning_graph

def test_graph_compilation():
    """Test that the graph compiles without errors."""
    try:
        graph = create_skill_learning_graph()
        assert graph is not None
    except Exception as e:
        pytest.fail(f"Graph compilation failed: {e}")
