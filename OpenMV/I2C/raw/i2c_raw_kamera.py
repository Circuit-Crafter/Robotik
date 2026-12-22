'''
OpenMV Beispielprogramm, dass dem XRP Board via I2C einen Speicherbereich zum Lesen zur Verfügung
stellt (zum Übertragen von Informationen)

Sobald dieses Programm im Autostart liegt (main.py), kann es sehr schwierig werden die OpenMV IDE
wieder zu verbinden, weil das Programm den Prozessor beschäftigt hält.

Also immer vor dem 1. Verbinden der OpenMV IDE:
    1. OpenMV Cam spannungsfrei schalten (Akku AUS, USB AB)
    2. Taster an der OpenMV Cam unten rechts außen gedrückt halten
    3. USB reinstecken, warten bis LED ROT
    4. Taster an der OpenMV Cam loslassen
    5. OpenMV IDE den "Verbinden" Knopf drücken

LED:
    Beim booten (Bootloader): blinkt grün
    Dieses Programm initialisiert (sofern nicht durch Taster abgebrochen): gelb
    Dieses Programm läuft: grün
    Dieses Programm wurde beendet und entweder muss die OpenMV Cam neu gestartet werden oder ein
     Programm über die OpenMV IDE draufgespielt werden mit dem "Play" Knopf: rot

Kabel-Verbindungen:
    siehe weiter unten im Code
'''

import csi
import machine
import struct
import time

print('\n\nINITIALISIERE...')

# fürs Debuggen:
led_rot = machine.LED("LED_RED")
led_gruen = machine.LED("LED_GREEN")
led_blau = machine.LED("LED_BLUE")


def led_zeigt_gestoppt():
    # rot:
    led_blau.off()
    led_gruen.off()
    led_rot.on()


def led_zeigt_initialisieren():
    # gelb
    led_blau.off()
    led_gruen.on()
    led_rot.on()


def led_zeigt_programm_laeuft():
    # grün
    led_blau.off()
    led_rot.off()
    led_gruen.on()


led_zeigt_initialisieren()

# Manchmal kann sich die OpenMV IDE nicht mehr mit der Kamera verbinden, während
# die main.py läuft. Dafür muss dann das main.py Programm gestoppt werden.
# Taster an der OpenMV Cam unten rechts: Drücken, um das Programm zu stoppen.
taster = machine.Pin("SW", machine.Pin.IN)
# Taster gedrückt halten, wenn die Kamera startet, um zu verhindern, dass die main.py startet:
if not taster.value():
    led_zeigt_gestoppt()
    raise KeyboardInterrupt  # crash

# Dieses Flag wird in der Hauptprogramm-Schleife gelesen und führt zum Abbruch:
abbruch = False


# Wenn der Taster gedrückt wird, wird das Flag gesetzt:
def abbruch_taster_wurde_gedrueckt(pin):
    global abbruch
    abbruch = True


# Wenn der Taster gedrückt wird, wird die Haupt-Schleife unterbrochen (Interrupt) und
#  abbruch_taster_wurde_gedrueckt() ausgeführt, was dann das Abbruch-Flag setzt:
taster.irq(trigger=machine.Pin.IRQ_FALLING, handler=abbruch_taster_wurde_gedrueckt)

# I2C am Qwiic Stecker an der Kamera unten links:
#  (!!! Bitte immer alles verbinden (auch 3,3V), weil es sonst Querversorgung gibt durch die
#       Signalleitungen und das ist für die Pins nicht gut !!!)
#  schwarz   Kamera GND          <-> XRP GND
#  rot       Kamera 3V3 IN/OUT   <-> XRP 3V3 (!!! NIEMALS an 5V anschließen !!!)
#  blau      Kamera I2C1 SDA     <-> XRP SDA (Daten)
#  gelb      Kamera I2C1 SCL     <-> XRP SCL (Takt)

# Definiere hier, was für Zahlen übertragen werden sollen:
DATENFORMAT = "<iiii"  # Beispiel: 4x signed integer
DATEN_ANZAHL_BYTES = struct.calcsize(DATENFORMAT)
# Diese Zahlen werden hier zwischengespeichert und das XRP Board kann sie jederzeit lesen
werte_fuer_xrp = bytearray(DATEN_ANZAHL_BYTES)

# Die OpenMV Cam antwortet, wenn diese Adresse angesprochen wird:
OPENMV_I2C_ADRESSE = 0x42
i2c_slave = machine.I2CTarget(1, addr=OPENMV_I2C_ADRESSE, mem=werte_fuer_xrp)

# Kamera initialisieren, damit wir was zu tun haben (dauert 2 Sekunden):
csi0 = csi.CSI()
csi0.reset()  # Reset and initialize the sensor.
csi0.pixformat(csi.RGB565)  # Set pixel format to RGB565 (or GRAYSCALE)
csi0.framesize(csi.QVGA)  # Set frame size to QVGA (320x240)
csi0.snapshot(time=2000)  # Wait for settings take effect.


led_zeigt_programm_laeuft()
print('START')
try:

    # Hauptprogramm:
    while True:

        # Taster drücken, um die Hauptprogrammschleife abzubrechen:
        if abbruch:
            raise KeyboardInterrupt

        # Bild auswerten:
        frame = csi0.snapshot()  # Bild-Preview anzeigen
        # Da kommen dann am Ende Informationen raus wie z.B. "Ball ist an der Position und so groß."
        variable1 = 12
        variable2 = 34
        variable3 = 56
        variable4 = 78
        # Diese Informationen als Byte Array abspeichern, damit das XRP Board sie abfragen kann:
        # ACHTUNG: Ich war hier faul. 'struct.pack_into' ist nicht atomisch, also kann es ab und zu
        #  zu korrumpierten Daten kommen (wenn das XRP Board liest während wir hier schreiben).
        #  Sollte das so sein, müssen wir das hier komplizierter machen:
        irq_state = machine.disable_irq()
        struct.pack_into(DATENFORMAT, werte_fuer_xrp, 0, variable1, variable2, variable3, variable4)
        machine.enable_irq(irq_state)

except KeyboardInterrupt:
    # für diesen Abbruch-"Fehler" den Stacktrace verstecken:
    print('\n\nAbbruch')

# alle anderen Fehler sehen wir als Stacktrace in der Konsole

finally:
    # wird am Ende des Programms immer ausgeführt:
    # Program Ende wegen Fehler oder weil die Hauptprogrammschleife beendet wird:
    print('\n\nräume auf...')
    led_zeigt_gestoppt()
    i2c_slave.deinit()  # I2C Speicher wieder freigeben und I2C stoppen
    print('ENDE')
