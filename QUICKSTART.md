# 快速开始指南

## 1️⃣ 安装依赖

### 方式 A: 使用 pip（推荐用于开发）
```bash
cd /Users/youpeixing/ws/hand_vis
pip install -r requirements.txt
```

### 方式 B: 使用 apt（在 ROS 2 环境中）
```bash
sudo apt-get install python3-serial python3-rclpy ros-humble-sensor-msgs
```

## 2️⃣ 检查 Arduino 连接

### 查看可用的串口
```bash
ls /dev/tty*
```

查找类似 `/dev/ttyACM0` 或 `/dev/ttyUSB0` 的设备

### 测试串口连接
```bash
# 使用 minicom 或 screen 测试连接
screen /dev/ttyACM0 115200

# 按 Ctrl+A 然后按 X 退出
```

## 3️⃣ 运行程序

### 最简单的方式（使用默认参数）
```bash
python3 joint_state_publisher.py
```

### 指定串口端口
```bash
python3 joint_state_publisher.py
# 然后编辑代码中的参数，或使用 ROS 参数
ros2 run hand_vis joint_state_publisher --ros-args -p port:=/dev/ttyUSB0
```

## 4️⃣ 验证数据

在另一个终端查看发布的消息：
```bash
ros2 topic echo /joint_states
```

你应该看到类似的输出：
```yaml
header:
  stamp:
    sec: 1729686400
    nsec: 123456789
  frame_id: world
name:
- joint_0
- joint_1
- joint_2
- joint_3
- joint_4
position:
- 100.0
- 200.0
- 300.0
- 150.0
- 250.0
velocity:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
effort:
- 0.0
- 0.0
- 0.0
- 0.0
- 0.0
---
```

## 5️⃣ 常见参数配置

### 配置 1: 使用 USB0 端口，发布频率 30Hz
```bash
ros2 run hand_vis joint_state_publisher --ros-args \
  -p port:=/dev/ttyUSB0 \
  -p publish_rate:=30.0
```

### 配置 2: 只有 3 个关节
```bash
ros2 run hand_vis joint_state_publisher --ros-args \
  -p port:=/dev/ttyACM0 \
  -p num_joints:=3
```

### 配置 3: 自定义波特率（如需要）
```bash
ros2 run hand_vis joint_state_publisher --ros-args \
  -p port:=/dev/ttyACM0 \
  -p baudrate:=9600
```

## 🐛 故障排查

### 问题 1: "无法打开串口"
```
SerialException: [Errno 13] Permission denied: '/dev/ttyACM0'
```

**解决方案:**
```bash
sudo usermod -a -G dialout $USER
newgrp dialout
# 或者重新登录系统
```

### 问题 2: "没有收到任何数据"
1. 检查 Arduino 程序是否在运行
2. 检查波特率是否为 115200
3. 检查数据线连接是否正确
4. 尝试用 minicom 或 screen 测试串口

### 问题 3: "无法导入 rclpy"
```
ModuleNotFoundError: No module named 'rclpy'
```

**解决方案:**
```bash
# 在 ROS 2 环境中运行
source /opt/ros/humble/setup.bash
python3 joint_state_publisher.py
```

### 问题 4: "收到 QoS 兼容性警告"
```
[WARN] New publisher discovered on topic '/joint_states', offering incompatible QoS...
```

**解决方案:** 👉 查看 [QOS_FIX.md](QOS_FIX.md)

这个问题已经在代码中修复。如果仍然出现警告，确保你使用的是最新版本的代码。

## 📊 监控节点状态

```bash
# 列出所有运行中的节点
ros2 node list

# 获取节点信息
ros2 node info /joint_state_publisher

# 查看发布的话题
ros2 topic list

# 查看话题频率
ros2 topic hz /joint_states

# 查看话题详细信息
ros2 topic info /joint_states
```

## 🎯 下一步

- 在 URDF 模型中使用这些 joint_states
- 创建 RViz 可视化
- 集成到你的控制系统中
- 添加更多传感器数据处理

祝你使用愉快！🎉
