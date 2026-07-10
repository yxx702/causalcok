import openai

client = openai.OpenAI(
    api_key = "sk-poe-b5gnUTgvjjFO1OMenInLVrhjxNo30DvfVzvSB65yfY4",  # or os.getenv("POE_API_KEY")
    base_url = "https://api.poe.com/v1",
)

response = client.responses.create(
    model = "GPT-5.4-nano",
    input = "制定一份包含西兰花和豆腐的营养素食晚餐食谱"
)

print(response.output_text)