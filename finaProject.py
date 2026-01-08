#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import logging
import threading
from dotenv import load_dotenv
import google.generativeai as genai
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage
from gpiozero import LED
import adafruit_dht
import board

# 1. 環境與 API 初始化
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-3-flash-preview')

# LINE Bot 設定
line_bot_api = LineBotApi(os.getenv("LINE_CHANNEL_ACCESS_TOKEN"))
handler = WebhookHandler(os.getenv("LINE_CHANNEL_SECRET"))

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# 2. 硬體初始化
dht_led = LED(20)    # 藍色 LED：模擬除濕機
line_led = LED(18)   # 紅色 LED：模擬電燈
ac_led = LED(16)     # 綠色 LED：模擬冷暖氣
dht_device = adafruit_dht.DHT22(board.D23)

# 3. 全域變數
latest_humidity = None
latest_temperature = None
manual_mode_dht = False  # 除濕機手動標記
manual_mode_ac = False   # 冷暖氣手動標記

# ------------------ 背景監控邏輯 ------------------ #

def auto_home_control():
    global latest_humidity, latest_temperature, manual_mode_dht, manual_mode_ac
    print("啟動智慧監控執行緒...")
    while True:
        try:
            h = dht_device.humidity
            t = dht_device.temperature
            
            if h is not None and t is not None:
                latest_humidity = h
                latest_temperature = t
                
                # --- 自動除濕邏輯 ---
                if not manual_mode_dht:
                    if h > 50:
                        dht_led.on()
                    else:
                        dht_led.off()
                
                # --- 自動冷暖氣邏輯 (非手動時) ---
                # 設定：溫度 > 28°C 或 < 18°C 自動開啟冷暖氣模擬燈
                if not manual_mode_ac:
                    if t > 28 or t < 18:
                        ac_led.on()
                    else:
                        ac_led.off()
                
                # 安全自動復原：若數值回到極安全範圍，強制解除手動模式
                if h < 40: manual_mode_dht = False
                if 20 <= t <= 26: manual_mode_ac = False
            
        except RuntimeError:
            pass
        except Exception as e:
            logging.error(f"監控異常: {e}")
            
        time.sleep(10)

monitor_thread = threading.Thread(target=auto_home_control, daemon=True)
monitor_thread.start()

# ------------------ LINE Webhook ------------------ #

@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return "OK"

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_text = event.message.text.strip()
    reply = process_with_smart_ai(user_text)
    line_bot_api.reply_message(event.reply_token, TextSendMessage(text=reply))

# ------------------ AI 核心判斷 ------------------ #

def process_with_smart_ai(user_text):
    global latest_humidity, latest_temperature, manual_mode_dht, manual_mode_ac
    
    h_str = f"{latest_humidity:.1f}%" if latest_humidity else "讀取中"
    t_str = f"{latest_temperature:.1f}°C" if latest_temperature else "讀取中"
    
    try:
        prompt = (
            f"你是一個全能智慧管家。目前狀況：溫度 {t_str}, 濕度 {h_str}。\n"
            f"電燈：{'亮' if line_led.is_lit else '滅'} | "
            f"除濕機：{'開' if dht_led.is_lit else '關'} | "
            f"冷暖氣：{'開' if ac_led.is_lit else '關'}\n"
            f"用戶說：『{user_text}』\n\n"
            "請根據語意回覆並執行指令（回覆需含關鍵字）：\n"
            "1. 電燈控制：回覆『開燈』或『關燈』。\n"
            "2. 除濕機控制：回覆『手動開除濕』或『手動關除濕』。\n"
            "3. 冷暖氣控制：回覆『手動開冷氣』或『手動關冷氣』。\n"
            "4. 恢復自動：回覆『全部恢復自動』。\n"
            "5. 綜合建議：若用戶說熱、冷、悶、潮濕，請根據數值主動建議並執行控制。\n"
            "回覆語氣請親切。"
        )
        
        response = model.generate_content(prompt)
        ai_response = response.text.strip()

        # 硬體聯動邏輯
        if "開燈" in ai_response: line_led.on()
        elif "關燈" in ai_response: line_led.off()
        
        if "手動開除濕" in ai_response:
            manual_mode_dht = True
            dht_led.on()
        elif "手動關除濕" in ai_response:
            manual_mode_dht = True
            dht_led.off()
            
        if "手動開冷氣" in ai_response:
            manual_mode_ac = True
            ac_led.on()
        elif "手動關冷氣" in ai_response:
            manual_mode_ac = True
            ac_led.off()
            
        if "全部恢復自動" in ai_response:
            manual_mode_dht = False
            manual_mode_ac = False

        return ai_response

    except Exception as e:
        return f"🤖 AI 連線異常，請稍後 {t_str}。"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))