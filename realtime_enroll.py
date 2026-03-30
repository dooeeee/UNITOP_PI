import time
import serial
import adafruit_fingerprint
import mysql.connector

# --- [설정] ---
db_config = {
    'host': '211.37.173.114',
    'user': 'pi_user',
    'password': 'pi_password',
    'database': 'fingerprint_db'
}

uart = serial.Serial("/dev/ttyUSB0", baudrate=57600, timeout=1)
finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)

def check_for_reservation():
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        # 아직 지문이 등록되지 않은(is_registered=0) 가장 최근 예약자 1명 확인
        cursor.execute("SELECT * FROM users WHERE is_registered = 0 ORDER BY id DESC LIMIT 1")
        reservation = cursor.fetchone()
        conn.close()
        return reservation
    except Exception as e:
        print(f"DB 조회 에러: {e}")
        return None

def update_registration_status(user_id):
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_registered = 1 WHERE id = %s", (user_id,))
        conn.commit()
        conn.close()
        print("🌐 서버에 등록 완료 상태 전송 성공!")
    except Exception as e:
        print(f"상태 업데이트 에러: {e}")

print("📡 [실시간 대기 모드] 웹에서 등록 예약을 기다리는 중...")

while True:
    res = check_for_reservation()
    
    if res:
        print(f"\n✨ 새 등록 예약 발견: {res['name']} ({res['department']})")
        print(f"👉 {res['finger_slot']}번 슬롯에 등록을 시작합니다.")
        
        # 지문 등록 로직 시작 (이미 만든 enroll 로직 활용)
        success = False
        for img_count in range(1, 3):
            print(f"[{img_count}/2] 손가락을 올려주세요...", end="", flush=True)
            while True:
                if finger.get_image() == adafruit_fingerprint.OK:
                    print(" 확인!")
                    break
                time.sleep(0.1)
            
            if finger.image_2_tz(img_count) != adafruit_fingerprint.OK:
                print("추출 실패, 다시 시작하세요.")
                break
            
            if img_count == 1:
                print("잠시 떼었다가 다시...")
                time.sleep(1)
                while finger.get_image() != adafruit_fingerprint.NOFINGER: pass
            else: success = True

        if success and finger.create_model() == adafruit_fingerprint.OK:
            if finger.store_model(res['finger_slot']) == adafruit_fingerprint.OK:
                print(f"✅ 센서 저장 완료! 슬롯: {res['finger_slot']}")
                update_registration_status(res['id']) # 서버에 완료 보고
            else: print("❌ 센서 저장 실패")
        else: print("❌ 지문 등록 실패")
        
        print("\n다시 대기 상태로 돌아갑니다...")

    time.sleep(2) # 2초마다 예약 확인