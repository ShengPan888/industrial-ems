"""让离线测试独立于本机的 DeepSeek 密钥、知识库和运行记录。"""
import pytest

from industrial_ems.evidence import call_log
from industrial_ems.integration.llm import deepseek
from industrial_ems.integration.rag import importer, retriever
from industrial_ems.integration.storage import files, secrets


@pytest.fixture(autouse=True)
def offline_demo(monkeypatch, tmp_path):
    def block_request(*args, **kwargs):
        pytest.fail("离线测试尝试调用 DeepSeek，请为该测试提供模拟回答")

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(secrets, "密钥文件", tmp_path / "unused.key")
    monkeypatch.setattr(deepseek, "读密钥", lambda: "")
    monkeypatch.setattr(deepseek, "_发送", block_request)
    monkeypatch.setattr(call_log, "记录文件", tmp_path / "calls.jsonl")
    monkeypatch.setattr(files, "存放", tmp_path / "reports")
    monkeypatch.setattr(importer, "用户知识目录", tmp_path / "knowledge")
    retriever.库.cache_clear()
    yield
    retriever.库.cache_clear()
