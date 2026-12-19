#include <algorithm>
#include <cstddef>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/joint_state.hpp"
#include "std_msgs/msg/float64.hpp"

class JointStateSplitter : public rclcpp::Node
{
public:
  JointStateSplitter()
  : Node("joint_state_splitter")
  {
    const std::vector<std::string> joints = {
      "base_yaw_joint",
      "shoulder_pitch_joint",
      "elbow_pitch_joint",
      "wrist_pitch_joint",
      "wrist_roll_joint",
      "claw_a_joint",
      "claw_b_joint"
    };

    for (const auto & name : joints) {
      pubs_[name] = this->create_publisher<std_msgs::msg::Float64>(
        "/pivot5/" + name + "/cmd_pos", 10);
    }

    sub_ = this->create_subscription<sensor_msgs::msg::JointState>(
      "/joint_states", 10,
      [this](const sensor_msgs::msg::JointState::SharedPtr msg) {
        this->callback(msg);
      });
  }

private:
  void callback(const sensor_msgs::msg::JointState::SharedPtr msg)
  {
    const std::size_t count = std::min(msg->name.size(), msg->position.size());
    for (std::size_t i = 0; i < count; ++i) {
      const std::string & name = msg->name[i];
      const double pos = msg->position[i];

      if (name == "claw_a_joint") {
        std_msgs::msg::Float64 a_msg;
        a_msg.data = pos;
        pubs_["claw_a_joint"]->publish(a_msg);

        // Mirror geared follower directly since ign_ros2_control is removed
        std_msgs::msg::Float64 b_msg;
        b_msg.data = -pos;
        pubs_["claw_b_joint"]->publish(b_msg);
      } else if (name != "claw_b_joint") {
        auto it = pubs_.find(name);
        if (it != pubs_.end()) {
          std_msgs::msg::Float64 out_msg;
          out_msg.data = pos;
          it->second->publish(out_msg);
        }
      }
    }
  }

  std::unordered_map<std::string, rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr> pubs_;
  rclcpp::Subscription<sensor_msgs::msg::JointState>::SharedPtr sub_;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<JointStateSplitter>());
  rclcpp::shutdown();
  return 0;
}