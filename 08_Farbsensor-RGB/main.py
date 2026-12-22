from IDG_I2C_Bus import I2C_Bus
from adafruit_tcs34725 import TCS34725
import time

def wert_aufzeichnen(wert):
    skaliert = int(wert / 50)
    return "[%4d] " % wert + (skaliert * "#")



### INITIALISIERUNG ###

# I2C Bus erstellen:
i2c_bus = I2C_Bus.I2C_OBEN_LINKS()
# i2c_bus = I2C_Bus.I2C_OBEN_RECHTS()
# i2c_bus = I2C_Bus.I2C_UNTEN_LINKS()
# i2c_bus = I2C_Bus.I2C_UNTEN_RECHTS()

# Sensor an den I2C Bus anschließen:
sensor = TCS34725(i2c_bus)

# Sensor sehr schnell einstellen (ungenauer):
sensor.integration_time = 50
# Werte skalieren (bis zu 16x):
sensor.gain = 4



### HAUPTPROGRAMM ###
try:
    print("Alle Farben lesen...")
    while True:
        # Sensor nach den Werten fragen
        r, g, b, c = sensor.color_raw

        # Werte in der Konsole ausgeben:
        print("rot  ", wert_aufzeichnen(r))
        print("gruen", wert_aufzeichnen(g))
        print("blau ", wert_aufzeichnen(b))
        print("weiss", wert_aufzeichnen(c))
        print("b/g", b/g, b/g<1.4)
        print("g/w", g/c, g/c >0.38)
        print(b/g<1.4 and g/c >0.38)
        print("")
        time.sleep(0.1)

except KeyboardInterrupt:
    print("Abbruch.")

finally:
    print("Programm Ende.")
