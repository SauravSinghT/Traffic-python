# yaml_interceptor.py
import yaml

def create_and_write_yaml(file_path, data):
    """
    Creates a new YAML file and writes data to it.
    """
    with open(file_path, 'w') as file:
        yaml.dump(data, file, default_flow_style=False)
    print(f"Successfully created and wrote to {file_path}")

def read_and_update_yaml(file_path, new_data):
    """
    Reads an existing YAML file, updates its content, and saves it.
    """
    try:
        with open(file_path, 'r') as file:
            current_data = yaml.safe_load(file) or {}
            
        current_data.update(new_data)
        
        with open(file_path, 'w') as file:
            yaml.dump(current_data, file, default_flow_style=False)
            
        print(f"Successfully updated {file_path}")
        
    except FileNotFoundError:
        print(f"Error: The file {file_path} was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

# --- Example Usage ---
# This part creates the dataset.yaml file when you run the script.
dataset_info = {
    'train': 'path/to/your/train/images',
    'val': 'path/to/your/val/images',
    'nc': 4,
    'names': ['car', 'motorcycle', 'bus', 'truck']
}
create_and_write_yaml('dataset.yaml', dataset_info)