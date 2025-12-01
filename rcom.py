# Projet Commande Entreprise GP67
# Renardo Tech
# By Ydris ROQUEL
import serial
import serial.tools.list_ports as detect_ports

def printDevicesConnected() -> None:
    serial_ports = detect_ports.comports()
    for port in serial_ports:
        print(port.description)

def getDevicesConnected() -> list:
    """Retourne les ports détectés"""
    serial_ports = detect_ports.comports()
    return [port for port in serial_ports]

def createSerialConnection(deviceName : str, baud : int, timeout : float) -> serial.Serial:
    """Lit un périphérique usb à l'ordinateur"""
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
    """Retournes les ports synchronisés du périphérique"""
    return ser.port

def send_bytes(bytes_string : str, ser : serial.Serial):
    """Envoie une trame données au capteur"""
    packet = bytearray.fromhex(bytes_string)
    ser.write(packet)

def getAllSensorData(ser : serial.Serial):
    """Récupère les données du capteur"""
    send_bytes("D0 00 00 44 01 04 04 00", ser)
    output  = ser.read(2815)
    print(len(output))

    offset = 8
    timeStamp = int.from_bytes(output[0+offset:3+offset],"little", signed=False)
    NbAquisition = int.from_bytes(output[4+offset:5+offset],"little", signed=False)
    NbCellule = output[6+offset]
    
    data = {}

    for i in range(NbAquisition):
        data["mesure {}".format(i)] = []
        for  j in range(NbCellule):
            data["mesure {}".format(i)].append(int.from_bytes(output[15+i*4+j*20*4:14+(i+1)*4+j*20*4],"little", signed=True))

    return data

if __name__ == '__main__':
    printDevicesConnected()
    ser = createSerialConnection("Périphérique série USB", baud=115200, timeout=5)
    print(getAllSensorData())