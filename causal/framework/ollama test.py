# 61a6d6b19c4847b28858ab1ff178cb24.GzAMkSi2B3TI9-TWqWxa34-7
import os
from ollama import Client

# 设置 API Key（推荐使用环境变量）
api_key = "61a6d6b19c4847b28858ab1ff178cb24.GzAMkSi2B3TI9-TWqWxa34-7"

# 创建客户端，指向云端服务
client = Client(
    host="https://ollama.com",
    headers={'Authorization': f'Bearer {api_key}'}
)

# 非流式聊天
response = client.chat(
    model='qwen2:7b',  # 云端模型示例
    messages=[{'role': 'user', 'content': '请介绍一下自己'}]
)
print(response['message']['content'])

# 流式输出
for chunk in client.chat(
    model='qwen2:7b',
    messages=[{'role': 'user', 'content': '写一首短诗'}],
    stream=True
):
    print(chunk['message']['content'], end='', flush=True)