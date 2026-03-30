from gpiozero import DigitalInputDevice
import time

# 하얀색 선이 연결된 라즈베리파이 11번 핀(GPIO 17)을 읽어옵니다.
touch_pin = DigitalInputDevice(17)

print("=== 🩺 지문 센서 생존 확인 테스트 ===")
print("센서 유리에 손가락을 올렸다 떼보세요! (종료하려면 Ctrl+C)")

last_state = touch_pin.value

try:
    while True:
        current_state = touch_pin.value
        
        # 이전 상태와 다르면(손가락이 닿거나 떨어지면) 출력합니다.
        if current_state != last_state:
            if current_state == 1:
                print("🟢 터치 감지됨! 센서가 건강하게 살아있습니다! (전원 정상)")
            else:
                print("⚪ 손가락 떨어짐.")
            last_state = current_state
            
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n테스트를 종료합니다.")