import time
import serial
import adafruit_fingerprint

# 라즈베리파이 5의 시리얼 포트 설정
uart = serial.Serial("/dev/ttyUSB0", baudrate=57600, timeout=1)
finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)

def check_sensor():
    print("=== JM-101B 센서 체크 시작 ===")
    if finger.read_sysparam() != adafruit_fingerprint.OK:
        print("🚨 센서를 찾을 수 없습니다. TX/RX 선을 서로 바꿔보세요!")
        return False
    print("✅ 센서 연결 성공!")
    return True

if check_sensor():
    print("지문 센서에 손가락을 올려보세요...")
    while True:
        # 지문 이미지 가져오기 시도
        if finger.get_image() == adafruit_fingerprint.OK:
            print("🟢 지문 감지됨! 이미지를 분석합니다...")
            # 이미지를 특징점(Template)으로 변환 시도
            if finger.image_2_tz(1) == adafruit_fingerprint.OK:
                print("✨ 지문 읽기 성공! 센서가 완벽하게 작동합니다.")
                break
        time.sleep(0.5)