import datetime
import os
import time
import openai
import backoff
# from tenacity import retry, wait_random_exponential, stop_after_attempt, retry_if_exception_type
# from openai import RateLimitError



API_KEY = ""
    
def print_now(return_flag=0):
    t_delta = datetime.timedelta(hours=9)
    JST = datetime.timezone(t_delta, 'JST')
    now = datetime.datetime.now(JST)
    now = now.strftime('%Y/%m/%d %H:%M:%S')
    if return_flag == 0:
        print(now)
    elif return_flag == 1:
        return now
    else:
        pass

@backoff.on_exception(backoff.expo, openai.error.RateLimitError, max_tries=8)
def completions_with_backoff(**kwargs):
    return openai.Completion.create(**kwargs)


# Sentence Generator (Decoder) for GPT-3 ...
def decoder_for_gpt3(args, input):
    
    # GPT-3 API allows each users execute the API within 60 times in a minute ...
    # time.sleep(1)
    time.sleep(args.api_time_interval)
    # 根据模型类型动态设置 API 密钥和端点
    if args.model =="MiniMax-M2.1"or"glm-5"or "deepseek-v3.2"or"qwen2-1.5b-instruct" or "qwen2-7b-instruct"or "Llama-3.1-8B-Instruct" or "qwen2.5-72b-instruct":
        # 使用 DashScope 的 OpenAI 兼容模式
        openai.api_key = os.getenv("DASHSCOPE_API_KEY")  # 从环境变量读取
        openai.api_base = "https://dashscope.aliyuncs.com/compatible-mode/v1"  # 旧版 openai 使用 api_base
        # 如果使用新版 openai (>=1.0)，可能需要设置 openai.base_url，请根据实际版本调整

        # 调用 ChatCompletion 接口（qwen 对话模型）
        response = openai.ChatCompletion.create(
            model=args.model,
            messages=[{"role": "user", "content": input}],
            temperature=getattr(args, 'temperature', 0.7),  # 若 args 无 temperature 属性，默认 0.7
            max_tokens=args.max_length,
        )
        # ChatCompletion 的返回格式与 Completion 不同
        return response["choices"][0]["message"]["content"]
    # https://beta.openai.com/account/api-keys
    # openai.api_key = os.getenv("OPENAI_API_KEY")
    openai.api_key = API_KEY
    #print(openai.api_key)
    
    # Specify engine ...
    # Instruct GPT3
    if args.model == "gpt3":
        engine = "text-ada-001"
    elif args.model == "gpt3-medium":
        engine = "text-babbage-001"
    elif args.model == "gpt3-large":
        engine = "text-curie-001"
    elif args.model == "gpt3-xl":
        engine = "text-davinci-002"
    else:
        raise ValueError("model is not properly defined ...")
        
    # response = openai.Completion.create(
    #   engine=engine,
    #   prompt=input,
    #   max_tokens=max_length,
    #   temperature=0,
    #   stop=None
    # )
    response = completions_with_backoff(
        model=engine,  # text-davinci-002  code-davinci-002
        prompt=input, 
        temperature=0, 
        max_tokens=args.max_length,
    )
    
    return response["choices"][0]["text"]

class Decoder():
    def __init__(self, args):
        print_now()
 
    def decode(self, args, input):
        response = decoder_for_gpt3(args, input)
        return response
