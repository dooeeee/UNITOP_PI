import time
import threading
import requests
import serial
import adafruit_fingerprint
import mysql.connector
from gpiozero import LED

# --- [1. 기본 설정] ---
SERVER_URL = "http://211.37.173.114:5000"
DEVICE_SERIAL = "UNITOP-RP5-001"
DB_CONFIG = {
    'host': '211.37.173.114',
    'user': 'pi_user',
    'password': 'pi_password',
    'database': 'fingerprint_db',
    'connect_timeout': 10
}

# LED 핀 설정 (요청에 따른 색상 반전 적용)
red_led = LED(27)    # OFF일 때 켜짐 (정지 신호)
green_led = LED(17)  # ON일 때 켜짐 (가동 신호)

sensor_lock = threading.Lock()

# --- [2. 지문 센서 연결] ---
try:
    uart = serial.Serial("/dev/ttyUSB0", baudrate=57600, timeout=1)
    finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)
    print("✅ [시스템] UNITOP 통합 제어 시스템 가동")
except Exception as e:
    print(f"❌ [오류] 센서 연결 실패: {e}")

# --- [3. DB 유틸리티 함수] ---
def db_query(sql, params=None):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        res = cursor.fetchall() if "SELECT" in sql.upper() else None
        conn.commit()
        conn.close()
        return res
    except Exception as e:
        print(f"⚠️ [DB 오류] {e}")
        return None

# --- [4. LED 상태 업데이트 스레드 (색상 반전 적용)] ---
def led_status_monitor():
    """서버 상태에 따라 LED 변경 (ON=초록, OFF=빨강)"""
    while True:
        try:
            device = db_query("SELECT current_status FROM devices WHERE device_name=%s", (DEVICE_SERIAL,))
            if device:
                status = device[0]['current_status']
                if status == 'ON':
                    green_led.on()  # 가동 중 = 초록불
                    red_led.off()
                else:
                    green_led.off()
                    red_led.on()   # 정지 중 = 빨간불
        except:
            pass
        time.sleep(0.5)

# --- [5. 지문 인증 루프 (SQL 파라미터 오류 수정본)] ---
def auth_loop():
    print("🔓 [인증 모드] 상시 대기 중...")
    while True:
        with sensor_lock:
            try:
                if finger.get_image() == adafruit_fingerprint.OK:
                    if finger.image_2_tz(1) == adafruit_fingerprint.OK:
                        if finger.finger_search() == adafruit_fingerprint.OK:
                            print(f"🎯 [인식성공] 슬롯: {finger.finger_id} / 신뢰도: {finger.confidence}")
                            handle_toggle(finger.finger_id)
                            time.sleep(2)
                        else:
                            print("❌ [미등록] 등록되지 않은 지문입니다.")
            except Exception as e:
                pass
        time.sleep(0.05)

def handle_toggle(slot_id):
    """SQL 파라미터 매칭 오류 수정 완료"""
    # %s가 5개이므로 파라미터 튜플도 5개를 전달해야 합니다.
    user = db_query("""
        SELECT id, name, is_admin FROM users 
        WHERE slot1=%s OR slot2=%s OR slot3=%s OR slot4=%s OR slot5=%s
    """, (slot_id, slot_id, slot_id, slot_id, slot_id))
    
    device = db_query("SELECT id, current_status, last_user_id FROM devices WHERE device_name=%s", (DEVICE_SERIAL,))
    
    if user and device:
        u, d = user[0], device[0]
        if d['current_status'] == 'OFF':
            db_query("UPDATE devices SET current_status='ON', last_user_id=%s WHERE id=%s", (u['id'], d['id']))
            db_query("INSERT INTO usage_logs (device_id, user_id, action) VALUES (%s, %s, 'ON')", (d['id'], u['id']))
            print(f"🚀 {u['name']}님 가동 시작 (ON)")
        else:
            if u['is_admin'] == 1 or d['last_user_id'] == u['id']:
                db_query("UPDATE devices SET current_status='OFF', last_user_id=NULL WHERE id=%s", (d['id'],))
                db_query("INSERT INTO usage_logs (device_id, user_id, action) VALUES (%s, %s, 'OFF')", (d['id'], u['id']))
                print(f"🛑 {u['name']}님 가동 정지 (OFF)")
            else:
                print(f"⚠️ {u['name']}님은 정지 권한이 없습니다.")
    else:
        print(f"⚠️ [매칭실패] 슬롯 {slot_id}번 지문은 DB에 등록 정보가 없습니다.")

# --- [6. 지문 등록/초기화 매니저 (기능 유지)] ---
def enroll_manager():
    while True:
        users = db_query("SELECT * FROM users WHERE msg != '' ORDER BY id DESC")
        if users:
            for user in users:
                if user['msg'] == 'RESET_ALL':
                    with sensor_lock:
                        print("🚿 [초기화] 센서 메모리 초기화 중...")
                        finger.empty_library()
                        db_query("UPDATE users SET msg='' WHERE id=%s", (user['id'],))
                    break
                elif user['is_registered'] < 5 and (user['is_adding'] == 1 or user['is_registered'] == 0):
                    with sensor_lock:
                        run_enroll(user)
                    break
        time.sleep(2)

def run_enroll(user):
    count = user['is_registered']
    slot = 1
    for i in range(1, 1000):
        if finger.load_model(i) != adafruit_fingerprint.OK:
            slot = i
            break
            
    db_query("UPDATE users SET msg=%s WHERE id=%s", (f"({count+1}/5) 지문을 대주세요", user['id']))
    for i in range(1, 3):
        while True:
            if finger.get_image() == adafruit_fingerprint.OK: break
            time.sleep(0.1)
        if finger.image_2_tz(i) != adafruit_fingerprint.OK: return
        if i == 1:
            db_query("UPDATE users SET msg='✋ 떼었다가 다시 올려주세요' WHERE id=%s", (user['id'],))
            time.sleep(1.5)
            while finger.get_image() != adafruit_fingerprint.NOFINGER: pass

    if finger.create_model() == adafruit_fingerprint.OK:
        if finger.store_model(slot) == adafruit_fingerprint.OK:
            slot_field = f"slot{count+1}"
            db_query(f"UPDATE users SET {slot_field}=%s, is_registered=is_registered+1, is_adding=0, msg='' WHERE id=%s", (slot, user['id']))
            print(f"✅ {user['name']}님 {count+1}번째 등록 성공 (슬롯 {slot})")

# --- [7. 상태 보고 리포터] ---
def reporter():
    while True:
        try:
            requests.post(f"{SERVER_URL}/report_status", 
                          json={"serial": DEVICE_SERIAL, "pw": "7788", "status": "ONLINE"}, timeout=5)
        except: pass
        time.sleep(10)

# --- [8. 메인 실행] ---
if __name__ == "__main__":
    threading.Thread(target=reporter, daemon=True).start()
    threading.Thread(target=enroll_manager, daemon=True).start()
    threading.Thread(target=auth_loop, daemon=True).start()
    threading.Thread(target=led_status_monitor, daemon=True).start()
    
    print("🚀 모든 모듈이 정상 가동되었습니다.")
    while True: time.sleep(1)
