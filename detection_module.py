# detection_module.py
import cv2
from ultralytics import YOLO

# A function to check if a point is inside an ROI
def is_inside_roi(x, y, roi):
    x1, y1, x2, y2 = roi
    return x1 <= x <= x2 and y1 <= y <= y2

# A class to handle vehicle detection and counting
class VehicleDetector:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
        # Define ROIs (adjust as needed)
        self.LANE_ROIS = {
            "N": (50, 50, 300, 300),
            "S": (50, 400, 300, 600),
            "E": (400, 200, 600, 400),
            "W": (700, 200, 900, 400)
        }
        # Define vehicle classes to track (YOLOv8 classes for common vehicles)
        self.VEHICLE_CLASSES = [2, 3, 5, 7] # 2: car, 3: motorcycle, 5: bus, 7: truck
        
        # Thresholds for categorizing vehicles by size (bounding box area)
        # You may need to adjust these values based on your camera view and resolution
        self.SIZE_THRESHOLDS = {
            'small': 5000,   # e.g., motorcycles, small cars
            'medium': 25000, # e.g., sedans, SUVs, vans
            'large': float('inf')  # e.g., trucks, buses
        }

    def get_counts(self, frame):
        counts = {lane: 0 for lane in self.LANE_ROIS}
        results = self.model(frame, verbose=False)[0]

        for box in results.boxes:
            cls = int(box.cls[0])
            if cls in self.VEHICLE_CLASSES:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                for lane, roi in self.LANE_ROIS.items():
                    if is_inside_roi(cx, cy, roi):
                        counts[lane] += 1
                        cv2.circle(frame, (cx, cy), 4, (0, 255, 0), -1)
                        break
        return counts, self.LANE_ROIS

    def get_counts_by_size(self, frame):
        """
        Detects vehicles and returns their counts categorized by size.
        """
        counts = {lane: {'small': 0, 'medium': 0, 'large': 0} for lane in self.LANE_ROIS}
        results = self.model(frame, verbose=False)[0]
        rois = self.LANE_ROIS # For returning to main script

        for box in results.boxes:
            cls = int(box.cls[0])
            if cls in self.VEHICLE_CLASSES:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                box_area = (x2 - x1) * (y2 - y1)

                size_category = 'small'
                if box_area > self.SIZE_THRESHOLDS['large']:
                    size_category = 'large'
                elif box_area > self.SIZE_THRESHOLDS['medium']:
                    size_category = 'medium'
                
                for lane, roi in rois.items():
                    if is_inside_roi(cx, cy, roi):
                        counts[lane][size_category] += 1
                        cv2.circle(frame, (cx, cy), 4, (0, 255, 0), -1)
                        break

        return counts, rois