import pytest
from unittest.mock import MagicMock
from AI.runtime.prompt_builder import PromptBuilder, PromptBuilderError

@pytest.fixture
def mocks():
    loader = MagicMock()
    # Mock file contents
    loader.load_agent.return_value = "System Role"
    loader.load_context.side_effect = lambda f: f"Content of {f}"
    loader.load_task.return_value = "Task details"
    loader.load_state.return_value = {"key": "val"}
    loader.read.return_value = "Objective"
    return loader

def test_build_success(mocks):
    builder = PromptBuilder(mocks)
    prompt = builder.build("architect")
    
    # Verify all sections exist
    required = ["# SYSTEM", "# PROJECT", "# ARCHITECTURE", "# CURRENT TASK", "# CURRENT STATE"]
    for r in required:
        assert r in prompt
    
    assert "System Role" in prompt
    mocks.write.assert_called_once()

def test_missing_file_exception(mocks):
    mocks.load_agent.side_effect = Exception("File Error")
    builder = PromptBuilder(mocks)
    with pytest.raises(PromptBuilderError):
        builder.build("architect")

def test_empty_context(mocks):
    mocks.load_context.return_value = ""
    builder = PromptBuilder(mocks)
    prompt = builder.build("architect")
    assert "# PROJECT" in prompt
    assert "Content of project.md" not in prompt # depending on implementation detail