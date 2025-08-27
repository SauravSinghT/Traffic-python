# train_yolov8.py
from ultralytics import YOLO

# Load a pretrained model
model = YOLO('yolov8n.pt')

# Train the model with your custom dataset
# This will save the new, trained model file in the 'runs/detect' folder
results = model.train(data='dataset.yaml', epochs=100, imgsz=640)