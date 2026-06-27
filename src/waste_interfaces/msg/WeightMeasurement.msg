# Weight measurement from simulated load cell sensor
std_msgs/Header header
float64 weight_grams          # Measured weight in grams
float64 weight_threshold      # Expected max weight for detected type
bool is_anomalous             # True if weight is abnormal for the detected type
