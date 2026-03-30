import time
import serial
import adafruit_fingerprint
import mysql.connector

# --- [설정: 가상 서버 정보] ---
db_config = {
    'host': '211.37.173.114',
    'user': 'pi_user',
    'password': 'pi_password',
    'database': 'fingerprint_db'
}

# --- [설정: 지문 센서(USB-TTL)] ---
uart = serial.Serial("/dev/ttyUSB0", baudrate=57600, timeout=1)
finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)

def enroll_and_save():
    print("\n=== 🚛 지능형 지문 시동 시스템: 작업자 등록 ===")
    name = input("작업자 성함: ")
    dept = input("소속 부서: ")
    slot = int(input("등록할 지문 번호(1-100): "))
    company_id = 1  # 현재 '주식회사유니탑'의 고유 ID

    # 1. 지문 스캔 과정
    for img_count in range(1, 3):
        print(f"[{img_count}/2] 센서에 손가락을 올려주세요...", end="", flush=True)
        while True:
            i = finger.get_image()
            if i == adafruit_fingerprint.OK:
                print(" 확인!")
                break
            time.sleep(0.1)
        
        if finger.image_2_tz(img_count) != adafruit_fingerprint.OK:
            print(" 특징 추출 실패")
            return

        if img_count == 1:
            print("잠시 떼었다가 다시 올려주세요...")
            time.sleep(1)
            while finger.get_image() != adafruit_fingerprint.NOFINGER:
                pass

    # 2. 센서 내부에 지문 저장
    if finger.create_model() == adafruit_fingerprint.OK:
        if finger.store_model(slot) == adafruit_fingerprint.OK:
            print(f"✅ 센서 저장 성공 (슬롯: {slot})")
            
            # 3. 가상 서버 DB로 전송
            try:
                conn = mysql.connector.connect(**db_config)
                cursor = conn.cursor()
                # company_id를 포함하여 유저 정보 저장
                sql = "INSERT INTO users (name, finger_slot, department, company_id) VALUES (%s, %s, %s, %s)"
                cursor.execute(sql, (name, slot, dept, company_id))
                conn.commit()
                print(f"🌐 [서버 전송 완료] '{name}'님이 유니탑 소속으로 등록되었습니다.")
            except Exception as e:
                print(f"❌ 서버 전송 실패: {e}")
            finally:
                if 'conn' in locals() and conn.is_connected():
                    cursor.close()
                    conn.close()
        else:
            print("❌ 센서 저장 실패")
    else:
        print("❌ 지문 불일치 (다시 시도해 주세요)")

if __name__ == "__main__":
    enroll_and_save()