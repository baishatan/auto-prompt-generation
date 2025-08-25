# -*- coding: utf-8 -*-
"""
LLM配置管理模块
负责读取和管理LLM相关配置
"""
import os
from typing import Dict, Optional

# 尝试加载.env文件
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # 如果没有python-dotenv，直接使用系统环境变量


class LLMConfig:
    """LLM配置管理类"""
    
    # 使用openai兼容模式模型映射配置
    OPENAI_MODEL_MAPPING = {
        'gpt-4o': 'gpt-4o',
        'ds-v3': 'gpt-4o',           # DeepSeek-V3 -> GPT-4o
        'qwen': 'gpt-3.5-turbo',     # 通义千问 -> GPT-3.5
        '智谱glm': 'gpt-3.5-turbo'    # 智谱GLM -> GPT-3.5
    }
    # 使用自定义模型映射配置
    COMPANY_MODEL_MAPPING = {
        'gpt-4o': 'gpt4o_llm',
        'ds-v3': 'v3_llm',
        'qwen': 'qwen_llm',
        '智谱glm': 'glm_llm'
    }
    
    # 模型默认参数
    MODEL_DEFAULTS = {
        'gpt-4o': {'temperature': 0.1},
        'ds-v3': {'temperature': 0.7},
        'qwen': {'temperature': 0.1},
        '智谱glm': {'temperature': 0.1}
    }
    
    @staticmethod
    def get_adapter_type() -> str:
        """
        获取适配器类型
        Returns:
            str: 'openai' 或 'company'
        """
        use_openai = os.getenv('USE_OPENAI', 'false').lower()
        return 'openai' if use_openai == 'true' else 'company'
    
    @staticmethod
    def get_openai_config() -> Dict[str, Optional[str]]:
        """
        获取OpenAI配置
        Returns:
            dict: OpenAI配置信息
        """
        return {
            'api_key': os.getenv('OPENAI_API_KEY'),
            'base_url': os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
            'organization': os.getenv('OPENAI_ORGANIZATION'),
            'project': os.getenv('OPENAI_PROJECT')
        }
    
    @staticmethod
    def get_model_mapping(adapter_type: str) -> Dict[str, str]:
        """
        获取模型映射关系
        Args:
            adapter_type: 适配器类型
        Returns:
            dict: 模型映射字典
        """
        if adapter_type == 'openai':
            return LLMConfig.OPENAI_MODEL_MAPPING.copy()
        else:
            return LLMConfig.COMPANY_MODEL_MAPPING.copy()
    
    @staticmethod
    def get_model_defaults(model_name: str) -> Dict[str, any]:
        """
        获取模型默认参数
        Args:
            model_name: 模型名称
        Returns:
            dict: 默认参数
        """
        return LLMConfig.MODEL_DEFAULTS.get(model_name, {'temperature': 0.7}).copy()
    
    @staticmethod
    def validate_openai_config() -> bool:
        """
        验证OpenAI配置是否完整
        Returns:
            bool: 配置是否有效
        """
        config = LLMConfig.get_openai_config()
        return config['api_key'] is not None and config['api_key'].strip() != ''
    
    @staticmethod
    def get_supported_models(adapter_type: str) -> list:
        """
        获取支持的模型列表
        Args:
            adapter_type: 适配器类型
        Returns:
            list: 支持的模型列表
        """
        mapping = LLMConfig.get_model_mapping(adapter_type)
        return list(mapping.keys())


# 便捷函数
def is_openai_mode() -> bool:
    """检查是否为OpenAI模式"""
    return LLMConfig.get_adapter_type() == 'openai'


def get_current_config() -> dict:
    """获取当前配置摘要"""
    adapter_type = LLMConfig.get_adapter_type()
    config = {
        'adapter_type': adapter_type,
        'supported_models': LLMConfig.get_supported_models(adapter_type)
    }
    
    if adapter_type == 'openai':
        openai_config = LLMConfig.get_openai_config()
        config['openai'] = {
            'base_url': openai_config['base_url'],
            'has_api_key': bool(openai_config['api_key']),
            'organization': openai_config['organization'],
            'project': openai_config['project']
        }
    
    return config


if __name__ == '__main__':
    # 测试配置
    print("当前配置:")
    import json
    print(json.dumps(get_current_config(), indent=2, ensure_ascii=False))
