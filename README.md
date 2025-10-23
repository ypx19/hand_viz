# Hand Visualization - Joint State Publisher

这是一个 ROS 2 Python 程序，用于读取 Arduino 多旋转编码器的数据，并发布为 ROS 2 的 `JointState` 消息。

## 文件说明

- `multi_rotary_encoder.ino`: 原始的 Arduino 程序，用于读取多个旋转编码器
- `joint_state_publisher.py`: ROS 2 Python 节点，从串口读取编码器数据并发布 `sensor_msgs/JointState` 消息

## 系统要求

### Python 依赖
```bash
pip install pyserial rclpy sensor-msgs
```

或在 ROS 2 环境中：
```bash
sudo apt-get install python3-serial python3-rclpy ros-humble-sensor-msgs
```
（根据你的 ROS 2 发行版调整命令）

## 使用方法

### 1. 基础运行（使用默认参数）
```bash
python3 joint_state_publisher.py
```

默认参数：
- 串口端口: `/dev/ttyACM0`
- 波特率: `115200`
- 发布频率: `50 Hz`
- 关节数量: `5`

### 2. 指定串口端口运行
```bash
ros2 run YOUR_PACKAGE joint_state_publisher --ros-args -p port:=/dev/ttyUSB0
```

### 3. 自定义所有参数
```bash
ros2 run YOUR_PACKAGE joint_state_publisher --ros-args \
  -p port:=/dev/ttyUSB0 \
  -p baudrate:=115200 \
  -p publish_rate:=50.0 \
  -p num_joints:=5
```

### 4. 直接运行（如果不在 ROS 包中）
```bash
python3 joint_state_publisher.py
```

## 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `port` | str | `/dev/ttyACM0` | 串口设备路径（如 `/dev/ttyUSB0`, `COM3`) |
| `baudrate` | int | `115200` | 串口波特率 |
| `publish_rate` | float | `50.0` | JointState 消息发布频率（Hz） |
| `num_joints` | int | `5` | 关节数量 |

## 发布的消息

### Topic: `/joint_states`
- **Type**: `sensor_msgs/msg/JointState`
- **Fields**:
  - `header.stamp`: 消息时间戳
  - `header.frame_id`: "world"
  - `name`: 关节名称列表 (joint_0, joint_1, ..., joint_4)
  - `position`: 关节位置列表 (**单位: 弧度, 范围: -π 到 π**)
  - `velocity`: 关节速度列表（当前为 0）
  - `effort`: 关节力矩列表（当前为 0）

### 位置值转换

原始编码器值被转换为弧度制：
- **转换公式**: `弧度 = 编码器值 × (π / 12)`
- **输入**: 编码器计数值（每个单位对应 15°）
- **输出**: 弧度值（-3.14 到 3.14, 即 -π 到 π）

详细说明请参考: [JOINT_CONVERSION.md](JOINT_CONVERSION.md)

## 验证消息

在另一个终端运行：
```