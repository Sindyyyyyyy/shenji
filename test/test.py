import requests
import hmac
import hashlib
import base64
from datetime import datetime,timezone

def func_获取组件服务器的请求头(app_key:str,secret_key:str):
    # 设置当前时间（UTC）
    curl_date = datetime.now(timezone.utc).strftime('%a, %d %b %Y %T GMT')
    # 构造签名字符串
    date_str = f"x-date: {curl_date}"

    # 使用 HMAC-SHA256 签名
    signature = hmac.new(
        key=secret_key.encode('utf-8'),
        msg=date_str.encode('utf-8'),
        digestmod=hashlib.sha256
    ).digest()
    signature_base64 = base64.b64encode(signature).decode('utf-8')

    # 构造 Authorization 头
    curl_authorization = f'hmac username="{app_key}", algorithm="hmac-sha256", headers="x-date", signature="{signature_base64}"'
    headers = {
        "x-date": curl_date,
        "authorization": curl_authorization,
        "Content-Type": "application/json"
    }
    return headers


def func_调用组件(app_key:str,secret_key:str,component_code:str|list,payload:dict ):
    """
    传入参数, 返回组件调用结果

    app_key: app_key  示例: 10004000xxxxxxx1
    secret_key: secret_key  示例: 54b0bdb2f31d45xxxxxxxxxxba0dcb0
    component_code: 组件编码  示例: 313xxx
    payload: 请求体参数  示例: {"input": ["你好","你是谁"]}
    """

    # 设置请求参数
    url = "http://10.174.130.16:18000/ai-gateway/predict"

    # 构造请求参数
    params = {'componentCode': ','.join(component_code) if isinstance(component_code, list) else component_code}

    headers =  func_获取组件服务器的请求头(app_key,secret_key)
    # 构造请求体
    payload.update(params)

    # 发送请求
    r = requests.post(url, headers=headers, json=payload, verify=False,params=params)
    print(f'请求结果: {r.status_code} {r.text}')



## 功能调用
app_key = "1000400012100009"
secret_key = "c7aca3fbc4ea4a32a99022a1a08238ed"
component_code = '313005'
payload = {
    "model": "Qwen3_32B",
    "messages": [
        { "role": "system", "content": "You are a helpful assistant." },
        { "role": "user", "content": "你好" }
    ],
    "temperature":0.6,
    "top_p":0.95,
    "top_k":20,
    "max_tokens":32768,
}
func_调用组件(app_key,secret_key,component_code,payload)