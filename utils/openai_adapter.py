# -*- coding: utf-8 -*-
"""
OpenAI适配器
实现与现有ApiLLM类相同的接口，支持OpenAI标准API
"""
import time
from typing import Optional, List, Dict, Any
from tenacity import retry, wait_random_exponential, stop_after_attempt

# 导入现有的数据模型
from .apiLLM import (
    FunctionCallResponse, 
    ChatMessage, 
    ChatCompletionResponseChoice, 
    ChatCompletionResponse
)

# 检查OpenAI是否可用
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class OpenAIAdapter:
    """
    OpenAI标准接口适配器
    实现与ApiLLM相同的接口，支持所有OpenAI兼容的服务
    """
    
    def __init__(self, 
                 model: str,
                 temperature: float,
                 api_key: str,
                 base_url: str = "https://api.openai.com/v1",
                 organization: Optional[str] = None,
                 project: Optional[str] = None):
        """
        初始化OpenAI适配器
        
        Args:
            model: 模型名称
            temperature: 温度参数
            api_key: API密钥
            base_url: API基础URL
            organization: 组织ID（可选）
            project: 项目ID（可选）
        """
        if not OPENAI_AVAILABLE:
            raise ImportError(
                "OpenAI package not installed. "
                "Please install it with: pip install openai>=1.0.0"
            )
        
        if not api_key or api_key.strip() == '':
            raise ValueError("OpenAI API key is required")
        
        # 初始化OpenAI客户端
        client_kwargs = {
            'api_key': api_key,
            'base_url': base_url
        }
        
        if organization:
            client_kwargs['organization'] = organization
        if project:
            client_kwargs['project'] = project
            
        self.client = openai.OpenAI(**client_kwargs)
        self.model = model
        self.temperature = float(temperature)
        self.base_url = base_url
    
    @retry(wait=wait_random_exponential(multiplier=1, max=40), stop=stop_after_attempt(3))
    def __call__(self, 
                 messages: List[Dict[str, str]], 
                 stream: bool = False, 
                 functions: Optional[List[Dict]] = None, 
                 temperature: Optional[float] = None) -> ChatCompletionResponse:
        """
        调用OpenAI API
        
        Args:
            messages: 消息列表
            stream: 是否流式输出（暂不支持）
            functions: 函数定义列表
            temperature: 温度参数
            
        Returns:
            ChatCompletionResponse: 统一格式的响应
        """
        start_time = time.time()
        
        try:
            # 准备请求参数
            kwargs = {
                'model': self.model,
                'messages': messages,
                'temperature': temperature if temperature is not None else self.temperature,
            }
            
            # 处理函数调用
            if functions:
                # 转换为OpenAI tools格式
                tools = []
                for func in functions:
                    if 'function' in func:
                        tools.append({
                            "type": "function",
                            "function": func['function']
                        })
                
                if tools:
                    kwargs['tools'] = tools
                    kwargs['tool_choice'] = "auto"
            
            # 调用OpenAI API
            response = self.client.chat.completions.create(**kwargs)
            
            # 转换响应格式
            return self._convert_response(response)
            
        except Exception as e:
            print(f"OpenAI API调用失败: {e}")
            # 返回错误响应，保持接口一致性
            return self._create_error_response(str(e))
        
        finally:
            duration = round(time.time() - start_time, 2)
            print(f"OpenAI {self.model} response duration: {duration}s")
    
    def _convert_response(self, response) -> ChatCompletionResponse:
        """
        将OpenAI响应转换为项目统一格式
        
        Args:
            response: OpenAI响应对象
            
        Returns:
            ChatCompletionResponse: 统一格式响应
        """
        choice = response.choices[0]
        message = choice.message
        
        # 处理函数调用
        function_call = None
        finish_reason = choice.finish_reason
        
        if message.tool_calls:
            # 取第一个工具调用
            tool_call = message.tool_calls[0]
            if tool_call.type == "function":
                function_call = FunctionCallResponse(
                    name=tool_call.function.name,
                    arguments=tool_call.function.arguments
                )
                finish_reason = "function_call"
        
        # 创建统一格式的消息
        unified_message = ChatMessage(
            role="assistant",
            content=message.content or "",
            reasoningContent="",  # OpenAI标准API没有reasoning内容
            function_call=function_call,
        )
        
        # 创建选择对象
        choice_data = ChatCompletionResponseChoice(
            index=0,
            message=unified_message,
            finish_reason=finish_reason,
        )
        
        return ChatCompletionResponse(choices=[choice_data])
    
    def _create_error_response(self, error_message: str) -> ChatCompletionResponse:
        """
        创建错误响应
        
        Args:
            error_message: 错误信息
            
        Returns:
            ChatCompletionResponse: 错误响应
        """
        error_msg = ChatMessage(
            role="assistant",
            content=f"Error: {error_message}",
            reasoningContent="",
            function_call=None,
        )
        
        error_choice = ChatCompletionResponseChoice(
            index=0,
            message=error_msg,
            finish_reason="stop",
        )
        
        return ChatCompletionResponse(choices=[error_choice])


def create_openai_adapter(model: str, config: Dict[str, Any]) -> OpenAIAdapter:
    """
    创建OpenAI适配器的便捷函数
    
    Args:
        model: 模型名称
        config: 配置字典
        
    Returns:
        OpenAIAdapter: 适配器实例
    """
    return OpenAIAdapter(
        model=model,
        temperature=config.get('temperature', 0.7),
        api_key=config['api_key'],
        base_url=config.get('base_url', 'https://api.openai.com/v1'),
        organization=config.get('organization'),
        project=config.get('project')
    )


if __name__ == '__main__':
    # 测试代码
    import os
    
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        adapter = OpenAIAdapter(
            model='gpt-3.5-turbo',
            temperature=0.7,
            api_key=api_key
        )
        
        messages = [{"role": "user", "content": "Hello, how are you?"}]
        response = adapter(messages)
        print("Response:", response.choices[0].message.content)
    else:
        print("请设置OPENAI_API_KEY环境变量进行测试")
