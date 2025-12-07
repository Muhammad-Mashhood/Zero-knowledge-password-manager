import cv2
from ultralytics import YOLO

# -------------------------------
# Load YOLOv8 model
# -------------------------------
model = YOLO("yolov8n.pt")   # choose n/s/m/l/x depending on speed vs accuracy

# -------------------------------
# Start webcam
# -------------------------------
cap = cv2.VideoCapture(0)  # 0 = default webcam

if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

print("Webcam opened. Starting YOLO...")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Error: Failed to capture frame.")
        break

    # Run YOLO on the current frame
    results = model.predict(frame, conf=0.5, verbose=False)

    # Annotate frame with YOLO predictions
    annotated_frame = results[0].plot()

    # Show output
    cv2.imshow("YOLOv8 Real-Time Detection", annotated_frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# -------------------------------
# Cleanup
# -------------------------------
cap.release()
cv2.destroyAllWindows()
