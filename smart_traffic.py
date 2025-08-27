# smart_traffic.py
import cv2
import time
import os
from detection_module import VehicleDetector
from signal_controller import DynamicSignalController 

# Define a directory for saving screenshots
SAVE_DIR = "screenshots"
os.makedirs(SAVE_DIR, exist_ok=True)

def main():
    # Define ROIs directly here, as they're needed to initialize the controller.
    LANE_ROIS = {
        "N": (50, 50, 300, 300),
        "S": (50, 400, 300, 600),
        "E": (400, 200, 600, 400),
        "W": (700, 200, 900, 400)
    }

    # This is the main configuration for the video source.
    # 0 is typically the default webcam. Change it to 1, 2, etc., if you have
    # multiple cameras, or use a video file path like "traffic_video.mp4".
    # For a live IP camera, you'd use a network stream URL like "rtsp://..."
    VIDEO_SOURCE = 0
    
    detector = VehicleDetector()
    controller = DynamicSignalController(LANE_ROIS)
    
    cap = cv2.VideoCapture(VIDEO_SOURCE)

    if not cap.isOpened():
        print("Error: Could not open video source.")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error: Failed to read frame or end of stream.")
            break

        # Get vehicle counts by size from the detector and update the controller.
        counts_by_size, rois = detector.get_counts_by_size(frame)
        controller.update(counts_by_size)
        
        light_state, current_lane_index, time_remaining = controller.get_state()

        # --- VISUALIZATION SECTION ---
        # Draw ROIs on the frame.
        for lane, (x1, y1, x2, y2) in rois.items():
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

        # Draw the main info box
        box_width = 300
        box_height = 200
        box_x, box_y = 10, 10
        cv2.rectangle(frame, (box_x, box_y), (box_x + box_width, box_y + box_height), (0, 0, 0), -1)
        
        # Add a semi-transparent layer for better visibility
        overlay = frame.copy()
        cv2.rectangle(overlay, (box_x, box_y), (box_x + box_width, box_y + box_height), (0, 0, 0), -1)
        alpha = 0.6  # Transparency factor
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

        # Draw traffic lights and display info.
        text_x_start = box_x + 20
        text_y_start = box_y + 40
        light_radius = 20
        
        for i, lane in enumerate(controller.lane_cycle):
            color = (0, 0, 255) # RED
            if light_state[lane] == "GREEN":
                color = (0, 255, 0)
            elif light_state[lane] == "YELLOW":
                color = (0, 255, 255)

            circle_x = text_x_start
            circle_y = text_y_start + i * 45
            cv2.circle(frame, (circle_x, circle_y), light_radius, color, -1)
            
            lane_counts = counts_by_size.get(lane, {})
            small_count = lane_counts.get('small', 0)
            medium_count = lane_counts.get('medium', 0)
            large_count = lane_counts.get('large', 0)
            
            text = f"{lane}: S:{small_count} | M:{medium_count} | L:{large_count}"
            
            if light_state[lane] != "RED":
                text += f" | {light_state[lane]}"
                time_text = f"({max(0, int(time_remaining))}s)"
                cv2.putText(frame, time_text, (text_x_start + 120, circle_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            else:
                text += f" | {light_state[lane]}"
            
            cv2.putText(frame, text, (text_x_start + 40, circle_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
        cv2.imshow("Smart Traffic Controller", frame)
        
        # --- SCREENSHOT LOGIC ---
        # Check for key press
        key = cv2.waitKey(1) & 0xFF
        
        # Press 's' to take a screenshot
        if key == ord('s'):
            timestamp = int(time.time())
            filename = os.path.join(SAVE_DIR, f"screenshot_{timestamp}.jpg")
            cv2.imwrite(filename, frame)
            print(f"Screenshot saved as {filename}")

        # Press 'q' to quit
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()