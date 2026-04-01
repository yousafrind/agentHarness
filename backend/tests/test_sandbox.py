"""
Integration tests for the sandbox layer.
Requires the sandbox container to be running: docker compose up sandbox -d
Skip with: pytest -m "not integration"
"""
import pytest


@pytest.mark.integration
@pytest.mark.asyncio
async def test_sandbox_python_exec():
    """Run a simple Python snippet and check stdout."""
    from app.sandbox.client import SandboxSession
    from app.config import get_settings

    session = SandboxSession(base_url=get_settings().sandbox_host)
    result = await session.run_python("print('hello from sandbox')")
    await session.close()

    assert result["success"] is True
    assert "hello from sandbox" in result["output"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_sandbox_shell_exec():
    from app.sandbox.client import SandboxSession
    from app.config import get_settings

    session = SandboxSession(base_url=get_settings().sandbox_host)
    result = await session.run_shell("echo 'shell works'")
    await session.close()

    assert result["success"] is True
    assert "shell works" in result["output"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_sandbox_file_write_read():
    from app.sandbox.client import SandboxSession
    from app.config import get_settings

    session = SandboxSession(base_url=get_settings().sandbox_host)
    write_result = await session.write_file("/home/test_file.txt", "hello file")
    read_result = await session.read_file("/home/test_file.txt")
    await session.close()

    assert write_result["success"] is True
    assert read_result["success"] is True
    assert "hello file" in read_result["content"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_sandbox_node_exec():
    from app.sandbox.client import SandboxSession
    from app.config import get_settings

    session = SandboxSession(base_url=get_settings().sandbox_host)
    result = await session.run_node("console.log('node works')")
    await session.close()

    assert result["success"] is True
    assert "node works" in result["output"]
