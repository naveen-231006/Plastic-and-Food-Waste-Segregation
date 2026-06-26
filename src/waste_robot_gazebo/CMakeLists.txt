cmake_minimum_required(VERSION 3.8)
project(waste_robot_gazebo)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

# Install directories
install(DIRECTORY
  worlds
  models
  config
  launch
  scripts
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
