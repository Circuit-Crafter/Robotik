'''
Beispielprogramm, dass vom XRP Board beliebigen Text via UART empfängt und als "Echo" wieder
zurückschickt.

Sobald dieses Programm im Autostart liegt (main.py), kann es sehr schwierig werden die OpenMV IDE
wieder zu verbinden, weil das Programm den Prozessor beschäftigt hält.

Also immer vor dem 1. Verbinden der OpenMV IDE:
    1. OpenMV Cam spannungsfrei schalten (Akku AUS, USB AB)
    2. Taster an der OpenMV Cam unten rechts außen gedrückt halten
    3. USB reinstecken
    4. OpenMV IDE den "Verbinden" Knopf drücken

LED:
    Beim booten (Bootloader): blinkt grün
    Dieses Programm initialisiert (sofern nicht durch Taster abgebrochen): gelb
    Dieses Programm läuft, aber es wird nicht mit dem XRP Board kommuniziert: grün
    Dieses Programm läuft und es wird mit dem XRP Board kommuniziert: weiß
    Dieses Programm wurde beendet und entweder muss die OpenMV Cam neu gestartet werden oder ein
     Programm über die OpenMV IDE draufgespielt werden mit dem "Play" Knopf: rot

Kabel-Verbindungen:
    siehe weiter unten im Code
'''

import csi
import machine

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


def led_zeigt_xrp_kommunikation():
    # weiß
    led_blau.on()
    led_gruen.on()
    led_rot.on()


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

# UART am Qwiic Stecker an der Kamera unten links:
#  (!!! Bitte immer alles verbinden (auch 3,3V), weil es sonst Querversorgung gibt durch die
#       Signalleitungen und das ist für die Pins nicht gut !!!)
#  schwarz   Kamera GND          <-> XRP GND
#  rot       Kamera 3V3 IN/OUT   <-> XRP 3V3 (!!! NIEMALS an 5V anschließen !!!)
#  blau      Kamera UART1 RX     <-> XRP UART0 TX
#  gelb      Kamera UART1 TX     <-> XRP UART0 RX
uart1 = machine.UART(1, 115200)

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

        # via UART empfangen: XRP TX -> Qwiik Kabel -> Kamera RX:
        # nur lesen, wenn auch was angekommen ist, weil wir hier sonst blockieren:
        xrp_kommando = uart1.read(uart1.any())
        if len(xrp_kommando) > 0:
            # zurückschicken, was wir empfangen haben (ohne langen sleep kann dies hier das
            #  Wiederverbinden mit der OpenMV IDE stören. Dafür haben wir den Taster, der das
            #  Programm schon früh stoppt.
            led_zeigt_xrp_kommunikation()
            print(xrp_kommando.decode("utf-8"), end="")
            # via UART antworten: Kamera TX -> Qwiik Kabel -> XRP RX:
            uart1.write(xrp_kommando)
        else:
            # nix empfangen:
            led_zeigt_programm_laeuft()

        # ein bisschen andere Arbeit verrichten:
        # Das kostet viel Zeit und währenddessen senden wir auch nichts via UART:
        frame = csi0.snapshot()  # Bild-Preview anzeigen

except KeyboardInterrupt:
    # für diesen Abbruch-"Fehler" den Stacktrace verstecken:
    print('\n\nAbbruch')

# alle anderen Fehler sehen wir als Stacktrace in der Konsole

finally:
    # wird am Ende des Programms immer ausgeführt:
    # Program Ende wegen Fehler oder weil die Hauptprogrammschleife beendet wird:
    print('\n\nräume auf...')
    led_zeigt_gestoppt()
    uart1.deinit()  # UART Speicher wieder freigeben und UART stoppen
    print('ENDE')
