# This file makes the execution directory a Python package
from . import coordinator
from . import wake_word
from . import ai_research_agent
from . import browser_control

__all__ = ['coordinator', 'wake_word', 'ai_research_agent', 'browser_control']
