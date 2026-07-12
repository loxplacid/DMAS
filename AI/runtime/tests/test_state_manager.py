import pytest
from unittest.mock import MagicMock
from AI.runtime.state_manager import StateManager, StateMachineError, InvalidTransitionError

@pytest.fixture
def mock_loader():
    loader = MagicMock()
    # Mocking transitions.md for validation
    loader.read.return_value = "## IDLE:\n- ACTIVE\n## ACTIVE:\n- IDLE"
    # Mocking initial state.json
    loader.load_state.return_value = {"current_state": "IDLE", "owner": "DEV", "task_id": "T1"}
    return loader

@pytest.fixture
def sm(mock_loader):
    return StateManager(mock_loader)

def test_current_state(sm):
    assert sm.current_state() == "IDLE"

def test_valid_transition(sm):
    sm.move_to("ACTIVE")
    assert sm.current_state() == "ACTIVE"

def test_invalid_transition(sm):
    with pytest.raises(InvalidTransitionError):
        sm.move_to("NONEXISTENT")

def test_missing_state_file(mock_loader):
    mock_loader.load_state.side_effect = Exception("File missing")
    with pytest.raises(StateMachineError):
        StateManager(mock_loader)

def test_corrupted_json(mock_loader, sm):
    mock_loader.load_state.side_effect = Exception("Invalid JSON")
    with pytest.raises(StateMachineError):
        sm.load()

def test_getters(sm):
    assert sm.owner() == "DEV"
    assert sm.task_id() == "T1"