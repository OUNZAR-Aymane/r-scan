# Projet Commande Entreprise GP67
# Renardo Tech
# By Ydris ROQUEL
import serial
import serial.tools.list_ports as detect_ports

DEVICE_NAME = "Périphérique série USB"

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

def send_bytes(bytes_string : str, ser : serial.Serial):
    packet = bytearray.fromhex(bytes_string)
    ser.write(packet)

if __name__ == '__main__':
    printDevicesConnected()
    ser = createSerialConnection(DEVICE_NAME, baud=115200, timeout=5)
    send_bytes("D0 00 00 44 01 04 04 00", ser)
    output  = ser.read(2815)
    print(len(output))

    offset = 8
    timeStamp = int.from_bytes(output[0+offset:3+offset],"little", signed=False)
    NbAquisition = int.from_bytes(output[4+offset:5+offset],"little", signed=False)
    NbCellule = output[6+offset]

    print("TimeStamp (ms) : ", timeStamp)
    print("NbAquisition : ", NbAquisition)
    print("NbCapteur : ", NbCellule)

    Data = {}

    # for i in range(NbCellule):
    #     Data["cellule {}".format(i)] = []
    #     for  j in range(NbAquisition):
    #         Data["cellule {}".format(i)].append(int.from_bytes(output[15+j*4+i*20*4:14+(j+1)*4+i*20*4],"little", signed=True))

    for i in range(NbAquisition):
        Data["mesure {}".format(i)] = [[0 for k in range(7)] for i in range(5)]
        for  j in range(NbCellule):
            Data["mesure {}".format(i)][][] = int.from_bytes(output[15+i*4+j*20*4:14+(i+1)*4+j*20*4],"little", signed=True)

    print(Data)

    with open("out.txt", "wb") as f:
        f.write(output)