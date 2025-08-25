# -*- coding: utf-8 -*-
import sys
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, project_root)
import time
import json
import requests
from typing import Optional, Literal, List
from tenacity import retry, wait_random_exponential, stop_after_attempt
from pydantic import BaseModel

# OpenAi Compatible API
class FunctionCallResponse(BaseModel):
    name: Optional[str] = None
    arguments: Optional[str] = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system", "function"]
    content: str = None
    reasoningContent: str = None
    name: Optional[str] = None
    function_call: Optional[FunctionCallResponse] = None


class ChatCompletionResponseChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: Literal["stop", "length", "function_call"]


class ChatCompletionResponse(BaseModel):
    choices: List[ChatCompletionResponseChoice]


class ApiLLM:
    """ 自定义 API LLM 类，仅供参考"""
    def __call__(self, messages, stream=False, functions=None, temperature=None):
        return ChatCompletionResponse(choices=[ChatCompletionResponseChoice])

def v3_llm():
    v3_llm = ApiLLM( 
    )
    return v3_llm

def gpt4o_llm():
    gpt_llm = ApiLLM( 
    )
    return gpt_llm

def qwen_llm():
    qwen_llm = ApiLLM(
    )
    return qwen_llm

def qwen_llm_plus():
    qwen_llm_plus = ApiLLM(
    )
    return qwen_llm_plus

def glm_llm():
    glm_llm = ApiLLM(
    )
    return glm_llm

if __name__ == '__main__':
    llm = v3_llm()
    
    messages = [{"role": "user", "content": "你是谁？"}]
    response = llm(messages=messages, stream=False)
    print(response.choices[0].message.content)