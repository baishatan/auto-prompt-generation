import sys
import os
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
from utils.llm_factory import LLMFactory

def call_llm(prompt, model="gpt-4o"):
    """
    调用大模型API - PocketFlow统一接口

    Args:
        prompt: 提示词，str
        model: 模型名称 ('gpt-4o', 'ds-v3', 'qwen', '智谱glm')

    Returns:
        str: 模型返回的文本内容
    """
    try:
        # 使用工厂模式获取LLM实例
        llm = LLMFactory.get_instance(model)

        # 统一消息格式
        if isinstance(prompt, list):
            messages = prompt
        else:
            messages = [{"role": "user", "content": prompt}]

        # 调用LLM
        response = llm(messages=messages, stream=False)

        # 检查response是否为None
        if response is None:
            return "Error: No response received from LLM API"

        # 提取文本内容
        if hasattr(response, 'choices') and len(response.choices) > 0:
            return response.choices[0].message.content
        else:
            return "Error: Invalid response format from LLM API"

    except Exception as e:
        return f"Error: Failed to call LLM API - {str(e)}"

def main():
    # 测试LLM调用
    result = call_llm("你好，请介绍一下自己")
    print(result)

if __name__ == "__main__":
    main()