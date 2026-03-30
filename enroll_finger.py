import time
import serial
import adafruit_fingerprint
import mysql.connector # DB 연결용

# --- [1. 가상 서버 접속 정보] ---
db_config = {
    'host': '211.37.173.114',
    'user': 'pi_user',
    'password': 'pi_password', # 아까 SQL에서 설정한 비번
    'database': 'fingerprint_db'
}

# --- [2. 지문 센서 설정] ---
uart = serial.Serial("/dev/ttyUSB0", baudrate=57600, timeout=1)
finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)

def enroll_and_save():
    print("\n=== 🚛 지능형 지문 시동 시스템: 신규 등록 ===")
    name = input("작업자 성함: ")
    dept = input("소속 부서: ")
    slot = int(input("등록할 지문 번호(1-100): "))

    # 지문 등록 과정 (두 번 스캔)
    for img_count in range(1, 3):
        print(f"[{img_count}/2] 센서에 손가락을 올려주세요...", end="", flush=True)
        while True:
            i = finger.get_image()
            if i == adafruit_fingerprint.OK:
                print(" 확인!")
                break
            time.sleep(0.1)
        
        if finger.image_2_tz(img_count) != adafruit_fingerprint.OK:
            print("특징 추출 실패")
            return

        if img_count == 1:
            print("잠시 떼었다가...", end="", flush=True)
            time.sleep(1)
            while finger.get_image() != adafruit_fingerprint.NOFINGER:
                pass

    # 모델 생성 및 저장
    if finger.create_model() == adafruit_fingerprint.OK:
        if finger.store_model(slot) == adafruit_fingerprint.OK:
            print(f"✅ 센서 저장 완료 ({slot}번)")
            
            # --- 서버 DB 전송 ---
            try:
                conn = mysql.connector.connect(**db_config)
                cursor = conn.cursor()
                sql = "INSERT INTO users (name, finger_slot, department) VALUES (%s, %s, %s)"
                cursor.execute(sql, (name, slot, dept))
                conn.commit()
                print(f"🌐 가상 서버 전송 성공! ({name}님 정보가 서버에 꽂혔습니다.)")
            except Exception as e:
                print(f"❌ 서버 전송 실패: {e}")
            finally:
                if 'conn' in locals() and conn.is_connected():
                    cursor.close()
                    conn.close()
        else:
            print("센서 저장 실패")
    else:
        print("지문 불일치")

# 실행
enroll_and_save()