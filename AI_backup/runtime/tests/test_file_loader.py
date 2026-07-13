import pytest
import json
from pathlib import Path
from AI.runtime.file_loader import FileLoader, FileLoaderError

@pytest.fixture
def loader(tmp_path):
    return FileLoader(base_dir=tmp_path)

def test_read_write(loader, tmp_path):
    path = "test.txt"
    content = "Hello, World! 🚀"
    loader.write(path, content)
    assert loader.read(path) == content

def test_read_missing_file(loader):
    with pytest.raises(FileLoaderError, match="not found"):
        loader.read("non_existent.txt")

def test_json_operations(loader):
    path = "data.json"
    data = {"key": "value", "nested": [1, 2, 3]}
    loader.write_json(path, data)
    assert loader.read_json(path) == data

def test_invalid_json(loader, tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid: json}")
    with pytest.raises(FileLoaderError, match="syntax violation"):
        loader.read_json(path)

def test_nested_directories(loader):
    path = "a/b/c/test.txt"
    loader.write(path, "content")
    assert loader.read(path) == "content"

def test_utf8_integrity(loader):
    path = "utf8.txt"
    content = "你好世界 - 🌍"
    loader.write(path, content)
    assert loader.read(path) == content

def test_load_agent(loader, tmp_path):
    (tmp_path / "AGENTS").mkdir()
    (tmp_path / "AGENTS" / "architect.md").write_text("content")
    assert loader.load_agent("architect") == "content"

def test_save_prompt(loader, tmp_path):
    loader.save_prompt("test prompt")
    assert (tmp_path / "runtime" / "generated_prompt.cache").exists()