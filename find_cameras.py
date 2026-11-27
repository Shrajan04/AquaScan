import cv2
print('Scanning camera indices...')
for i in range(5):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        w = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        h = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        print(f'  Index {i}: FOUND - Resolution {int(w)}x{int(h)}')
        cap.release()
    else:
        print(f'  Index {i}: not available')
print('Done.')
