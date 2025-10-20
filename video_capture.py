import cv2
import time
vcap = cv2.VideoCapture(0)
while vcap.isOpened():
    ret, frame = vcap.read()
    cv2.imshow('VIDEO', frame)
    cv2.waitKey(1)