# LLM配置指南

本项目支持两种LLM连接方式：**自定义内部API** 和 **OpenAI兼容API**。通过简单的配置即可在两种方式间切换。

## 🏗️ 架构说明

```
应用层 (Nodes/Flow)
       ↓
统一接口层 (call_llm.py)  ← PocketFlow规范
       ↓
工厂层 (llm_factory.py)   ← 路由和适配
       ↓
实现层 (apiLLM.py + openai_adapter.py)  ← 具体实现
```

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置LLM连接

#### 方式一：环境变量配置

**使用OpenAI兼容API:**
```bash
export USE_OPENAI=true
export OPENAI_API_KEY=your-api-key-here
export OPENAI_BASE_URL=https://api.openai.com/v1  # 可选
```

**使用自定义API:**
```bash
export USE_OPENAI=false
# 或者不设置任何环境变量
```
下一步，在call_llm.py中，实现自定义的LLM接口

#### 方式二：.env文件配置

```bash
# 复制示例配置文件
cp .env.example .env

# 编辑.env文件
vim .env
```

## 🔧 详细配置

### OpenAI兼容服务配置

支持所有OpenAI兼容的API服务：

#### OpenAI官方
```bash
USE_OPENAI=true
OPENAI_API_KEY=sk-your-openai-key
OPENAI_BASE_URL=https://api.openai.com/v1
```

#### DeepSeek
```bash
USE_OPENAI=true
OPENAI_API_KEY=sk-your-deepseek-key
OPENAI_BASE_URL=https://api.deepseek.com/v1
```

#### 阿里云通义千问
```bash
USE_OPENAI=true
OPENAI_API_KEY=sk-your-dashscope-key
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

#### 智谱GLM
```bash
USE_OPENAI=true
OPENAI_API_KEY=your-zhipu-key
OPENAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

#### 本地部署
```bash
USE_OPENAI=true
OPENAI_API_KEY=local-key
OPENAI_BASE_URL=http://localhost:8000/v1
```

### 高级配置

```bash
# 组织ID (可选)
OPENAI_ORGANIZATION=org-your-organization-id

# 项目ID (可选)
OPENAI_PROJECT=proj-your-project-id
```

## 💻 使用示例

### 基本使用

```python
from utils.call_llm import call_llm

# 字符串提示
result = call_llm("你好，请介绍一下自己", model="gpt-4o")
print(result)

# 消息列表提示
messages = [
    {"role": "system", "content": "你是一个有用的助手。"},
    {"role": "user", "content": "请解释什么是人工智能。"}
]
result = call_llm(messages, model="ds-v3")
print(result)
```

### 在PocketFlow中使用

```python
from pocketflow import Node
from utils.call_llm import call_llm

class MyNode(Node):
    def prep(self, shared):
        return shared["user_input"]
    
    def exec(self, user_input):
        return call_llm(user_input, model="gpt-4o")
    
    def post(self, shared, prep_res, exec_res):
        shared["ai_response"] = exec_res
        return "default"
```

### 工厂模式直接使用

```python
from utils.llm_factory import LLMFactory

# 获取LLM实例
llm = LLMFactory.get_instance("gpt-4o")

# 直接调用
messages = [{"role": "user", "content": "Hello"}]
response = llm(messages)
print(response.choices[0].message.content)
```

## 🔍 故障排除

### 常见问题

1. **ImportError: OpenAI package not installed**
   ```bash
   pip install openai>=1.0.0
   ```

2. **ValueError: OpenAI API key is required**
   ```bash
   export OPENAI_API_KEY=your-key-here
   ```

3. **连接超时或网络错误**
   - 检查网络连接
   - 确认API基础URL是否正确
   - 尝试使用代理

### 调试模式

```python
from config.llm_config import get_current_config
import json

# 查看当前配置
config = get_current_config()
print(json.dumps(config, indent=2, ensure_ascii=False))
```

## 📚 API参考

### LLMFactory

- `get_instance(model_name: str)` - 获取LLM实例
- `get_supported_models()` - 获取支持的模型列表
- `get_current_adapter_type()` - 获取当前适配器类型
- `clear_cache()` - 清空实例缓存

### LLMConfig

- `get_adapter_type()` - 获取适配器类型
- `get_openai_config()` - 获取OpenAI配置
- `get_model_mapping(adapter_type)` - 获取模型映射
- `validate_openai_config()` - 验证OpenAI配置

---