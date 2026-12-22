import time
from IDG_I2C_Bus import I2C_Bus
from adafruit_vl53l0x import VL53L0X
from apds9960 import APDS9960
from adafruit_tcs34725 import TCS34725
from motor import DualPWMMotor
from encoder import Encoder
from machine import Pin, ADC
from imu import IMU
import math
from ir_sensors import QTRRCSensors

from machine import Pin
from neopixel import NeoPixel

imu = IMU
imu.calibrate(1) 

def wert_aufzeichnen(wert):
    skaliert = int(wert / 50)
    return "[%4d] " % wert + (skaliert * "#")


def turn_degrees(deg: int)->None:
    deg *=-1
    start = imu.get_yaw()
    if deg <0:
        motorLeft.set_effort(0.5)
        motorRight.set_effort(-0.5)
    else:
        motorLeft.set_effort(-0.5)
        motorRight.set_effort(0.5)

    while abs(imu.get_yaw() - start) < abs(deg):
        time.sleep_ms(1)
    motorRight.brake()
    motorLeft.brake()
    print("drehung abgeschlossen")

### INITIALISIERUNG ###

# I2C Bus erstellen:
# i2c_bus = I2C_Bus.I2C_OBEN_LINKS()
# i2c_bus = I2C_Bus.I2C_OBEN_RECHTS()
i2c_bus = I2C_Bus.I2C_UNTEN_LINKS()
# i2c_bus = I2C_Bus.I2C_UNTEN_RECHTS()

# Sensor an den I2C Bus anschließen:
abstandssensor = VL53L0X(i2c_bus)


# Sensor konfigurieren:
abstandssensor.signal_rate_limit = 0.1
abstandssensor.start_continuous() # automatisch im Hintergrund messen



getriebe_uebersetzung = 298

motorRight = DualPWMMotor("MOTOR_L_IN_1", "MOTOR_L_IN_2")
encoderRight = Encoder(0, "MOTOR_L_ENCODER_A", "MOTOR_L_ENCODER_B", gear_ratio=getriebe_uebersetzung)
usedPowerRight = ADC(Pin(40, Pin.IN)) 

motorLeft = DualPWMMotor("MOTOR_R_IN_1", "MOTOR_R_IN_2", flip_dir=True)
encoderLeft = Encoder(1, "MOTOR_R_ENCODER_A", "MOTOR_R_ENCODER_B", flip_dir=True, gear_ratio=getriebe_uebersetzung)
usedPowerLeft = ADC(Pin(43, Pin.IN))


### HAUPTPROGRAMM ### 
try:
    print("Abstand lesen...")
    while True:
        # Sensor nach dem Wert fragen:
        abstand = abstandssensor.range
        # Wert in der Konsole ausgeben:
        print("Abstand [mm]:", wert_aufzeichnen(abstand))
        time.sleep(0.1)

        if abstand < 20: 
            motorLeft.set_effort (-0.5)
            motorRight.set_effort (-0.5)
            time.sleep(2.5)
            turn_degrees (-90)
            motorLeft.set_effort (-0.5)
            motorRight.set_effort (-0.5)
            time.sleep(2)
            turn_degrees (+90)
            motorLeft.set_effort (-0.5)
            motorRight.set_effort (-0.5)
            time.sleep(2)
            turn_degrees (+90)
            motorLeft.set_effort (-0.5)
            motorRight.set_effort (-0.5)
            time.sleep(2.5)
            turn_degrees (-90)

            



except KeyboardInterrupt:
    print("Abbruch.")

finally:
    # aufräumen
    abstandssensor.stop_continuous()
    print("Programm Ende.")

