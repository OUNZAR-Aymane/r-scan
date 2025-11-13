# Projet Commande Entreprise GP67
# Renardo Tech
# By Ydris ROQUEL
import serial
import serial.tools.list_ports as detect_ports

DEVICE_NAME = "Arduino Mega 2560"

def printDevicesConnected() -> None:
    serial_ports = detect_ports.comports()
    for port in serial_ports:
        print(port.description)

def getDevicesConnected() -> list:
    serial_ports = detect_ports.comports()
    return [port for port in serial_ports]

def createSerialConnection(deviceName : str, baud : int, timeout : float) -> serial.Serial:
    devices = getDevicesConnected()
    for device in devices:
        str_device = str(device)
        if deviceName in str_device:
            port = str_device[-2]
            print("PORT SELECTED: COM"+port)
            ser = serial.Serial("COM"+port, baudrate=baud, timeout=timeout)
            return ser
    else :
        raise Exception("Device Not Found")

def getPortConnected(ser : serial.Serial) -> str:
    return ser.port

if __name__ == '__main__':
    ser = createSerialConnection(DEVICE_NAME, baud=9600, timeout=5)
    print(ser)