# -*- coding: utf-8 -*-
"""
配置模块
"""

from .llm_config import LLMConfig, is_openai_mode, get_current_config

__all__ = ['LLMConfig', 'is_openai_mode', 'get_current_config']
