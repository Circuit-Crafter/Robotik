'''
Beispielprogramm, dass vom XRP Board beliebigen Text via UART sendet und als "Echo" von der Kamera
wieder empfängt.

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

from machine import Pin, UART
from neopixel import NeoPixel

# Diese Zeile muss in die main.py, wenn die Kamera drangesteckt ist, damit man sich noch mit dem
#  REPL verbinden kann! Das REPL soll ausschließlich über USB funktionieren und mit der UART
#  Hardware nix zu tun haben:
# Das REPL wir standardmäßig auch auf UART0 umgeleitet. Jetzt habe ich den Kamera-Stecker
#  dummerweise auch auf UART0 gelegt. Und somit man man das REPL (also die Konsole unten) mit der
#  Kamera stören.
os.dupterm(None, 0) 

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

# UART in der Mitte auf dem XRP Board:
#  (!!! Bitte immer alles verbinden (auch 3,3V), weil es sonst Querversorgung gibt durch die
#       Signalleitungen und das ist für die Pins nicht gut !!!)
#  schwarz   Kamera GND          <-> XRP GND
#  rot       Kamera 3V3 IN/OUT   <-> XRP 3V3 (!!! NIEMALS an 5V anschließen !!!)
#  blau      Kamera UART1 RX     <-> XRP UART0 TX
#  gelb      Kamera UART1 TX     <-> XRP UART0 RX
uart0 = UART(0, 115200, tx=machine.Pin(12), rx=machine.Pin(13))


led_zeigt_programm_laeuft()
print('START')
try:

    # Hauptprogramm:
    zaehler = 0
    while True:

        # Taster drücken, um die Hauptprogrammschleife abzubrechen:
        if abbruch:
            raise KeyboardInterrupt

        # via UART senden: XRP TX -> Qwiik Kabel -> Kamera RX:
        uart0.write("HALLO {}\n".format(zaehler))
        zaehler = zaehler + 1

        # ECHO via UART empfangen: Kamera TX -> Qwiik Kabel -> XRP RX:
        # nur lesen, wenn auch was angekommen ist, weil wir hier sonst blockieren:
        xrp_kommando = uart0.read(uart0.any())
        if len(xrp_kommando) > 0:
            # ausgeben, was wir empfangen haben (ohne langen sleep kann dies hier das
            #  Wiederverbinden mit VSCode stören. Dafür haben wir den Taster, der das Programm
            #  schon früh stoppt.
            led_zeigt_kamera_kommunikation()
            print(xrp_kommando.decode("utf-8"), end="")
        else:
            # nix empfangen:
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
    uart0.deinit()  # UART Speicher wieder freigeben und UART stoppen
    print('ENDE')
