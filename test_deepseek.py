import os
from dotenv import load_dotenv
from openai import OpenAI

# 读取项目根目录下的 .env 文件
load_dotenv()

# 获取 API 配置
api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL")
model = os.getenv("DEEPSEEK_MODEL")

# 检查配置是否完整
if not api_key:
    raise ValueError("没有读取到 DEEPSEEK_API_KEY，请检查 .env 文件。")

if not base_url or not model:
    raise ValueError("API 地址或模型名称缺失，请检查 .env 文件。")

# 创建 DeepSeek 客户端
client = OpenAI(
    api_key=api_key,
    base_url=base_url,
    timeout=30.0
)

try:
    print("正在连接 DeepSeek API...")

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": "你好，请用一句话介绍你自己。"}
        ],
        stream=False,
        max_tokens=100
    )

    print("\nAPI 调用成功！")
    print("模型回复：")
    print(response.choices[0].message.content)

except Exception as e:
    print("\nAPI 调用失败：")
    print(type(e).__name__, str(e))
