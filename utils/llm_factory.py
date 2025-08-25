# -*- coding: utf-8 -*-
"""
LLM工厂模块
负责根据配置创建合适的LLM实例
"""
import sys
import os
from typing import Union, Dict, Any

# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

# 导入配置管理
from config.llm_config import LLMConfig

# 导入自定义API实现
from .apiLLM import ApiLLM

# 导入OpenAI适配器
from .openai_adapter import OpenAIAdapter, create_openai_adapter


class LLMFactory:
    """
    LLM实例工厂类
    根据配置创建合适的LLM实例
    """
    
    # 缓存已创建的实例
    _instances = {}
    
    @staticmethod
    def get_instance(model_name: str) -> Union[ApiLLM, OpenAIAdapter]:
        """
        获取LLM实例
        
        Args:
            model_name: 模型名称 ('gpt-4o', 'ds-v3', 'qwen', '智谱glm')
            
        Returns:
            Union[ApiLLM, OpenAIAdapter]: LLM实例
            
        Raises:
            ValueError: 不支持的模型或配置错误
        """
        # 生成缓存键
        adapter_type = LLMConfig.get_adapter_type()
        cache_key = f"{adapter_type}:{model_name}"
        
        # 检查缓存
        if cache_key in LLMFactory._instances:
            return LLMFactory._instances[cache_key]
        
        # 创建新实例
        if adapter_type == 'openai':
            instance = LLMFactory._create_openai_instance(model_name)
        else:
            instance = LLMFactory._create_company_instance(model_name)
        
        # 缓存实例
        LLMFactory._instances[cache_key] = instance
        return instance
    
    @staticmethod
    def _create_openai_instance(model_name: str) -> OpenAIAdapter:
        """
        创建OpenAI适配器实例
        
        Args:
            model_name: 模型名称
            
        Returns:
            OpenAIAdapter: OpenAI适配器实例
        """
        # 验证配置
        if not LLMConfig.validate_openai_config():
            raise ValueError(
                "OpenAI configuration is invalid. "
                "Please set OPENAI_API_KEY environment variable."
            )
        
        # 获取配置
        openai_config = LLMConfig.get_openai_config()
        model_mapping = LLMConfig.get_model_mapping('openai')
        model_defaults = LLMConfig.get_model_defaults(model_name)
        
        # 检查模型是否支持
        if model_name not in model_mapping:
            supported_models = list(model_mapping.keys())
            raise ValueError(
                f"Unsupported model '{model_name}' for OpenAI adapter. "
                f"Supported models: {supported_models}"
            )
        
        # 获取实际的OpenAI模型名称
        actual_model = model_mapping[model_name]
        
        # 合并配置
        config = {
            'api_key': openai_config['api_key'],
            'base_url': openai_config['base_url'],
            'organization': openai_config['organization'],
            'project': openai_config['project'],
            'temperature': model_defaults.get('temperature', 0.7)
        }
        
        return create_openai_adapter(actual_model, config)
    
    @staticmethod
    def _create_company_instance(model_name: str) -> ApiLLM:
        """
        创建内部API实例
        
        Args:
            model_name: 模型名称
            
        Returns:
            ApiLLM: 公司API实例
        """
        # 导入现有的工厂函数
        try:
            from .apiLLM import v3_llm, gpt4o_llm, qwen_llm, glm_llm
        except ImportError as e:
            raise ImportError(
                f"Failed to import company LLM functions: {e}. "
                "This might be expected in open-source version."
            )
        
        # 根据模型名称创建实例
        if model_name == "gpt-4o":
            return gpt4o_llm()
        elif model_name == "qwen":
            return qwen_llm()
        elif model_name == "ds-v3":
            return v3_llm()
        elif model_name == "智谱glm":
            return glm_llm()
        else:
            supported_models = ['gpt-4o', 'qwen', 'ds-v3', '智谱glm']
            raise ValueError(
                f"Unsupported model '{model_name}' for company adapter. "
                f"Supported models: {supported_models}"
            )
    
    @staticmethod
    def clear_cache():
        """清空实例缓存"""
        LLMFactory._instances.clear()
    
    @staticmethod
    def get_supported_models() -> list:
        """
        获取当前配置下支持的模型列表
        
        Returns:
            list: 支持的模型列表
        """
        adapter_type = LLMConfig.get_adapter_type()
        return LLMConfig.get_supported_models(adapter_type)
    
    @staticmethod
    def get_current_adapter_type() -> str:
        """
        获取当前适配器类型
        
        Returns:
            str: 适配器类型
        """
        return LLMConfig.get_adapter_type()


# 便捷函数
def create_llm(model_name: str) -> Union[ApiLLM, OpenAIAdapter]:
    """
    创建LLM实例的便捷函数
    
    Args:
        model_name: 模型名称
        
    Returns:
        Union[ApiLLM, OpenAIAdapter]: LLM实例
    """
    return LLMFactory.get_instance(model_name)


def get_available_models() -> list:
    """
    获取可用模型列表的便捷函数
    
    Returns:
        list: 可用模型列表
    """
    return LLMFactory.get_supported_models()


if __name__ == '__main__':
    # 测试代码
    print("当前适配器类型:", LLMFactory.get_current_adapter_type())
    print("支持的模型:", LLMFactory.get_supported_models())
    
    try:
        # 测试创建实例
        llm = LLMFactory.get_instance('gpt-4o')
        print(f"成功创建LLM实例: {type(llm).__name__}")
        
        # 测试调用
        messages = [{"role": "user", "content": "Hello"}]
        response = llm(messages)
        print("测试调用成功")
        
    except Exception as e:
        print(f"测试失败: {e}")
