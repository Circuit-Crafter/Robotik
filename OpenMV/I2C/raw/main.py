'''
XRP Beispielprogramm, dass von der OpenMV Cam via I2C einen Speicherbereich zum Lesen zur Verfügung
gestellt bekommt (zum Übertragen von Informationen)

Sobald dieses Programm im Autostart liegt (main.py) und in der Haupt-Schleife kein time.sleep() drin
ist, kann es sehr schwierig werden VSCode wieder zu verbinden, weil das Programm den Prozessor
beschäftigt hält.

Wenn time.sleep() in der Schleife nicht gewünscht ist (Programm soll schneller laufen), dann immer
bei 1. Verbinden von VSCode mit dem Roboter:
    1. Roboter spannungsfrei schalten (Akku AUS, USB AB)
    2. Taster auf dem XRP Board unten links gedrückt halten
    3. USB reinstecken

LED:
    Dieses Programm initialisiert oder wurde durch Taster abgebrochen: gelb
    Dieses Programm läuft, aber es wird nicht mit der Kamera kommuniziert: grün
    Dieses Programm läuft und es wird mit der Kamera kommuniziert: weiß
    Dieses Programm wurde beendet und entweder muss der Roboter neu gestartet werden oder ein
     Programm über VSCode draufgespielt werden mit dem "Run" Knopf: rot

Kabel-Verbindungen:
    siehe weiter unten im Code
'''

import os
import time
import struct

from machine import Pin
from IDG_I2C_Bus import I2C_Bus
from neopixel import NeoPixel

print('\n\n\nINITIALISIERE...')

# fürs Debuggen:
rgb_led = NeoPixel(Pin("BOARD_NEOPIXEL", Pin.OUT), 1)

def led_zeigt_gestoppt():
    rgb_led[0] = (100, 0, 0)  # rot
    rgb_led.write()

def led_zeigt_initialisieren():
    rgb_led[0] = (100, 100, 0)  # gelb
    rgb_led.write()

def led_zeigt_programm_laeuft():
    rgb_led[0] = (0, 100, 0)  # grün
    rgb_led.write()

def led_zeigt_kamera_kommunikation():
    rgb_led[0] = (100, 100, 100)  # weiß
    rgb_led.write()

led_zeigt_initialisieren()


# Manchmal kann sich die VSCode nicht mehr mit dem XRP Board verbinden, während
# die main.py läuft. Dafür muss dann das main.py Programm gestoppt werden.
# Taster auf dem XRP Board unten links: Drücken, um das Programm zu stoppen.
taster_links = Pin(0, Pin.IN, Pin.PULL_UP)

# Diesen Kill-Switch musste ich bisher nie benutzen, wenn die Haupt-Schleife ein sleep() drin hatte.
#  Aber wenn man sich partout nicht verbinden kann mit dem Board: Taster gedrückt halten, wenn das
#  Board startet, um zu verhindern, dass die main.py startet:
if not taster_links.value():
    led_zeigt_gestoppt()
    while True:
        time.sleep(1.0) # hang interruptibly

# Dieses Flag wird in der Hauptprogramm-Schleife gelesen und führt zum Abbruch:
abbruch = False

# Wenn der Taster gedrückt wird, wird das Flag gesetzt:
def abbruch_taster_wurde_gedrueckt(pin):
    global abbruch
    abbruch = True

# Wenn der Taster gedrückt wird, wird die Haupt-Schleife unterbrochen (Interrupt) und
#  abbruch_taster_wurde_gedrueckt() ausgeführt, was dann das Abbruch-Flag setzt:
taster_links.irq(trigger=machine.Pin.IRQ_FALLING, handler=abbruch_taster_wurde_gedrueckt)

# I2C Verbindung:
#  (!!! Bitte immer alles verbinden (auch 3,3V), weil es sonst Querversorgung gibt durch die
#       Signalleitungen und das ist für die Pins nicht gut !!!)
#  schwarz   Kamera GND          <-> XRP GND
#  rot       Kamera 3V3 IN/OUT   <-> XRP 3V3 (!!! NIEMALS an 5V anschließen !!!)
#  blau      Kamera I2C1 SDA     <-> XRP SDA (Daten)
#  gelb      Kamera I2C1 SCL     <-> XRP SCL (Takt)

# Definiere hier, was für Zahlen übertragen werden sollen:
DATENFORMAT = "<iiii"
DATEN_ANZAHL_BYTES = struct.calcsize(DATENFORMAT)
# Diese Zahlen werden hier zwischengespeichert, nachdem sie von der OpenMV Cam empfangen wurden:
werte_von_openmv = bytearray(DATEN_ANZAHL_BYTES)

# I2C Bus erstellen:
#i2c_bus = I2C_Bus.I2C_OBEN_LINKS()
# i2c_bus = I2C_Bus.I2C_OBEN_RECHTS()
# i2c_bus = I2C_Bus.I2C_UNTEN_LINKS()
i2c_bus = I2C_Bus.I2C_UNTEN_RECHTS()
# Die OpenMV Cam antwortet, wenn diese Adresse angesprochen wird:
OPENMV_I2C_ADRESSE = 0x42

led_zeigt_programm_laeuft()
print('START')
try:

    # Hauptprogramm:
    zaehler = 0
    while True:

        # Taster drücken, um die Hauptprogrammschleife abzubrechen:
        if abbruch:
            raise KeyboardInterrupt

        try:
            # Zahlen von OpenMV Cam als Byte Array lesen und in 'werte_von_openmv' abspeichern:
            i2c_bus.i2c_bus.readfrom_mem_into(i2c_bus.convertAddress(OPENMV_I2C_ADRESSE), 0x00, werte_von_openmv)
            # Byte Array in die Variablen zerteilen:
            variable1, variable2, variable3, variable4 = struct.unpack_from(DATENFORMAT, werte_von_openmv)
            print(variable1, variable2, variable3, variable4)
            led_zeigt_kamera_kommunikation()
        except:
            print("Verbindung zur OpenMV Cam verloren")
            led_zeigt_programm_laeuft()

        # wichtig, damit man das Programm auch abbrechen kann:
        # Wenn man das nicht (weil die Schleife so schnell wie möglich laufen soll), muss man den
        #  Pi Pico mit Taster gedrückt hochfahren:
        time.sleep(0.1)

except KeyboardInterrupt:
    # für diesen Abbruch-"Fehler" den Stacktrace verstecken:
    print('\n\nAbbruch')

# alle anderen Fehler sehen wir als Stacktrace in der Konsole

finally:
    # wird am Ende des Programms immer ausgeführt:
    # Program Ende wegen Fehler oder weil die Hauptprogrammschleife beendet wird:
    print('\n\nraeume auf...')
    led_zeigt_gestoppt()
    i2c_bus.deinit() # I2C Speicher wieder freigeben und I2C stoppen
    print('ENDE')
