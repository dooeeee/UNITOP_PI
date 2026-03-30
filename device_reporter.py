import time
import requests

# --- [설정] ---
SERVER_URL = "http://211.37.173.114:5000/report_status"
DEVICE_SERIAL = "UNITOP-RP5-001" # 이 이름이 웹에 뜹니다.

def report():
    print(f"🚀 장비 시동 완료! 시리얼: {DEVICE_SERIAL}")
    while True:
        try:
            data = {"serial": DEVICE_SERIAL, "status": "ONLINE"}
            response = requests.post(SERVER_URL, json=data, timeout=5)
            if response.status_code == 200:
                print("📡 서버에 생존 신호 전송 중...")
        except Exception as e:
            print(f"❌ 연결 실패: 서버가 꺼져있을 수 있습니다.")
        
        time.sleep(10) # 10초마다 보고

if __name__ == "__main__":
    report()
