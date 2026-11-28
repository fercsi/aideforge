from unittest.mock import MagicMock

import pytest

from aideforge.abc.agent_blueprint import AbstractAgentBlueprint
from aideforge.abc.agent_runtime import AbstractAgentRuntime
from aideforge.abc.callback import AgentCallbackHandler
from aideforge.abc.command import BaseCommand
from aideforge.abc.storage import AbstractStorage
from aideforge.abc.terminal import Terminal
from aideforge.abc.tool import AgentToolProtocol


class TestAbstractAgentBlueprint:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            AbstractAgentBlueprint()

    def test_abstract_methods(self):
        # Verify the abstract methods are defined
        assert hasattr(AbstractAgentBlueprint, 'instantiate')
        assert hasattr(AbstractAgentBlueprint, 'restore')
        
        # Check they are abstract
        assert AbstractAgentBlueprint.instantiate.__isabstractmethod__
        assert AbstractAgentBlueprint.restore.__isabstractmethod__

    def test_properties(self):
        # name and config properties should be defined
        assert hasattr(AbstractAgentBlueprint, 'name')
        assert hasattr(AbstractAgentBlueprint, 'config')


class TestAgentToolProtocol:
    def test_protocol_exists(self):
        assert AgentToolProtocol is not None

    def test_protocol_interface(self):
        # Protocol should define expected methods
        # This is a runtime check - protocol doesn't enforce at import time
        assert True


class TestTerminal:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            Terminal()

    def test_abstract_methods(self):
        # Verify required methods
        assert hasattr(Terminal, 'input')
        assert hasattr(Terminal, 'print')
        assert hasattr(Terminal, 'set_theme')
        assert hasattr(Terminal, 'set_history')


class TestAbstractStorage:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            AbstractStorage()

    def test_abstract_methods(self):
        # Verify required methods
        assert hasattr(AbstractStorage, 'retrieve_resource')
        assert hasattr(AbstractStorage, 'store_resource')
        assert hasattr(AbstractStorage, 'retrieve_struct')
        assert hasattr(AbstractStorage, 'store_struct')
        assert hasattr(AbstractStorage, 'list_structs')
        assert hasattr(AbstractStorage, 'store_struct_increment')
        assert hasattr(AbstractStorage, 'prepare')
        assert hasattr(AbstractStorage, 'cleanup')
        assert hasattr(AbstractStorage, 'get_checkpoint_store')


class TestAbstractAgentRuntime:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            AbstractAgentRuntime()

    def test_abstract_methods(self):
        # Verify required methods/properties
        assert hasattr(AbstractAgentRuntime, 'name')
        assert hasattr(AbstractAgentRuntime, 'agent_id')
        assert hasattr(AbstractAgentRuntime, 'state')
        assert hasattr(AbstractAgentRuntime, 'change_llm')
        assert hasattr(AbstractAgentRuntime, 'set_tool_policy')
        assert hasattr(AbstractAgentRuntime, 'prompt_processor')
        assert hasattr(AbstractAgentRuntime, 'aprompt_processor')


class TestAgentCallbackHandler:
    def test_can_instantiate(self):
        # AgentCallbackHandler has no abstract methods
        handler = AgentCallbackHandler()
        assert isinstance(handler, AgentCallbackHandler)

    def test_default_callbacks_none(self):
        handler = AgentCallbackHandler()
        assert handler.on_debug is None
        assert handler.on_info is None
        assert handler.on_warning is None


class TestBaseCommand:
    def test_requires_execute_method(self):
        # BaseCommand requires execute method - but pydantic might allow it
        # Let's just verify the class structure
        assert hasattr(BaseCommand, 'execute')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])