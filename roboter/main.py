import array
from IDG_I2C_Bus import I2C_Bus
from adafruit_tcs34725 import TCS34725
import time
from motor import DualPWMMotor
from encoder import Encoder
from machine import Pin, ADC
from imu import IMU
from ir_sensors import QTRRCSensors

from machine import Pin



def is_black(value: int):
    return value < 100

def brake():
    motorLeft.brake()
    motorRight.brake()
def turn_degrees(deg: int, speed: float)->None:
    deg *=-1
    start = imu.get_yaw()
    if deg <0:
        motorLeft.set_effort(speed)
        motorRight.set_effort(-speed)
    else:
        motorLeft.set_effort(-speed)
        motorRight.set_effort(speed)

    while abs(imu.get_yaw() - start) < abs(deg):
        time.sleep_ms(1)
    motorRight.brake()
    motorLeft.brake()

def search_for_green(sensor: TCS34725)->bool:
    for _i in range(0, 3):
        motorRight.set_effort(0.2)
        motorLeft.set_effort(0.2)
        msecs = 0
        while msecs<100:
            b = sensor.blue
            g = sensor.green
            w = sensor.clear
            if b/g<1.4 and g/w >0.38:
                return True
            msecs+=1
        motorRight.set_effort(-0.2)
        motorLeft.set_effort(-0.2)
        msecs = 0
        while msecs<100:
            b = sensor.blue
            g = sensor.green
            w = sensor.clear
            if b/g<1.4 and g/w >0.38:
                return True

            msecs +=1
    return False

def is_full_black(helligkeiten: array.array[int]):
    for i in helligkeiten:
        if not is_black(i):
            return False
    return True

GREEN = "\033[32m"
BLUE = "\033[34m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"

DRIVE_MULT = 0.7
FWT = 0.05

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
imu = IMU()
imu.calibrate(1)
print(f"{GREEN}Sensoren Initialisierung erfolgreich.{RESET}")


print(f"{YELLOW}Motoren werden initialisiert.{RESET}")
getriebe_uebersetzung = 298

motorRight = DualPWMMotor("MOTOR_L_IN_1", "MOTOR_L_IN_2")
encoderRight = Encoder(0, "MOTOR_L_ENCODER_A", "MOTOR_L_ENCODER_B", gear_ratio=getriebe_uebersetzung)
usedPowerRight = ADC(Pin(40, Pin.IN)) 

motorLeft = DualPWMMotor("MOTOR_R_IN_1", "MOTOR_R_IN_2", flip_dir=True)
encoderLeft = Encoder(1, "MOTOR_R_ENCODER_A", "MOTOR_R_ENCODER_B", flip_dir=True, gear_ratio=getriebe_uebersetzung)
usedPowerLeft = ADC(Pin(43, Pin.IN))
print(f"{GREEN}Motoren Initialisierung erfolgreich.{RESET}")

lenkstärke = 0.0
integral_lenkstärke = 0.0
start = time.time_ns()
block_green = 0.0
try:
    while(True):
        dt = (start -time.time_ns())/1000000#ms
        if block_green > 0:
            block_green-= dt/1000
        start = time.time_ns()
        # print(0.9**(dt/2))
        integral_lenkstärke /=(0.9**(dt/2))
        lenkstärke = 0.0
        helligkeiten = liniensensoren.read()
        
        if is_full_black(helligkeiten):
            block_green = 3
            print(f"{RED}BLOCK GREEN{RESET}")


        fsr = farbsensor_r.clear
        fsl = farbsensor_l.clear
        fsrg = farbsensor_r.green
        fslg = farbsensor_l.green

        fslb = farbsensor_l.blue
        fsrb = farbsensor_r.blue

        if not block_green>0:
            rechts_grün:bool = False
            links_grün:bool = False
            if (fsrb/fsrg<1.4 and fsrg/fsr >0.38):
                rechts_grün=True
                brake()
                
            if (fslb/fslg<1.4 and fslg/fsl >0.38):
                links_grün = True
                brake()
            if links_grün and rechts_grün:
                turn_degrees(180, 0.5)
            elif links_grün:
                if search_for_green(farbsensor_r):
                    turn_degrees(180, 0.5)
                else:
                    turn_degrees(-90, 0.5)
            elif rechts_grün:
                if search_for_green(farbsensor_l):
                    turn_degrees(180, 0.5)
                else:
                    turn_degrees(90, 0.5)

        if fsl < 200:
            lenkstärke-=1
        if fsr < 200:
            lenkstärke+=1
        # rechts ist + lenkstärke, links ist -
        print(helligkeiten)
        if is_black(helligkeiten[5]):
            lenkstärke +=0.5
            integral_lenkstärke +=0.2
        if is_black(helligkeiten[4]):
            lenkstärke +=0.25
            integral_lenkstärke +=0.1
        if is_black(helligkeiten[0]):
            lenkstärke -=0.5
            integral_lenkstärke -=0.2
        if is_black(helligkeiten[1]):
            lenkstärke -=0.25
            integral_lenkstärke -=0.1




        if integral_lenkstärke>0.3 and lenkstärke >0.1:
            lenkstärke+=0.3
        elif integral_lenkstärke<-0.3 and lenkstärke <-0.1:
            lenkstärke-=0.3

        lenkstärke/=2
        print(lenkstärke)
        if abs(lenkstärke)>0.15:
            motorRight.set_effort(FWT-lenkstärke)
            motorLeft.set_effort(FWT+lenkstärke)
        else:
            motorRight.set_effort(0.3*DRIVE_MULT)
            motorLeft.set_effort(0.3*DRIVE_MULT)
        # print(imu.get_yaw())
        print(f"Looptime: {(time.time_ns()-start)/1000000}")
        # print(f"integral: {integral_lenkstärke}")
        




except KeyboardInterrupt:
    pass

finally:
    print(f"{RED}Abbruch.{RESET}")
    motorLeft.coast()
    motorRight.coast()