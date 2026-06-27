# Fused detection result combining multiple cameras and weight sensor
std_msgs/Header header

# Vision data
string waste_type              # "plastic" | "food" | "unknown"
float32 vision_confidence      # Combined confidence from both cameras

# Top camera detection
float32 top_camera_confidence
int32 top_bbox_x
int32 top_bbox_y
int32 top_bbox_width
int32 top_bbox_height

# Side camera detection
float32 side_camera_confidence
int32 side_bbox_x
int32 side_bbox_y
int32 side_bbox_width
int32 side_bbox_height

# Weight data
float64 measured_weight        # Actual weight in grams
float64 expected_weight        # Expected weight for this type
bool weight_anomaly            # True if weight doesn't match expected range

# Final decision
string final_decision          # "plastic_bin" | "food_bin" | "reject_bin" | "unknown"
float32 fusion_confidence      # Overall confidence after fusion
