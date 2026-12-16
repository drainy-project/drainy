// Copyright 2026 Intelligent Robotics Lab
//
// Publishes the RealSense point cloud as the simulated camera does: same topic, same frame and
// axes of the robot body (x forward, y left, z up). The RealSense uses optical axes (x right,
// y down, z forward). It also publishes the transform from the robot to the camera.

#include <cmath>
#include <memory>
#include <string>
#include <utility>

#include "geometry_msgs/msg/transform_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/point_cloud2.hpp"
#include "sensor_msgs/point_cloud2_iterator.hpp"
#include "tf2_ros/static_transform_broadcaster.h"

namespace drainy
{

class CameraCloudNode : public rclcpp::Node
{
public:
  CameraCloudNode()
  : Node("camera_cloud_node"), tf_broadcaster_(this)
  {
    const auto input_topic = declare_parameter<std::string>(
      "input_topic", "/camera/camera/depth/color/points");
    const auto output_topic = declare_parameter<std::string>(
      "output_topic", "/depth_camera/points");
    const auto robot_frame = declare_parameter<std::string>("robot_frame", "drainy_0");
    camera_frame_ = declare_parameter<std::string>("camera_frame", "drainy_0/camera_link");

    // Position of the camera on the robot. The camera looks forward, without inclination.
    geometry_msgs::msg::TransformStamped tf;
    tf.header.stamp = now();
    tf.header.frame_id = robot_frame;
    tf.child_frame_id = camera_frame_;
    tf.transform.translation.x = declare_parameter<double>("camera_x", 0.16);
    tf.transform.translation.y = declare_parameter<double>("camera_y", 0.0);
    tf.transform.translation.z = declare_parameter<double>("camera_z", 0.0);
    tf.transform.rotation.w = 1.0;
    tf_broadcaster_.sendTransform(tf);

    // GenZ-ICP and EasyNav subscribe as reliable. Only the last cloud is useful.
    pub_ = create_publisher<sensor_msgs::msg::PointCloud2>(
      output_topic, rclcpp::QoS(1).reliable());
    sub_ = create_subscription<sensor_msgs::msg::PointCloud2>(
      input_topic, rclcpp::QoS(1).reliable(),
      [this](sensor_msgs::msg::PointCloud2::ConstSharedPtr msg) {on_cloud(*msg);});

    RCLCPP_INFO(
      get_logger(), "%s -> %s in %s", input_topic.c_str(), output_topic.c_str(),
      camera_frame_.c_str());
  }

private:
  void on_cloud(const sensor_msgs::msg::PointCloud2 & in)
  {
    const size_t size = static_cast<size_t>(in.width) * in.height;
    auto out = std::make_unique<sensor_msgs::msg::PointCloud2>();
    out->header.stamp = in.header.stamp;
    out->header.frame_id = camera_frame_;
    out->is_bigendian = in.is_bigendian;
    out->is_dense = true;

    // Only the coordinates: the color is not used
    sensor_msgs::PointCloud2Modifier modifier(*out);
    modifier.setPointCloud2Fields(
      3, "x", 1, sensor_msgs::msg::PointField::FLOAT32,
      "y", 1, sensor_msgs::msg::PointField::FLOAT32,
      "z", 1, sensor_msgs::msg::PointField::FLOAT32);
    modifier.resize(size);

    size_t valid = 0;
    if (size > 0) {
      sensor_msgs::PointCloud2ConstIterator<float> optical(in, "x");
      sensor_msgs::PointCloud2Iterator<float> body(*out, "x");
      for (size_t i = 0; i < size; ++i, ++optical) {
        const float x = optical[0], y = optical[1], z = optical[2];
        // Depth 0 means no measurement
        if (!std::isfinite(x) || !std::isfinite(y) || !std::isfinite(z) || z <= 0.0f) {
          continue;
        }
        body[0] = z;
        body[1] = -x;
        body[2] = -y;
        ++body;
        ++valid;
      }
    }

    if (valid == 0) {
      RCLCPP_WARN_THROTTLE(
        get_logger(), *get_clock(), 2000, "The camera cloud has no valid points: not published");
      return;
    }
    modifier.resize(valid);
    pub_->publish(std::move(out));
  }

  std::string camera_frame_;
  tf2_ros::StaticTransformBroadcaster tf_broadcaster_;
  rclcpp::Publisher<sensor_msgs::msg::PointCloud2>::SharedPtr pub_;
  rclcpp::Subscription<sensor_msgs::msg::PointCloud2>::SharedPtr sub_;
};

}  // namespace drainy

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<drainy::CameraCloudNode>());
  rclcpp::shutdown();
  return 0;
}
