# Detection result from YOLO or mock detection node
std_msgs/Header header
string waste_type        # "plastic" | "food" | "unknown"
float32 confidence       # 0.0 – 1.0
int32 bbox_x             # Bounding box top-left x
int32 bbox_y             # Bounding box top-left y
int32 bbox_width         # Bounding box width
int32 bbox_height        # Bounding box height
