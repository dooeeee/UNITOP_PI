import serial
import time
import adafruit_fingerprint

# 1. 라즈베리파이의 시리얼 통신 길 열어주기 (우리가 아까 raspi-config로 연 그 길입니다)
# R503 Pro의 기본 통신 속도는 57600 입니다.
uart = serial.Serial("/dev/serial0", baudrate=57600, timeout=1)
#uart = serial.Serial("/dev/ttyAMA0", baudrate=57600, timeout=1)

# 2. 지문 센서 객체 생성
finger = adafruit_fingerprint.Adafruit_Fingerprint(uart)

print("지문 센서 연결을 시도합니다...")

# 3. 센서가 내 말을 잘 듣고 있는지 확인
if finger.read_sysparam() != adafruit_fingerprint.OK:
    print("🚨 센서를 찾을 수 없습니다. 노란색(TX), 초록색(RX) 선이 잘 꽂혔는지 확인해 주세요!")
else:
    print("✅ 센서를 성공적으로 찾았습니다!")
    print(f"이 센서는 최대 {finger.library_size}명의 지문을 저장할 수 있습니다.")
    
    # 4. LED 켜기 테스트 (R503 Pro 모델의 링 LED를 제어합니다)
    # color: 1=빨강, 2=파랑, 3=보라
    # mode: 3=상시 켜짐, 4=꺼짐
    print("파란색 LED를 켭니다! 💡")
    finger.set_led(color=2, mode=3, speed=0x01, cycles=0)
    
    # 3초 동안 불빛 유지
    time.sleep(3)
    
    print("LED를 끕니다.")
    finger.set_led(color=2, mode=4, speed=0x01, cycles=0)
    
    print("테스트 완료! 센서가 완벽하게 작동합니다!")