from apds9960 import APDS9960
from IDG_I2C_Bus import I2C_Bus
from adafruit_tcs34725 import TCS34725
import time
from motor import DualPWMMotor
from encoder import Encoder
from machine import Pin, ADC
from imu import IMU
import math
from ir_sensors import QTRRCSensors
from output import *

from machine import Pin
from neopixel import NeoPixel



def is_black(value: int):
    return value < 250
def get_clear(sensor: TCS34725):
    while not sensor._valid():
        time.sleep_ms(1)

    return sensor._read_u16(0x14)




GREEN = "\033[32m"
BLUE = "\033[34m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"

DRIVE_MULT = 0.7

print(f"{YELLOW}Initialisierung startet.{RESET}")
print(f"{YELLOW}Sensoren werden initialisiert.{RESET}")
liniensensoren = QTRRCSensors()
i2c_ro = I2C_Bus.I2C_OBEN_RECHTS()
i2c_lo = I2C_Bus.I2C_OBEN_LINKS()
farbsensor_r = TCS34725(i2c_ro)
farbsensor_l = TCS34725(i2c_lo)
farbsensor_r.integration_time = 10
farbsensor_l.integration_time = 10
farbsensor_r.gain = 4
farbsensor_l.gain = 4
farbsensor_r.active = True
farbsensor_l.active = True
print(f"{GREEN}Sensoren Initialisierung erfolgreich.{RESET}")


print(f"{YELLOW}Motoren werden initialisiert.{RESET}")
getriebe_uebersetzung = 298

motorRight = DualPWMMotor("MOTOR_L_IN_1", "MOTOR_L_IN_2")
encoderRight = Encoder(0, "MOTOR_L_ENCODER_A", "MOTOR_L_ENCODER_B", gear_ratio=getriebe_uebersetzung)
usedPowerRight = ADC(Pin(40, Pin.IN)) 

motorLeft = DualPWMMotor("MOTOR_R_IN_1", "MOTOR_R_IN_2", flip_dir=True)
encoderLeft = Encoder(1, "MOTOR_R_ENCODER_A", "MOTOR_R_ENCODER_B", flip_dir=True, gear_ratio=getriebe_uebersetzung)
usedPowerLeft = ADC(Pin(43, Pin.IN))
print(f"{GREEN}Sensoren Initialisierung erfolgreich.{RESET}")

lenkstärke = 0.0
links_schwarz = 0.0
rechts_schwarz = 0.0
try:
    while(True):
        start = time.time_ns()
        links_schwarz*=0.4
        rechts_schwarz*=0.4
        lenkstärke = 0.0
        helligkeiten = liniensensoren.read()

        fsr = farbsensor_r.color_raw[3]
        fsl = farbsensor_l.color_raw[3]
        # print(f"LINKS:{fsl}")
        # print(f"RECHTS:{fsr}")
        if fsl < 200:
            lenkstärke+=1
        if fsr < 200:
            lenkstärke-=1

        if is_black(helligkeiten[5]):
            lenkstärke -=0.5
            rechts_schwarz +=1
            links_schwarz -=1
        if is_black(helligkeiten[4]):
            lenkstärke -=0.25
            rechts_schwarz +=0.5
            links_schwarz -=0.5
        if is_black(helligkeiten[0]):
            lenkstärke +=0.5
            links_schwarz +=1
            rechts_schwarz -=1
        if is_black(helligkeiten[1]):
            lenkstärke +=0.25
            links_schwarz +=0.5
            rechts_schwarz -=0.5




        if rechts_schwarz>links_schwarz:
            lenkstärke-=0.4
        elif links_schwarz>rechts_schwarz:
            lenkstärke+=0.4

        lenkstärke/=2
        if abs(lenkstärke)>0.1:
            motorRight.set_effort((0.05+lenkstärke)*DRIVE_MULT)
            motorLeft.set_effort((0.05-lenkstärke)*DRIVE_MULT)
        else:
            motorRight.set_effort(0.3*DRIVE_MULT)
            motorLeft.set_effort(0.3*DRIVE_MULT)
        print(f"Looptime: {(time.time_ns()-start)/1000000}")
        




except KeyboardInterrupt:
    pass

finally:
    print(f"{RED}Abbruch.{RESET}")
    motorLeft.coast()
    motorRight.coast()