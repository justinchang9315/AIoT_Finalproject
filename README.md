# AIoT_FinalProject

#硬體需求:Raspberry Pi 5、DHT22、LED 燈 x 3、麵包板、電阻、杜邦線

在Lunix系統底下開啟終端機創立一個workspace
在workspace底下使用 python -m venv venv --system-site-packages指令安裝虛擬環境安裝完成後再使用source venv/bin/activate來啟用虛擬機

接著使用pip install --upgrade pip指令將pip更新到最新版本
接著按照順序安裝幾個必要套件
1. pip install Flask adafruit-circuitpython-dht line-bot-sdk python-dotenv
2. pip install -r requirements.txt
3. pip list檢查是否有安裝完成
4. sudo apt update
5. sudo apt install snapd
6. sudo reboot完後系統會自動斷線為正常情況需要重新連線後不需重複上述步驟直接往步驟6
7. sudo snap install core

接著再workspace底下創建一個.env資料夾
#你的Gemnini API Key
GEMINI_API_KEY=你的Gemini_API金鑰

#LINE的 API存取權和token 
LINE_CHANNEL_ACCESS_TOKEN=你的LINE存取權
LINE_CHANNEL_SECRET=你的LINE秘密金鑰

註冊https://ngrok.com/
接著繼續按照順序在終端機底下以下指令
1. sudo snap install ngrok
2. ngrok config add-authtoken XXXXXX <-- 須改為自己LINE的authtoken 
3. ngrok http 5000
4. 執行python final.py
5. 在LINE Developers Console中開啟Verify並把 Enable 改成"Use webhook"
這樣就可以透過LINE對話框控制系統
